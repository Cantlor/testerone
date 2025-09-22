#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#autodetect_ip.py
import ipaddress
import json
import socket
import time

import requests
import stun  # from pystun3
import miniupnpc

# ===== Настройки =====
HTTP_TIMEOUT = 3
IP_SNAPSHOT_FILE = "last_public_ip.txt"
CHECK_TCP_PORT = 45678           # порт для теста UPnP (любой свободный)
UPNP_LEASE_SECONDS = 120         # время аренды проброса

# Эндпоинты, которые обычно доступны из РФ
IP_ENDPOINTS = [
    ("https://api.ipify.org", "plain"),
    ("https://checkip.amazonaws.com", "plain"),
    ("https://icanhazip.com", "plain"),
    ("https://1.1.1.1/cdn-cgi/trace", "cloudflare_trace"),  # парсим строку ip=...
]

def _parse_ip_plain(text: str) -> str:
    ip = text.strip()
    ipaddress.ip_address(ip)  # валидация
    return ip

def _parse_ip_cf_trace(text: str) -> str:
    # ответ вида:
    # fl=...  h=...  ip=203.0.113.5  ts=...
    for line in text.splitlines():
        if line.startswith("ip="):
            ip = line.split("=", 1)[1].strip()
            ipaddress.ip_address(ip)
            return ip
    raise ValueError("ip not found in cf trace")

def get_public_ip_via_http():
    for url, mode in IP_ENDPOINTS:
        try:
            r = requests.get(url, timeout=HTTP_TIMEOUT)
            if not r.ok:
                continue
            if mode == "plain":
                ip = _parse_ip_plain(r.text)
            elif mode == "cloudflare_trace":
                ip = _parse_ip_cf_trace(r.text)
            else:
                continue
            return ip, f"http:{url}"
        except Exception:
            continue
    return None, None

def is_rfc1918_or_shared(ip: str) -> bool:
    """
    True если адрес частный (RFC1918) или общий для CGNAT (RFC6598 100.64.0.0/10).
    """
    ip_obj = ipaddress.ip_address(ip)
    return ip_obj.is_private or ip_obj in ipaddress.ip_network("100.64.0.0/10")

def reverse_ptr(ip: str):
    """ PTR запись (может подсказать оператора / тип пула, но не гарантия статичности). """
    try:
        name = socket.gethostbyaddr(ip)[0]
        return name
    except Exception:
        return None

def get_stun_info():
    """
    STUN для определения внешнего адреса и типа NAT.
    Возможные типы: Open Internet / Full Cone / Restricted / Port Restricted / Symmetric / UDP Blocked.
    """
    try:
        nat_type, external_ip, external_port = stun.get_ip_info(
            stun_host="stun.l.google.com",
            stun_port=19302,
            source_port=0
        )
        return {
            "nat_type": nat_type,
            "stun_external_ip": external_ip,
            "stun_external_port": external_port
        }
    except Exception as e:
        return {"error": f"stun_failed: {e}"}

def try_upnp_port_mapping(port: int):
    """
    Пытаемся создать проброс порта через UPnP.
    Если удалось – вы, вероятно, не за CGNAT (или за локальным NAT с UPnP).
    Если не удалось – это индикатор CGNAT/отсутствия UPnP.
    """
    res = {"upnp_supported": False, "mapped": False, "external_ip": None, "error": None}
    try:
        u = miniupnpc.UPnP()
        u.discoverdelay = 2000
        ndevices = u.discover()  # поиск шлюзов
        if ndevices == 0:
            res["error"] = "no_upnp_gateway_found"
            return res

        u.selectigd()
        res["upnp_supported"] = True
        res["external_ip"] = u.externalipaddress()

        # Открываем TCP-порт
        added = u.addportmapping(
            port, 'TCP', u.lanaddr, port,
            'ip-check', ''  # описание, протокол
        )
        if added:
            res["mapped"] = True
            time.sleep(0.5)
            try:
                u.deleteportmapping(port, 'TCP')
            except Exception:
                pass
        else:
            res["mapped"] = False
    except Exception as e:
        res["error"] = str(e)
    return res

def check_local_wwan_hint():
    """
    Подсказка по локальному адресу (если интерфейс получил 10.x/100.64.x – это почти наверняка CGNAT).
    Это не «внешний» IP, просто дополнительный признак.
    """
    hints = []
    try:
        host = socket.gethostname()
        for fam in (socket.AF_INET, ):
            for info in socket.getaddrinfo(host, None, fam, socket.SOCK_DGRAM):
                ip = info[4][0]
                try:
                    ipaddress.ip_address(ip)
                    if is_rfc1918_or_shared(ip):
                        hints.append(ip)
                except Exception:
                    pass
    except Exception:
        pass
    return sorted(set(hints))

def load_last_ip():
    try:
        with open(IP_SNAPSHOT_FILE, "r", encoding="utf-8") as f:
            return f.read().strip()
    except FileNotFoundError:
        return None

def save_last_ip(ip: str):
    try:
        with open(IP_SNAPSHOT_FILE, "w", encoding="utf-8") as f:
            f.write(ip)
    except Exception:
        pass

def main():
    result = {
        "public_ip": None,
        "source": None,
        "ptr": None,
        "is_private_or_cgn": None,
        "stun": None,
        "upnp": None,
        "local_private_hints": None,
        "static_ip_likelihood": None,
        "notes": [],
    }

    # 1) Внешний IP по HTTP (только сервисы, обычно доступные в РФ)
    ip, src = get_public_ip_via_http()
    if ip:
        result["public_ip"] = ip
        result["source"] = src
        result["is_private_or_cgn"] = is_rfc1918_or_shared(ip)
        result["ptr"] = reverse_ptr(ip)
    else:
        result["notes"].append("Не удалось получить внешний IP по HTTP.")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    # 2) STUN – тип NAT + внешний адрес по UDP
    result["stun"] = get_stun_info()

    # 3) UPnP – проброс порта
    result["upnp"] = try_upnp_port_mapping(CHECK_TCP_PORT)

    # 4) Подсказки из локальных адресов
    result["local_private_hints"] = check_local_wwan_hint()

    # 5) Проба оценить статичность (по прошлому запуску)
    last_ip = load_last_ip()
    save_last_ip(result["public_ip"])
    if last_ip is None:
        result["static_ip_likelihood"] = "unknown_first_run"
    elif last_ip == result["public_ip"]:
        result["static_ip_likelihood"] = "unchanged_since_last_run"
    else:
        result["static_ip_likelihood"] = "changed_since_last_run"

    # 6) Короткие рекомендации
    nat_type = (result.get("stun") or {}).get("nat_type")
    upnp_ok = (result.get("upnp") or {}).get("mapped") or False
    if nat_type in ("Symmetric NAT", "Port Restricted NAT") or not upnp_ok:
        result["notes"].append("Вероятен CGNAT (входящие соединения снаружи, скорее всего, невозможны).")
    else:
        result["notes"].append("Вероятно, входящие соединения возможны (не CGNAT или локальный UPnP доступен).")

    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()

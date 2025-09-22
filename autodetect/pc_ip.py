# -*- coding: utf-8 -*-
# autodetect_pc_ip.py
"""
Автоопределение локального IPv4-адреса ПК (Windows-friendly).
Этот IP можно передавать устройству как адрес получателя.

Алгоритм:
1) Попытка получить «основной» исходящий IP через UDP-сокет (без реальной отправки).
2) Парсинг `ipconfig` для сбора IPv4/масок, отбор «частных» адресов и исключение виртуальных/неактивных.
3) Выбор лучшего кандидата (приоритет: совпадающий с шагом 1, затем /24 ethernet/wifi, затем прочие).

Зависимости: только стандартная библиотека.
"""

import ipaddress
import re
import socket
import subprocess
from typing import List, Optional, Tuple


# --- сигнатуры виртуальных/ненужных адаптеров (по описанию/строкам ipconfig) ---
VIRTUAL_KEYWORDS = (
    "VIRTUAL", "VIRTIO", "HYPER-V", "VMWARE", "VBOX", "VIRTUALBOX",
    "NPCAP", "TAP", "DOCKER", "WSL", "BLUETOOTH", "ISATAP", "TEREDO",
    "LOOPBACK", "MICROSOFT KM-TEST",
)

# англо/русские ключевые подписи в ipconfig
RE_IPV4 = re.compile(r"(IPv4[- ]Address|Адрес IPv4).*?:\s*([\d\.]+)")
RE_MASK = re.compile(r"(Subnet[- ]Mask|Маска подсети).*?:\s*([\d\.]+)")
RE_MEDIA_DISC = re.compile(r"(Media State|Состояние носителя).*(disconnected|отключено)", re.I)


def _likely_virtual(section_text: str) -> bool:
    up = section_text.upper()
    return any(k in up for k in VIRTUAL_KEYWORDS)


def _run_ipconfig() -> str:
    return subprocess.check_output(
        ["ipconfig", "/all"],
        text=True, encoding="cp1251", errors="ignore",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)  # ← важный флаг
    )

def _split_sections(ipconfig_text: str) -> List[str]:
    # Разделяем по пустым строкам/маркерным заголовкам; оставляем секции, в которых есть IPv4/Mask
    sections: List[str] = []
    current: List[str] = []
    for line in ipconfig_text.splitlines():
        if line.strip() == "" and current:
            sections.append("\n".join(current))
            current = []
        else:
            current.append(line)
    if current:
        sections.append("\n".join(current))
    return sections


def _mask_to_prefix(mask: str) -> int:
    parts = [int(x) for x in mask.split(".")]
    bits = "".join(f"{p:08b}" for p in parts)
    return bits.count("1")


def _parse_ipv4_from_section(section: str) -> List[Tuple[str, str]]:
    """Вернёт список (ip, mask) для секции ipconfig (некоторые адаптеры имеют несколько адресов)."""
    ips = RE_IPV4.findall(section)
    masks = RE_MASK.findall(section)
    # сопоставим по порядку; если масок меньше — используем последнюю известную
    results: List[Tuple[str, str]] = []
    last_mask = masks[0][1] if masks else None
    for idx, (_, ip) in enumerate(ips):
        mask = masks[idx][1] if idx < len(masks) else last_mask
        if mask:
            results.append((ip.strip(), mask.strip()))
    return results


def _good_ipv4(ip: str) -> bool:
    # отбрасываем loopback и APIPA
    return not (ip.startswith("127.") or ip.startswith("169.254."))


def _get_primary_ip_via_socket() -> Optional[str]:
    """
    Получить IP, который ОС выберет для исходящего соединения.
    Трюк: UDP "подключение" к 8.8.8.8:80 без отправки — лишь вычисление маршрута.
    Работает и без интернета/файрволл не мешает.
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            return ip if _good_ipv4(ip) else None
    except Exception:
        return None


def list_candidate_ips() -> List[str]:
    """
    Вернуть список всех подходящих частных IPv4 из ipconfig (без loopback/APIPA/виртуальных/отключённых).
    """
    try:
        text = _run_ipconfig()
    except Exception:
        return []

    candidates: List[str] = []
    for sec in _split_sections(text):
        if RE_MEDIA_DISC.search(sec):  # отключённый адаптер
            continue
        if _likely_virtual(sec):       # виртуалки/докер/т.п.
            continue

        for ip, mask in _parse_ipv4_from_section(sec):
            if not _good_ipv4(ip):
                continue
            try:
                ip_obj = ipaddress.IPv4Address(ip)
                # RFC1918 частные сети: 10/8, 172.16/12, 192.168/16
                if ip_obj.is_private:
                    candidates.append(ip)
            except Exception:
                continue

    # уникализируем, сохраняя порядок
    out: List[str] = []
    seen = set()
    for ip in candidates:
        if ip not in seen:
            out.append(ip)
            seen.add(ip)
    return out


def autodetect_pc_ip(prefer_primary: bool = True) -> Optional[str]:
    """
    Вернуть «лучший» локальный IPv4 адрес ПК.
    prefer_primary=True — сначала попробуем IP из сокета (маршрутизация по умолчанию).
    Если найден и он содержится среди перечисленных из ipconfig (или просто private) — возвращаем его.
    Иначе — берём первый из кандидатов ipconfig.
    """
    primary = _get_primary_ip_via_socket() if prefer_primary else None
    candidates = list_candidate_ips()

    if primary:
        # Если primary — private и выглядит разумно, отдаём его немедленно
        try:
            if ipaddress.IPv4Address(primary).is_private:
                return primary
        except Exception:
            pass
        # Иначе — если он есть среди ipconfig-кандидатов, тоже ок
        if primary in candidates:
            return primary

    # fallback — первый из ipconfig-кандидатов
    return candidates[0] if candidates else None

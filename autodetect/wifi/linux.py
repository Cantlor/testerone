# wifi/linux.py
from __future__ import annotations
import subprocess, shlex
import re

def _run(cmd: str) -> str:
    try:
        return subprocess.check_output(shlex.split(cmd), text=True, encoding="utf-8", errors="ignore")
    except Exception:
        return ""

def get_wifi_status():
    # Попробуем nmcli
    active = _run("nmcli -t -f ACTIVE,SSID dev wifi")
    ssid = None
    for line in active.splitlines():
        if line.startswith("yes:"):
            ssid = line.split(":", 1)[1].strip() or None
            break
    if ssid:
        return {"connected": True, "ssid": ssid, "profile": ssid, "status": "connected",
                "reason": f"Подключено к сети: {ssid}"}
    # iwgetid (если nmcli не дал результата)
    iw = _run("iwgetid -r").strip()
    if iw:
        return {"connected": True, "ssid": iw, "profile": iw, "status": "connected",
                "reason": f"Подключено к сети: {iw}"}
    # Проверка, включён ли Wi-Fi
    wstate = _run("nmcli -t -f WIFI g").strip().lower()
    if wstate == "disabled":
        return {"connected": False, "ssid": None, "profile": None, "status": "radio_off",
                "reason": "Wi-Fi выключен (nmcli). Включите Wi-Fi."}
    return {"connected": False, "ssid": None, "profile": None, "status": "disconnected",
            "reason": "Wi-Fi не подключён к сети."}

def get_current_profile_and_ssid():
    st = get_wifi_status()
    if st.get("connected"):
        return st.get("profile"), st.get("ssid")
    return None, None

def _nmcli_show_psk(con_name: str) -> str | None:
    # Часто требует root/polkit; если вернёт пусто — считаем, что недоступно
    out = _run(f'nmcli -s -g 802-11-wireless-security.psk connection show "{con_name}"').strip()
    return out or None

def get_current_wifi_credentials_if_connected():
    st = get_wifi_status()
    if not st.get("connected"):
        return None, st.get("status","unknown"), st.get("reason","Не подключено.")
    ssid = st.get("ssid")
    pw = _nmcli_show_psk(ssid) or None
    if pw:
        return ((ssid, pw), "connected", f"Подключено к: {ssid}")
    return None, "connected", f"Подключено к: {ssid}, но пароль получить не удалось."

def get_wifi_credentials(prefer_current: bool = True):
    if prefer_current:
        st = get_wifi_status()
        if st.get("connected"):
            ssid = st.get("ssid")
            pw = _nmcli_show_psk(ssid) or None
            if pw:
                return (ssid, pw)
    # fallback: взять первый сохранённый профиль
    out = _run("nmcli -t -f NAME connection show")
    for line in out.splitlines():
        name = line.strip()
        if not name:
            continue
        pw = _nmcli_show_psk(name)
        if pw:
            return (name, pw)
    return None

def list_saved_wifi_profiles():
    out = _run("nmcli -t -f NAME,TYPE connection show")
    res = []
    for line in out.splitlines():
        name, _, typ = (line + "::").split(":", 2)
        if typ.strip() == "802-11-wireless" and name.strip():
            res.append(name.strip())
    return res

def list_profiles_with_passwords():
    res = []
    for name in list_saved_wifi_profiles():
        pw = _nmcli_show_psk(name)
        if pw:
            res.append((name, pw))
    return res

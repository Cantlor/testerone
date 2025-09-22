# wifi/macos.py
from __future__ import annotations
import subprocess, shlex, re

def _run(cmd: str) -> str:
    try:
        return subprocess.check_output(shlex.split(cmd), text=True, encoding="utf-8", errors="ignore")
    except Exception:
        return ""

def _get_wifi_device() -> str | None:
    out = _run("networksetup -listallhardwareports")
    # Hardware Port: Wi-Fi
    # Device: en0
    dev = None
    cur_port = None
    for line in out.splitlines():
        if line.startswith("Hardware Port:"):
            cur_port = line.split(":",1)[1].strip()
        if line.startswith("Device:") and (cur_port == "Wi-Fi" or cur_port == "AirPort"):
            dev = line.split(":",1)[1].strip()
            break
    return dev

def get_wifi_status():
    dev = _get_wifi_device()
    if not dev:
        return {"connected": False, "ssid": None, "profile": None, "status": "no_adapter",
                "reason": "Wi-Fi адаптер не найден."}
    out = _run(f"networksetup -getairportnetwork {dev}")
    # Пример: "Current Wi-Fi Network: MySSID"
    m = re.search(r":\s*(.+)$", out.strip())
    ssid = m.group(1).strip() if m else None
    if ssid and ssid.lower() != "none":
        return {"connected": True, "ssid": ssid, "profile": ssid, "status": "connected",
                "reason": f"Подключено к сети: {ssid}"}
    return {"connected": False, "ssid": None, "profile": None, "status": "disconnected",
            "reason": "Wi-Fi не подключён к сети."}

def get_current_profile_and_ssid():
    st = get_wifi_status()
    if st.get("connected"):
        return st.get("profile"), st.get("ssid")
    return None, None

def _get_password_from_keychain(ssid: str) -> str | None:
    # Может показать диалог macOS на разрешение
    try:
        out = subprocess.check_output(
            ["security", "find-generic-password", "-D", "AirPort network password", "-ga", ssid],
            text=True, encoding="utf-8", stderr=subprocess.STDOUT
        )
        # security печатает пароль в stderr/stdout в виде: password: "mypassword"
        m = re.search(r'password:\s*"([^"]+)"', out)
        return m.group(1) if m else None
    except Exception as e:
        # Попробуем прямой -w (если прав достаточно)
        try:
            out = subprocess.check_output(
                ["security", "find-generic-password", "-D", "AirPort network password", "-w", "-s", ssid],
                text=True, encoding="utf-8", stderr=subprocess.STDOUT
            ).strip()
            return out or None
        except Exception:
            return None

def get_current_wifi_credentials_if_connected():
    st = get_wifi_status()
    if not st.get("connected"):
        return None, st.get("status","unknown"), st.get("reason","Не подключено.")
    ssid = st.get("ssid")
    pw = _get_password_from_keychain(ssid) if ssid else None
    if pw:
        return ((ssid, pw), "connected", f"Подключено к: {ssid}")
    return None, "connected", f"Подключено к: {ssid}, но пароль получить не удалось."

def get_wifi_credentials(prefer_current: bool = True):
    if prefer_current:
        st = get_wifi_status()
        if st.get("connected"):
            ssid = st.get("ssid")
            pw = _get_password_from_keychain(ssid) if ssid else None
            if pw:
                return (ssid, pw)
    return None

def list_saved_wifi_profiles():
    # На macOS профили не так просто извлечь без приватных API;
    # можно парсить keychain dump, но это тяжело и небезопасно.
    return []

def list_profiles_with_passwords():
    return []

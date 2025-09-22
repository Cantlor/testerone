# wifi/windows.py
# -*- coding: utf-8 -*-
from __future__ import annotations

from typing import List, Optional, Tuple, Dict
import base64
import binascii
import ctypes
import ctypes.wintypes as wt
import glob
import logging
import os
import re
import subprocess
import xml.etree.ElementTree as ET
import sys

logger = logging.getLogger(__name__)

_SPACE_CHARS = "\u00A0\u2007\u202F"  # NBSP, Figure space, Narrow NBSP

def _normalize(text: str) -> str:
    text = re.sub(f"[{_SPACE_CHARS}]", " ", text)
    return text.replace("\r\n", "\n").replace("\r", "\n")

def _try_run(cmd, encodings=("utf-8", "cp866", "cp1251")) -> str:
    """Запустить процесс и прочитать вывод, не показывая окно консоли на Windows."""
    kw = {}
    if sys.platform.startswith("win"):
        kw["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            si = subprocess.STARTUPINFO()
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            kw["startupinfo"] = si
        except Exception:
            pass

    for enc in encodings:
        try:
            out = subprocess.check_output(cmd, text=True, encoding=enc, errors="ignore", **kw)
            return _normalize(out)
        except Exception:
            continue
    return ""

def _run_netsh(args: List[str]) -> str:
    return _try_run(["netsh"] + args)

def _is_plausible_wifi_password(s: Optional[str]) -> bool:
    if not s:
        return False
    if any(ord(ch) < 32 for ch in s):
        return False
    L = len(s)
    if 8 <= L <= 63:  # WPA/WPA2/WPA3 PSK
        return True
    if L in (5, 13):  # WEP ASCII
        return True
    if L in (10, 26) and re.fullmatch(r"[0-9A-Fa-f]+", s):  # WEP HEX
        return True
    return False

_RE_STATE = re.compile(r"^\s*(?:State|Состояние)\s*:\s*(.+)$", re.I | re.M)
_RE_SSID = re.compile(r"^\s*SSID\s*:\s*(.+)$", re.I | re.M)
_RE_PROFILE = re.compile(r"^\s*(?:Profile|Профиль)\s*:\s*(.+)$", re.I | re.M)
_RE_RADIO = re.compile(r"^\s*(?:Radio\s*state|Состояние\s*радио)\s*:\s*(.+)$", re.I | re.M)
_RE_IFACEHDR = re.compile(r"^\s*(?:Name|Имя(?:\s+интерфейса)?)\s*:\s*(.+)$", re.I | re.M)
_RE_BSSID = re.compile(r"^\s*BSSID\s*:\s*[0-9A-Fa-f]{2}(?:[:-][0-9A-Fa-f]{2}){5}\s*$", re.I | re.M)
_RE_SIGNAL = re.compile(r"^\s*(?:Signal|Уровень\s*сигнала|Сигнал)\s*:\s*.+$", re.I | re.M)
_RE_PROFILE_SSID = re.compile(r"^\s*(?:SSID\s+name|Имя\s+SSID)\s*:\s*(.+)$", re.I | re.M)

def _is_connected_state(s: str) -> bool:
    v = s.strip().lower()
    return (any(x in v for x in ("connected", "подключ", "соединен", "в сети"))
            and not any(x in v for x in ("не ", "no ", "not ", "разорван", "не в сети")))

def _is_radio_off(s: str) -> bool:
    v = s.strip().lower()
    return any(x in v for x in ("off", "выкл", "отключ"))

def _split_blocks(text: str) -> List[str]:
    chunks = re.split(r"\n\s*\n", text.strip(), flags=re.M)
    blocks = [c for c in chunks if _RE_IFACEHDR.search(c)]
    return blocks or [text]

def _block_looks_connected(b: str) -> bool:
    return (_RE_SSID.search(b) is not None) and (
        _RE_BSSID.search(b) is not None or _RE_SIGNAL.search(b) is not None
    )

def _get_connected_block(info: str) -> Optional[str]:
    for b in _split_blocks(info):
        if "ssid" not in b.lower():
            continue
        m_state = _RE_STATE.search(b)
        if m_state and _is_connected_state(m_state.group(1)):
            return b
        if _block_looks_connected(b):
            return b
    return None

def get_current_profile_and_ssid() -> Tuple[Optional[str], Optional[str]]:
    info = _run_netsh(["wlan", "show", "interfaces"])
    if not info.strip():
        return None, None
    block = _get_connected_block(info)
    if not block:
        return None, None
    m_prof = _RE_PROFILE.search(block)
    m_ssid = _RE_SSID.search(block)
    profile = (m_prof.group(1).strip() if m_prof else None)
    ssid = (m_ssid.group(1).strip() if m_ssid else None)
    if ssid and ssid.startswith("<"):
        ssid = None
    return profile, ssid

def get_wifi_status() -> Dict[str, object]:
    info = _run_netsh(["wlan", "show", "interfaces"]).strip()
    if not info:
        return {'connected': False, 'ssid': None, 'profile': None, 'status': 'unknown',
                'reason': 'Не удалось получить сведения о Wi-Fi через netsh.'}
    up = info.upper()
    if ("NO WIRELESS INTERFACE" in up
            or "БЕСПРОВОДНЫХ ИНТЕРФЕЙСОВ" in up
            or "ИНТЕРФЕЙСЫ WLAN НЕ НАЙДЕНЫ" in up):
        return {'connected': False, 'ssid': None, 'profile': None, 'status': 'no_adapter',
                'reason': 'Беспроводной адаптер не найден.'}
    block = _get_connected_block(info)
    if block:
        m_ssid = _RE_SSID.search(block)
        m_prof = _RE_PROFILE.search(block)
        ssid = (m_ssid.group(1).strip() if m_ssid else None)
        if ssid and ssid.startswith("<"):
            ssid = None
        prof = (m_prof.group(1).strip() if m_prof else None)
        return {'connected': True, 'ssid': ssid, 'profile': prof, 'status': 'connected',
                'reason': f'Подключено к сети: {ssid or prof or "неизвестно"}'}
    for b in _split_blocks(info):
        m_radio = _RE_RADIO.search(b)
        if m_radio and _is_radio_off(m_radio.group(1)):
            return {'connected': False, 'ssid': None, 'profile': None, 'status': 'radio_off',
                    'reason': 'Wi-Fi отключён (Radio: Off). Включите Wi-Fi.'}
    return {'connected': False, 'ssid': None, 'profile': None, 'status': 'disconnected',
            'reason': 'Wi-Fi не подключён к сети.'}

def _get_netsh_password(profile_name: Optional[str]) -> Optional[str]:
    if not profile_name:
        return None
    out = _run_netsh(["wlan", "show", "profile", f'name="{profile_name}"', "key=clear"])
    if not out:
        return None
    for line in out.splitlines():
        m = re.search(r"(?:Key\s+Content|Содержимое\s+ключа)\s*:\s*(.+)$", line, re.I)
        if m:
            pw = (m.group(1) or "").strip()
            return pw if _is_plausible_wifi_password(pw) else None
    return None

def list_saved_wifi_profiles() -> List[str]:
    out = _run_netsh(["wlan", "show", "profiles"])
    names: List[str] = []
    _RE_PROFILE_LINE = re.compile(
        r"^\s*(?:All\s+User\s+Profile|User\s+Profile|"
        r"Все\s+профили\s+пользователей|Профиль\s+пользователя|"
        r"Профиль)\s*:\s*(.+)$", re.I | re.M
    )
    for m in _RE_PROFILE_LINE.finditer(out):
        s = (m.group(1) or "").strip().strip('"')
        if s:
            names.append(s)
    seen, res = set(), []
    for n in names:
        if n not in seen:
            res.append(n); seen.add(n)
    return res

_WLANSVC_DIR = r"C:/ProgramData/Microsoft/Wlansvc/Profiles/Interfaces"

class DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", wt.DWORD),
                ("pbData", ctypes.POINTER(ctypes.c_ubyte))]

_crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_CryptUnprotectData = _crypt32.CryptUnprotectData
_CryptUnprotectData.argtypes = [ctypes.POINTER(DATA_BLOB), ctypes.c_void_p,
                                ctypes.POINTER(DATA_BLOB), ctypes.c_void_p,
                                ctypes.c_void_p, wt.DWORD,
                                ctypes.POINTER(DATA_BLOB)]
_CryptUnprotectData.restype = wt.BOOL
_LocalFree = _kernel32.LocalFree
_LocalFree.argtypes = [wt.HLOCAL]
_LocalFree.restype = wt.HLOCAL

def _dpapi_decrypt_any(data: str) -> Optional[str]:
    raw = None
    try:
        raw = base64.b64decode(data, validate=True)
    except Exception:
        raw = None
    if raw is None:
        hs = re.sub(r"\s+", "", data)
        if len(hs) % 2 == 0 and re.fullmatch(r"[0-9A-Fa-f]+", hs):
            try:
                raw = binascii.unhexlify(hs)
            except Exception:
                raw = None
    if raw is None:
        return None
    in_blob = DATA_BLOB(len(raw), (ctypes.c_ubyte * len(raw)).from_buffer_copy(raw))
    out_blob = DATA_BLOB()
    if not _CryptUnprotectData(ctypes.byref(in_blob), None, None, None, None, 0, ctypes.byref(out_blob)):
        return None
    try:
        buf = ctypes.string_at(out_blob.pbData, out_blob.cbData)
    finally:
        if out_blob.pbData:
            _LocalFree(out_blob.pbData)
    for enc in ("utf-8", "utf-16le", "cp1251"):
        try:
            txt = buf.decode(enc).rstrip("\x00")
            if _is_plausible_wifi_password(txt):
                return txt
        except Exception:
            pass
    return None

def _nsmap(root: ET.Element) -> Dict[str, str]:
    m = re.match(r"\{(.+)\}", root.tag)
    return {'n': m.group(1)} if m else {}

def _hex_ssid_to_str(hex_str: str) -> Optional[str]:
    try:
        b = binascii.unhexlify(hex_str)
        try:
            return b.decode("utf-8")
        except UnicodeDecodeError:
            return b.decode("latin-1")
    except Exception:
        return None

def _read_xml_profile(path: str) -> Optional[Tuple[str, Optional[str]]]:
    try:
        tree = ET.parse(path)
        root = tree.getroot()
    except Exception:
        return None
    ns = _nsmap(root)
    ssid = None
    name_el = root.find(".//n:SSID/n:name", ns) or root.find(".//SSID/name")
    if name_el is not None and name_el.text:
        ssid = name_el.text.strip()
    if not ssid:
        hex_el = root.find(".//n:SSID/n:hex", ns) or root.find(".//SSID/hex")
        if hex_el is not None and hex_el.text:
            ssid = _hex_ssid_to_str(hex_el.text.strip())
    key_el = root.find(".//n:MSM/n:security/n:sharedKey/n:keyMaterial", ns) \
             or root.find(".//MSM/security/sharedKey/keyMaterial")
    passwd: Optional[str] = None
    if key_el is not None and key_el.text:
        val = key_el.text.strip()
        dec = _dpapi_decrypt_any(val)
        if dec:
            passwd = dec
        else:
            looks_hex = re.fullmatch(r"[0-9A-Fa-f\s]+", val or "") and len((val or "").replace(" ", "")) >= 40
            looks_b64 = re.fullmatch(r"[A-Za-z0-9+/=\s]+", val or "") and len((val or "").replace(" ", "")) >= 40
            if (not looks_hex and not looks_b64) and _is_plausible_wifi_password(val):
                passwd = val
            else:
                passwd = None
    if not ssid:
        return None
    return ssid, (passwd if _is_plausible_wifi_password(passwd) else None)

def _scan_wlansvc_profiles() -> List[Tuple[str, str]]:
    results: List[Tuple[str, str]] = []
    if not os.path.isdir(_WLANSVC_DIR):
        return results
    for iface_dir in glob.glob(os.path.join(_WLANSVC_DIR, "*")):
        if not os.path.isdir(iface_dir):
            continue
        for xml_path in glob.glob(os.path.join(iface_dir, "*.xml")):
            info = _read_xml_profile(xml_path)
            if not info:
                continue
            ssid, pwd = info
            if pwd and _is_plausible_wifi_password(pwd):
                results.append((ssid, pwd))
    seen, uniq = set(), []
    for ssid, pwd in results:
        if ssid not in seen:
            uniq.append((ssid, pwd))
            seen.add(ssid)
    return uniq

def _get_wlansvc_password_by_ssid(target_ssid: str) -> Optional[str]:
    if not target_ssid or not os.path.isdir(_WLANSVC_DIR):
        return None
    for iface_dir in glob.glob(os.path.join(_WLANSVC_DIR, "*")):
        for xml_path in glob.glob(os.path.join(iface_dir, "*.xml")):
            info = _read_xml_profile(xml_path)
            if info and info[0] == target_ssid and info[1]:
                return info[1]
    return None

def _get_netsh_password_by_matching_ssid(target_ssid: Optional[str]) -> Optional[str]:
    if not target_ssid:
        return None
    tgt = target_ssid.strip().strip('"')
    for p in list_saved_wifi_profiles():
        out = _run_netsh(["wlan", "show", "profile", f'name="{p}"', "key=clear"])
        if not out:
            continue
        m = _RE_PROFILE_SSID.search(out)
        ssid_name = (m.group(1).strip() if m else p).strip().strip('"')
        from_text = re.sub(r"\s+", " ", ssid_name).strip().casefold()
        tgt_text = re.sub(r"\s+", " ", tgt).strip().casefold()
        if from_text != tgt_text:
            continue
        mk = re.search(r"(?:Key\s+Content|Содержимое\s+ключа)\s*:\s*(.+)$", out, re.I | re.M)
        if mk:
            pw = (mk.group(1) or "").strip()
            if _is_plausible_wifi_password(pw):
                return pw
    return None

def list_profiles_with_passwords() -> List[Tuple[str, str]]:
    res: List[Tuple[str, str]] = []
    try:
        for p in list_saved_wifi_profiles():
            pw = _get_netsh_password(p)
            if pw:
                res.append((p, pw))
    except Exception:
        pass
    try:
        xml_res = _scan_wlansvc_profiles()
        known = {name for name, _ in res}
        for ssid, pw in xml_res:
            if ssid not in known:
                res.append((ssid, pw))
    except Exception:
        pass
    return res

def get_current_wifi_credentials_if_connected() -> Tuple[Optional[Tuple[str, str]], str, str]:
    st = get_wifi_status()
    if not st.get('connected'):
        return None, st.get('status', 'unknown'), st.get('reason', 'Не подключено.')
    profile, ssid = get_current_profile_and_ssid()
    pw = _get_netsh_password(profile)
    if not pw and ssid:
        pw = _get_netsh_password_by_matching_ssid(ssid)
    if not pw and ssid:
        pw = _get_wlansvc_password_by_ssid(ssid)
    if pw and not _is_plausible_wifi_password(pw):
        pw = None
    if pw:
        return ((ssid or profile), pw), 'connected', f"Подключено к: {ssid or profile}"
    return None, 'connected', f"Подключено к: {ssid or profile}, но пароль получить не удалось."

def get_wifi_credentials(prefer_current: bool = True) -> Optional[Tuple[str, str]]:
    if prefer_current:
        profile, ssid = get_current_profile_and_ssid()
        if profile:
            pw = _get_netsh_password(profile)
            if not pw and ssid:
                pw = _get_netsh_password(ssid)
            if not pw and ssid:
                pw = _get_wlansvc_password_by_ssid(ssid)
            if pw and _is_plausible_wifi_password(pw):
                return (ssid or profile, pw)
    for p in list_saved_wifi_profiles():
        pw = _get_netsh_password(p)
        if pw:
            return (p, pw)
    pairs = _scan_wlansvc_profiles()
    return pairs[0] if pairs else None

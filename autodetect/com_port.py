# autodetect_com_port.py
from typing import List, Optional, Tuple
import re
import serial.tools.list_ports

# Встречающиеся варианты для WCH CH340/CH341
KNOWN_VIDS = {0x1A86}              # QinHeng/WCH
KNOWN_PIDS = {0x7523, 0x5523}      # CH340/CH341

_CH_KEYWORDS = (
    "CH341", "CH340",               # чипы
    "CH341SER",                     # имя драйвера/строка в описании
    "USB-SERIAL CH340",             # типичная строка в описании
    "USB-SERIAL CH341",
)

_COM_NUM_RE = re.compile(r"^COM(\d+)$", re.IGNORECASE)

def _is_ch341_candidate(p: serial.tools.list_ports_common.ListPortInfo) -> bool:
    try:
        if p.vid in KNOWN_VIDS and p.pid in KNOWN_PIDS:
            return True
    except Exception:
        pass

    text_fields = [
        getattr(p, "description", "") or "",
        getattr(p, "manufacturer", "") or "",
        getattr(p, "product", "") or "",
        getattr(p, "hwid", "") or "",
        getattr(p, "interface", "") or "",
        getattr(p, "serial_number", "") or "",
    ]
    haystack = " ".join(text_fields).upper()
    return any(k in haystack for k in _CH_KEYWORDS)

def _com_sort_key(dev: str) -> Tuple[int, str]:
    """
    Сортируем по числу в COM (COM3 < COM15), fallback — лексикографически.
    """
    m = _COM_NUM_RE.match(dev)
    if m:
        return (int(m.group(1)), dev.upper())
    return (10**9, dev.upper())

def find_ch341_ports() -> List[serial.tools.list_ports_common.ListPortInfo]:
    """Вернёт список портов, похожих на CH341/CH340."""
    ports = serial.tools.list_ports.comports()
    return [p for p in ports if _is_ch341_candidate(p)]

def autodetect_port() -> Optional[str]:
    """
    Найти наиболее вероятный COM-порт с CH341/CH340:
    - если найден ровно один — вернуть его .device;
    - если несколько — выбрать с приоритетом по номеру COM (минимальный).
    """
    candidates = find_ch341_ports()
    if not candidates:
        return None
    if len(candidates) == 1:
        return candidates[0].device

    # Несколько кандидатов — выбираем минимальный по номеру COM
    devices = [c.device for c in candidates if c and c.device]
    if not devices:
        return None
    devices.sort(key=_com_sort_key)
    return devices[0]

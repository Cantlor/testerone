# utils.py
from __future__ import annotations
from pathlib import Path
from PyQt5.QtWidgets import QMessageBox
import sys, os, subprocess, platform

def app_base_path() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)).resolve()
    return Path(__file__).resolve().parent

def resource_path(*parts) -> str:
    return str(app_base_path().joinpath(*parts).resolve())

def open_text_resource(*parts, encoding: str = "utf-8") -> str:
    return app_base_path().joinpath(*parts).read_text(encoding=encoding)

def open_log_file(self, filename: str = "setting_logs.log"):
    path = resource_path(filename)
    if os.path.exists(path):
        if platform.system() == "Windows":
            os.startfile(path)
        elif platform.system() == "Darwin":
            subprocess.call(["open", path])
        else:
            subprocess.call(["xdg-open", path])
    else:
        QMessageBox.warning(self, "Ошибка", f"Лог-файл не найден: {path}")

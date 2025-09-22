# wifi/__init__.py
from __future__ import annotations
import sys

if sys.platform.startswith("win"):
    from .windows import (
        get_wifi_status,
        get_current_profile_and_ssid,
        get_current_wifi_credentials_if_connected,
        get_wifi_credentials,
        list_saved_wifi_profiles,
        list_profiles_with_passwords,
    )
elif sys.platform.startswith("linux"):
    from .linux import (
        get_wifi_status,
        get_current_profile_and_ssid,
        get_current_wifi_credentials_if_connected,
        get_wifi_credentials,
        list_saved_wifi_profiles,
        list_profiles_with_passwords,
    )
elif sys.platform == "darwin":
    from .macos import (
        get_wifi_status,
        get_current_profile_and_ssid,
        get_current_wifi_credentials_if_connected,
        get_wifi_credentials,
        list_saved_wifi_profiles,
        list_profiles_with_passwords,
    )
else:
    # Неподдерживаемая ОС — мягкие заглушки
    def get_wifi_status():
        return {"connected": False, "ssid": None, "profile": None, "status": "unknown",
                "reason": "ОС не поддерживается."}

    def get_current_profile_and_ssid():
        return None, None

    def get_current_wifi_credentials_if_connected():
        st = get_wifi_status()
        return None, st.get("status", "unknown"), st.get("reason", "ОС не поддерживается")

    def get_wifi_credentials(prefer_current: bool = True):
        return None

    def list_saved_wifi_profiles():
        return []

    def list_profiles_with_passwords():
        return []

__all__ = [
    "get_wifi_status",
    "get_current_profile_and_ssid",
    "get_current_wifi_credentials_if_connected",
    "get_wifi_credentials",
    "list_saved_wifi_profiles",
    "list_profiles_with_passwords",
]

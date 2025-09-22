# mw_prefill_mixin.py
import logging
from autodetect.pc_ip import autodetect_pc_ip

class PrefillMixin:
    def prefill_from_autodetect(self):
        """ Тихо подставить IP ПК и Wi-Fi (если возможно), не открывая диалоги. """
        try:
            # IP ПК (если поле пустое)
            if hasattr(self, "ip_addr1") and not self.ip_addr1.text().strip():
                ip = autodetect_pc_ip()
                if ip:
                    self.ip_addr1.setText(ip)
                    logging.info(f"[autofill] IP ПК={ip}")
        except Exception as e:
            logging.warning(f"[autofill] IP ПК не подставлен: {e}")

        try:
            # Wi-Fi (если подключены и пароль доступен) — без диалогов и переключения вкладки
            self.autofill_wifi_from_windows(auto_switch=False, silent=True)
        except Exception as e:
            logging.warning(f"[autofill] Wi-Fi не подставлен: {e}")

    def prefill_defaults(self):
        from defaults import DEFAULTS

        def _set_if_empty(line_edit, value):
            if line_edit is not None:
                txt = line_edit.text().strip()
                if not txt:
                    line_edit.setText(str(value))

        # SNMP периоды
        if hasattr(self, "snmp_period_normal"):
            _set_if_empty(self.snmp_period_normal, DEFAULTS["SNMP_PERIOD_NORMAL"])
        if hasattr(self, "snmp_period_fire"):
            _set_if_empty(self.snmp_period_fire,   DEFAULTS["SNMP_PERIOD_FIRE"])
        if hasattr(self, "snmp_period_break"):
            _set_if_empty(self.snmp_period_break,  DEFAULTS["SNMP_PERIOD_BREAK"])

        # Порт сервера 1
        if hasattr(self, "ip_port1"):
            _set_if_empty(self.ip_port1, DEFAULTS["IP_PORT1"])

        # Плейсхолдеры (если есть)
        try:
            self.snmp_period_normal.setPlaceholderText("сек")
            self.snmp_period_fire.setPlaceholderText("сек")
            self.snmp_period_break.setPlaceholderText("сек")
            self.ip_port1.setPlaceholderText(str(DEFAULTS["IP_PORT1"]))
        except Exception:
            pass

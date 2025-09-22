# mw_wifi_mixin.py
import logging
from PyQt5.QtWidgets import QMessageBox, QInputDialog, QLineEdit
from autodetect import get_current_wifi_credentials_if_connected, get_wifi_status
from autodetect.pc_ip import autodetect_pc_ip, list_candidate_ips
class WifiMixin:
    def autofill_wifi_from_windows(self, auto_switch: bool = True, silent: bool = False) -> bool:
        """
        Автоподстановка SSID/пароля из Windows.
        Возвращает True, если что-то изменили в полях.
        """
        # 1) Переключение на вкладку
        try:
            if auto_switch and hasattr(self, "tabs") and hasattr(self, "wifi_tab_index"):
                self.tabs.setCurrentIndex(self.wifi_tab_index)
        except Exception:
            pass

        try:
            creds, status, reason = get_current_wifi_credentials_if_connected()
            logging.debug(f"Wi-Fi probe: status={status}, reason={reason}, creds={'yes' if creds else 'none'}")

            # 2) Подключено и пароль получен
            if status == 'connected' and creds:
                ssid, pw = creds
                changed = False
                if hasattr(self, "wifi_apn_name") and self.wifi_apn_name.text() != ssid:
                    self.wifi_apn_name.setText(ssid); changed = True
                if hasattr(self, "wifi_apn_pass") and pw and self.wifi_apn_pass.text() != pw:
                    self.wifi_apn_pass.setText(pw);   changed = True

                logging.info(f"Wi-Fi autofill: SSID={ssid}, with_password={bool(pw)}")
                if changed and not silent:
                    QMessageBox.information(self, "Wi-Fi", f"Подставлены данные сети: {ssid}")
                return changed

            # 3) Подключено, но пароль не получили
            if status == 'connected' and not creds:
                try:
                    st = get_wifi_status()
                    ssid_prefill = (st.get('ssid') or "").strip()
                except Exception:
                    ssid_prefill = ""

                if hasattr(self, "wifi_apn_name") and ssid_prefill and self.wifi_apn_name.text() != ssid_prefill:
                    self.wifi_apn_name.setText(ssid_prefill)

                if silent:
                    logging.info(f"Wi-Fi connected, but password unavailable; prefilled SSID={ssid_prefill!r}")
                    return bool(ssid_prefill)

                QMessageBox.information(self, "Wi-Fi",
                                        reason + "\n\nВведите пароль вручную (SSID уже подставлен, если удалось).")

                pwd, ok = QInputDialog.getText(self, "Пароль Wi-Fi",
                                               f"Введите пароль для «{ssid_prefill or 'текущей сети'}»:",
                                               QLineEdit.Password, "")
                if not ok:
                    return False

                changed = False
                if hasattr(self, "wifi_apn_pass") and self.wifi_apn_pass.text() != pwd:
                    self.wifi_apn_pass.setText(pwd); changed = True
                if not silent:
                    QMessageBox.information(self, "Wi-Fi", "Пароль установлен.")
                return changed

            # 4) Не подключено
            if status != 'connected':
                if silent:
                    return False

                msg = reason + "\n\nВключите Wi-Fi и подключитесь к нужной сети,\nили введите SSID/пароль вручную."
                QMessageBox.information(self, "Wi-Fi", msg)

                try:
                    st = get_wifi_status()
                    ssid_prefill = (st.get('ssid') or "").strip()
                except Exception:
                    ssid_prefill = ""

                ssid, ok = QInputDialog.getText(self, "SSID Wi-Fi", "Введите имя сети (SSID):",
                                                QLineEdit.Normal, ssid_prefill)
                if not ok or not ssid.strip():
                    return False

                pwd, ok = QInputDialog.getText(self, "Пароль Wi-Fi",
                                               f"Введите пароль для «{ssid}»:",
                                               QLineEdit.Password, "")
                if not ok:
                    return False

                if hasattr(self, "wifi_apn_name"): self.wifi_apn_name.setText(ssid.strip())
                if hasattr(self, "wifi_apn_pass"): self.wifi_apn_pass.setText(pwd)
                logging.info(f"Wi-Fi manual set: SSID={ssid}")
                QMessageBox.information(self, "Wi-Fi", f"Данные сети «{ssid}» установлены.")
                return True

            return False

        except Exception as e:
            logging.error(f"Wi-Fi autofill error: {e}")
            if not silent:
                QMessageBox.critical(self, "Wi-Fi", f"Не удалось получить/ввести данные Wi-Fi:\n{e}")
            return False

    def autofill_pc_ip(self):
        """
        Определяет локальный IPv4 и подставляет его в поле 'IP адрес сервера 1'.
        Если интерфейсов несколько — даст выбрать.
        """
        try:
            primary = autodetect_pc_ip()
            candidates = list_candidate_ips()
            if not candidates and not primary:
                QMessageBox.warning(self, "Автоопределение IP", "Не удалось найти локальный IPv4 адрес.")
                return

            if len(candidates) > 1:
                current = primary if (primary and primary in candidates) else candidates[0]
                ip, ok = QInputDialog.getItem(
                    self,
                    "Выбор IP ПК",
                    "Выберите локальный IP, на который устройство будет отправлять данные:",
                    candidates,
                    current=candidates.index(current),
                    editable=False
                )
                if not ok:
                    return
                chosen_ip = ip
            else:
                chosen_ip = candidates[0] if candidates else primary

            if hasattr(self, "ip_addr1") and self.ip_addr1 is not None:
                self.ip_addr1.setText(chosen_ip)
            logging.info(f"Автоопределён IP ПК: {chosen_ip}")
            QMessageBox.information(self, "Автоопределение IP", f"Выбран IP ПК: {chosen_ip}")
        except Exception as e:
            logging.error(f"Автоопределение IP завершилось ошибкой: {e}")
            QMessageBox.critical(self, "Ошибка", f"Не удалось определить IP ПК:\n{e}")

# mw_params_mixin.py
import logging
from PyQt5.QtWidgets import QApplication, QMessageBox
import modbus_io as modbus_io
import modbus_read_params as modbus_read_params
import modbus_write_params as modbus_write_params
from autodetect.pc_ip import autodetect_pc_ip

class IOParamsMixin:
    # низкоуровневый IO регистров
    def read_register(self, address, count, unit_id):
        return modbus_io.read_register(self, address, count, unit_id)

    def write_register(self, address, values, unit_id):
        return modbus_io.write_register(self, address, values, unit_id)

    # высокоуровневые операции параметров (ЧТЕНИЕ)
    def read_snmp_parameters(self, unit_id):
        return modbus_read_params.read_snmp_parameters(self, unit_id)

    def read_wifi_parameters(self, unit_id):
        return modbus_read_params.read_wifi_parameters(self, unit_id)

    def read_module_info(self, unit_id):
        return modbus_read_params.read_module_info(self, unit_id)

    # высокоуровневые операции параметров (ЗАПИСЬ)
    def write_snmp_parameters(self, unit_id, parameters):
        return modbus_write_params.write_snmp_parameters(self, unit_id, parameters)

    def write_wifi_parameters(self, unit_id, parameters):
        return modbus_write_params.write_wifi_parameters(self, unit_id, parameters)

    # кнопки «Считать / Записать»
    def read_from_module(self):
        if not self.client:
            QMessageBox.warning(self, "Ошибка", "Нет соединения с модулем")
            logging.warning("Попытка чтения без соединения")
            return

        self.status_label.setText("Чтение из модуля...")
        QApplication.processEvents()
        logging.info("Начато чтение параметров из модуля")

        try:
            unit_id = 1  # адрес устройства Modbus

            self.read_snmp_parameters(unit_id)
            self.read_wifi_parameters(unit_id)
            self.read_module_info(unit_id)

            self.status_label.setText("Чтение завершено успешно")
            logging.info("Чтение параметров успешно завершено")
            QMessageBox.information(self, "Успех", "Параметры успешно считаны из модуля")
        except Exception as e:
            self.status_label.setText("Ошибка при чтении")
            logging.error(f"Ошибка при чтении параметров: {e}")
            QMessageBox.critical(self, "Ошибка", str(e))

    def write_to_module(self):
        if not self.client:
            QMessageBox.warning(self, "Ошибка", "Нет соединения с модулем")
            logging.info("Не удалось подключиться к модулю. Проверьте соединение")
            return

        logging.info("Начата запись параметров в модуль")
        try:
            unit_id = 1  # адрес устройства Modbus

            parameters = {}
            self.write_register(0, [0], unit_id)  # 0 = SNMP

            from defaults import DEFAULTS
            def _int_or_default(widget, default_val):
                try:
                    val = int(widget.text())
                    return val
                except Exception:
                    return default_val

            # SNMP
            parameters['SNMP_PERIOD_NORMAL'] = _int_or_default(self.snmp_period_normal, DEFAULTS["SNMP_PERIOD_NORMAL"])
            parameters['SNMP_PERIOD_FIRE']   = _int_or_default(self.snmp_period_fire,   DEFAULTS["SNMP_PERIOD_FIRE"])
            parameters['SNMP_PERIOD_BREAK']  = _int_or_default(self.snmp_period_break,  DEFAULTS["SNMP_PERIOD_BREAK"])

            # IP и порт
            parameters['IP_ADDR1'] = self.ip_addr1.text().strip()
            if not parameters['IP_ADDR1']:
                try:
                    parameters['IP_ADDR1'] = autodetect_pc_ip() or ""
                except Exception:
                    pass
            parameters['IP_PORT1'] = _int_or_default(self.ip_port1, DEFAULTS["IP_PORT1"])

            # Wi-Fi
            parameters['WIFI_APN_NAME'] = self.wifi_apn_name.text().strip()
            parameters['WIFI_APN_PASS'] = self.wifi_apn_pass.text()

            # Запись
            self.write_snmp_parameters(unit_id, parameters)
            self.write_wifi_parameters(unit_id, parameters)

            # FLASH
            self.write_register(128, [1], unit_id)

            QMessageBox.information(self, "Успех", "Параметры успешно записаны в модуль")
            logging.info("Запись параметров успешно завершена")

        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))
            logging.error(f"Ошибка при записи параметров: {e}")

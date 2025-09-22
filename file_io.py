from PyQt5.QtWidgets import QFileDialog, QMessageBox
import json

def save_to_file(self):
    options = QFileDialog.Options()
    file_name, _ = QFileDialog.getSaveFileName(self, "Сохранить настройки в файл", "", "JSON Files (*.json)", options=options)
    if file_name:
        try:
            # Сбор параметров из интерфейса
            parameters = {}

            # Параметр REGIM
            parameters['REGIM'] = 0 if self.regim_combo.currentIndex() == 0 else 1

            # Параметры SNMP
            parameters['SNMP_PERIOD_NORMAL'] = int(self.snmp_period_normal.text())
            parameters['SNMP_PERIOD_FIRE'] = int(self.snmp_period_fire.text())
            parameters['SNMP_PERIOD_BREAK'] = int(self.snmp_period_break.text())
            parameters['IP_ADDR1'] = self.ip_addr1.text()
            parameters['IP_PORT1'] = int(self.ip_port1.text())
            # Параметры WIFI
            parameters['WIFI_APN_NAME'] = self.wifi_apn_name.text()
            parameters['WIFI_APN_PASS'] = self.wifi_apn_pass.text()

            # Сохранение в файл
            with open(file_name, 'w', encoding='utf-8') as f:
                json.dump(parameters, f, ensure_ascii=False, indent=4)

            QMessageBox.information(self, "Успех", "Настройки успешно сохранены в файл")

        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить настройки в файл: {e}")

def load_from_file(self):
    options = QFileDialog.Options()
    file_name, _ = QFileDialog.getOpenFileName(self, "Загрузить настройки из файла", "", "JSON Files (*.json)", options=options)
    if file_name:
        try:
            with open(file_name, 'r', encoding='utf-8') as f:
                parameters = json.load(f)

            # Параметр REGIM
            regim_value = parameters.get('REGIM', 0)
            self.regim_combo.setCurrentIndex(0 if regim_value == 0 else 1)

            # Загрузка параметров в интерфейс
            self.snmp_period_normal.setText(str(parameters.get('SNMP_PERIOD_NORMAL', '')))
            self.snmp_period_fire.setText(str(parameters.get('SNMP_PERIOD_FIRE', '')))
            self.snmp_period_break.setText(str(parameters.get('SNMP_PERIOD_BREAK', '')))
            self.ip_addr1.setText(parameters.get('IP_ADDR1', ''))
            self.ip_port1.setText(str(parameters.get('IP_PORT1', '')))

            self.wifi_apn_name.setText(parameters.get('WIFI_APN_NAME', ''))
            self.wifi_apn_pass.setText(parameters.get('WIFI_APN_PASS', ''))

            QMessageBox.information(self, "Успех", "Настройки успешно загружены из файла")

        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить настройки из файла: {e}")

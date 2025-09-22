# mw_modbus_mixin.py
import logging
from PyQt5.QtWidgets import QMessageBox
from pymodbus.client import ModbusSerialClient
from autodetect.com_port import autodetect_port
from autodetect.pc_ip import autodetect_pc_ip

class ModbusMixin:
    def init_modbus_connection(self):
        # Всегда закрываем предыдущее соединение
        self.close_modbus_connection()

        # Мягкое автоопределение COM (CH341/CH340), если ещё не выбрано
        if not self.com_port:
            try:
                detected = autodetect_port()
                if detected:
                    self.com_port = detected
                    logging.info(f"Автоопределён порт CH341/CH340: {detected}")
            except Exception as e:
                logging.warning(f"Автоопределение COM-порта не удалось: {e}")

        if not self.com_port:
            self.status_label.setText("Не подключено")
            QMessageBox.warning(self, "Предупреждение", "COM-порт не выбран")
            return

        # Создаём клиента Modbus
        self.client = ModbusSerialClient(
            port=self.com_port,
            baudrate=self.baudrate,
            bytesize=8,
            parity=self.parity,
            stopbits=1,
            timeout=1
        )

        connection = False
        try:
            connection = self.client.connect()
        except Exception as e:
            logging.error(f"Ошибка подключения к {self.com_port}: {e}")
            self.status_label.setText("Не подключено")
            QMessageBox.critical(self, "Ошибка подключения", f"Не удалось подключиться к {self.com_port}:\n{e}")
            return

        if connection:
            self.status_label.setText(f"Подключено к {self.com_port}")
            logging.info(f"Подключено к {self.com_port} со скоростью {self.baudrate}, четность {self.parity}")

            # Мягкая автоподстановка IP ПК, если поле пусто
            try:
                if hasattr(self, "ip_addr1") and not self.ip_addr1.text().strip():
                    ip = autodetect_pc_ip()
                    if ip:
                        self.ip_addr1.setText(ip)
                        logging.info(f"Автоопределён IP ПК: {ip}")
            except Exception as e:
                logging.warning(f"Автоподстановка IP пропущена: {e}")
        else:
            self.status_label.setText("Не подключено")
            logging.error(f"Не удалось подключиться к {self.com_port}")
            QMessageBox.critical(self, "Ошибка подключения", f"Не удалось подключиться к {self.com_port}")

    def close_modbus_connection(self):
        if self.client:
            try:
                self.client.close()
                if self.client.socket:
                    self.client.socket.close()
            except Exception as e:
                logging.error(f"Ошибка при закрытии COM-порта: {e}")
            finally:
                self.client = None

    def closeEvent(self, event):
        self.close_modbus_connection()
        event.accept()

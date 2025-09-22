from PyQt5.QtWidgets import QDialog, QFormLayout, QComboBox, QHBoxLayout, QPushButton, QMessageBox
import serial.tools.list_ports

def show_com_port_dialog(self):
    dialog = QDialog(self)
    dialog.setWindowTitle("Выбор COM-порта")
    layout = QFormLayout(dialog)

    # Получение доступных COM-портов
    ports = serial.tools.list_ports.comports()
    port_list = [port.device for port in ports]
    if not port_list:
        QMessageBox.critical(self, "Ошибка", "COM-порты не обнаружены")
        return

    # Создание выпадающего списка с доступными портами
    self.com_port_combo = QComboBox()
    self.com_port_combo.addItems(port_list)
        # Попробуем выделить CH341/CH340 по умолчанию
    try:
        from autodetect.com_port import autodetect_port
        detected = autodetect_port()
        if detected and detected in port_list:
            self.com_port_combo.setCurrentText(detected)
    except Exception:
        pass

    # Добавление выбора скорости передачи данных
    self.baud_rate_combo = QComboBox()
    self.baud_rate_combo.addItems(['9600', '19200', '38400', '57600', '115200'])
    self.baud_rate_combo.setCurrentText('115200')

    # Добавление выбора четности
    self.parity_combo = QComboBox()
    self.parity_combo.addItems(['N', 'E', 'O'])
    self.parity_combo.setCurrentText('N')

    # Добавление в layout
    layout.addRow("COM-порт:", self.com_port_combo)
    layout.addRow("Скорость (baud rate):", self.baud_rate_combo)
    layout.addRow("Четность (parity):", self.parity_combo)

    # Добавление кнопок
    buttons = QHBoxLayout()
    ok_button = QPushButton("OK")
    cancel_button = QPushButton("Отмена")
    buttons.addWidget(ok_button)
    buttons.addWidget(cancel_button)
    layout.addRow(buttons)

    # Подключение сигналов кнопок
    ok_button.clicked.connect(lambda: self.set_com_port(dialog))
    cancel_button.clicked.connect(dialog.reject)

    dialog.exec_()

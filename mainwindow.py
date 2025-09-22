# mainwindow.py
import logging
import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QTabWidget, QPushButton, QMessageBox, QAction, QInputDialog, QGridLayout)
from PyQt5.QtGui import QIcon
from theme_manager import ThemeManager
import ui_tabs as ui_tabs
from utils import resource_path
from mixins import PrefillMixin, WifiMixin, ModbusMixin, IOParamsMixin, MenuMixin
from autodetect import autodetect_port, autodetect_pc_ip, list_candidate_ips
from autodetect import get_wifi_status, get_current_wifi_credentials_if_connected

logging.basicConfig(
    filename='setting_logs.log',
    filemode='a',
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    level=logging.DEBUG
)

class MainWindow(QMainWindow, PrefillMixin, WifiMixin, ModbusMixin, IOParamsMixin, MenuMixin):
    def __init__(self):
        super().__init__()
        self.theme_manager = ThemeManager()
        self.setWindowTitle("Программатор SMART")
        self.setWindowIcon(QIcon(resource_path("icon.ico"))) # Чтобы увидеть иконку в левом верхнем углу окна PyQt5
        self.setGeometry(100, 100, 300, 450)

        # Параметры связи по умолчанию
        self.com_port = None
        self.baudrate = 115200
        self.parity = 'N'

        self.client = None  # Клиент Modbus

        self.init_ui()
        self.prefill_defaults()          # ← подставим дефолты в пустые поля
        self.prefill_from_autodetect()   # ← затем тихо подставим IP/Wi-Fi, если есть
        self.init_modbus_connection()



    def init_ui(self):
        # Главный виджет и основной layout
        central_widget = QWidget()
        main_layout = QVBoxLayout()
        # Информация об идентификаторе модуля и версии
        id_version_layout = QHBoxLayout()
        self.module_id_label = QLabel("ID модуля:")
        self.module_id_value = QLabel("неизвестно")
        self.version_label = QLabel("Версия прошивки:")
        self.version_value = QLabel("неизвестно")
        id_version_layout.addWidget(self.module_id_label)
        id_version_layout.addWidget(self.module_id_value)
        id_version_layout.addWidget(self.version_label)
        id_version_layout.addWidget(self.version_value)
        # Вкладки с настройками
        self.tabs = QTabWidget()
        bar = self.tabs.tabBar()
        bar.setExpanding(True)  # << вкладки делят строку поровну
        
        self.tabs.setStyleSheet("""
        QTabBar::tab { margin:0; padding:10px 20px; min-height:60px; }  /* высота */
        QTabBar::tab:selected { margin:0; }
        """)
        snmp_widget = self.create_snmp_tab()
        wifi_widget = self.create_wifi_tab()
        self.tabs.addTab(snmp_widget, "Частота отправки сообщений")
        self.wifi_tab_index = self.tabs.addTab(wifi_widget, "Настройки WIFI и сети")
        self.tabs.setTabText( self.tabs.indexOf(snmp_widget), "Частота\nотправки сообщений")
        self.tabs.setTabText( self.wifi_tab_index,          "Настройки Wi-Fi\nи сети")
        
        
        # Кнопки для чтения/записи настроек
        buttons_down_layout = QHBoxLayout()
        #buttons_up_layout = QVBoxLayout()
        buttons_up_layout = QGridLayout()
        self.read_button = QPushButton("Считать")
        self.write_button = QPushButton("Записать")

        buttons_up_layout.addWidget(self.read_button, 1, 1)
        buttons_up_layout.addWidget(self.write_button, 0, 1)

        # Добавляем растягивающиеся колонки по бокам
        buttons_up_layout.setColumnStretch(0, 1)  # Левая растягивающаяся колонка
        buttons_up_layout.setColumnStretch(3, 1)  # Правая растягивающаяся колонка
        
        #center_container.setStyleSheet("margin-left: 50px; margin-right: 50px; alignment: center")
        self.write_button.setStyleSheet("width: 350px; height: 30px; font-size: 22px; border-radius: 20px")
        self.read_button.setStyleSheet("width: 350px; height: 30px; font-size: 22px; border-radius: 20px")

        # Добавляем всё в основной layout
        #main_layout.addLayout(id_version_layout)
        main_layout.addLayout(buttons_up_layout)
        main_layout.addWidget(self.tabs)
        main_layout.addLayout(id_version_layout)
        #main_layout.addLayout(buttons_down_layout)
        
        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)

        # Подключение сигналов к слотам
        self.read_button.clicked.connect(self.read_from_module)
        self.write_button.clicked.connect(self.write_to_module)

        # --- Меню ---
        menubar = self.menuBar()

        self.file_menu = menubar.addMenu("Файл")

        save_action = QAction("Сохранить", self)
        save_action.triggered.connect(self.save_to_file)
        self.file_menu.addAction(save_action)

        load_action = QAction("Загрузить", self)
        load_action.triggered.connect(self.load_from_file)
        self.file_menu.addAction(load_action)

        self.settings_menu = menubar.addMenu("Настройки")

        # Выбор COM-порта
        com_port_action = QAction("Выбор COM-порта", self)
        com_port_action.triggered.connect(self.show_com_port_dialog)
        self.settings_menu.addAction(com_port_action)

        # Автоопределение IP ПК  ← ставим ПОСЛЕ создания меню
        autodetect_ip_action = QAction("Автоопределить IP ПК", self)
        autodetect_ip_action.triggered.connect(self.autofill_pc_ip)
        self.settings_menu.addAction(autodetect_ip_action)

        # Статус-бар
        self.status_label = QLabel("Не подключено")
        self.statusBar().addPermanentWidget(self.status_label)

        # Меню «Лог»
        log_menu = menubar.addMenu("Лог")
        view_log_action = QAction("Открыть лог-файл", self)
        view_log_action.triggered.connect(self.open_log_file)
        log_menu.addAction(view_log_action)
        
        auto_wifi_action = QAction("Автоподставить Wi-Fi (Windows)", self)
        auto_wifi_action.triggered.connect(self.autofill_wifi_from_windows)
        self.settings_menu.addAction(auto_wifi_action)
        
        # Добавляем меню для переключения тем
        self.add_theme_menu()
        
        # Применяем сохранённую тему
        self.theme_manager.apply_theme()

    # --- делегирование во внешние модули (UI части) ---
    def create_snmp_tab(self):
        return ui_tabs.create_snmp_tab(self)

    def create_wifi_tab(self):
        return ui_tabs.create_wifi_tab(self)

    def set_com_port(self, dialog):
        self.com_port = self.com_port_combo.currentText()
        self.baudrate = int(self.baud_rate_combo.currentText())
        parity = self.parity_combo.currentText()
        self.parity = parity

        dialog.accept()

        # Реинициализация соединения Modbus с новыми настройками
        self.init_modbus_connection()

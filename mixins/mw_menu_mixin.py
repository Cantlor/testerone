# mixins/mw_menu_mixin.py
from PyQt5.QtWidgets import QAction, QMessageBox
import dialogs as dialogs
import file_io as file_io

try:
    from utils import open_log_file as _open_log_file
except Exception:
    _open_log_file = None

class MenuMixin:
    def add_theme_menu(self):
        menubar = self.menuBar()
        theme_menu = menubar.addMenu("Тема")

        light_theme_action = QAction("Светлая тема", self)
        light_theme_action.triggered.connect(lambda: self.theme_manager.apply_theme("light"))
        theme_menu.addAction(light_theme_action)

        dark_theme_action = QAction("Тёмная тема", self)
        dark_theme_action.triggered.connect(lambda: self.theme_manager.apply_theme("dark"))
        theme_menu.addAction(dark_theme_action)

        theme_menu.addSeparator()

        toggle_action = QAction("Переключить тему", self)
        toggle_action.setShortcut("Ctrl+T")
        toggle_action.triggered.connect(self.theme_manager.toggle_theme)
        theme_menu.addAction(toggle_action)

    def open_log_file(self):
        if _open_log_file:
            return _open_log_file(self)
        QMessageBox.information(self, "Лог", "Модуль utils не найден в сборке.")

    def show_com_port_dialog(self):
        return dialogs.show_com_port_dialog(self)

    def save_to_file(self):
        return file_io.save_to_file(self)

    def load_from_file(self):
        return file_io.load_from_file(self)

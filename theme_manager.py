# theme_manager.py
import logging
from PyQt5.QtCore import QSettings, QFile, QTextStream
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import QApplication


try:
    from utils import resource_path, open_text_resource
except Exception:
    # аварийный fallback, чтобы не падать в сборке
    import sys
    from pathlib import Path
    def _app_base():
        if getattr(sys, "frozen", False):
            return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)).resolve()
        return Path(__file__).resolve().parent
    def resource_path(*parts) -> str:
        return str(_app_base().joinpath(*parts).resolve())
    def open_text_resource(*parts, encoding: str = "utf-8") -> str:
        return _app_base().joinpath(*parts).read_text(encoding=encoding)
    
    
class ThemeManager:
    def __init__(self):
        self.settings = QSettings("YourCompany", "YourApp")
        self.current_theme = self.settings.value("theme", "dark")
    
    def apply_theme(self, theme_name=None):
        if theme_name:
            self.current_theme = theme_name
            self.settings.setValue("theme", theme_name)
        
        # Загрузка стилей
        style = self.load_theme_styles(self.current_theme)
        app = QApplication.instance().setStyleSheet(style)
        if app:
            app.setStyleSheet(style)

        # Также можно применить системную палитру для тёмной темы
        if self.current_theme == "dark":
            self.apply_dark_palette()
        else:
            self.apply_light_palette()
    
    def load_theme_styles(self, theme_name):
        try:
            file_path = resource_path("themes", f"{theme_name}.css")
            f = QFile(file_path)
            if f.exists() and f.open(QFile.ReadOnly | QFile.Text):
                stream = QTextStream(f)
                text = stream.readAll()
                f.close()
                return text
            else:
                logging.warning(f"CSS не найден: {file_path}")
        except Exception as e:
            logging.warning(f"Ошибка чтения CSS: {e}")

        # fallback
        return self.get_builtin_styles(theme_name)
    
    def get_builtin_styles(self, theme_name):
        if theme_name == "dark":
            return """
            QMainWindow {
                background-color: #2d2d2d;
                color: #ffffff;
            }
            QWidget {
                background-color: #2d2d2d;
                color: #ffffff;
            }
            QLabel {
                color: #ffffff;
            }
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
            }
            QLineEdit, QComboBox {
                background-color: #1e1e1e;
                color: #ffffff;
                border: 1px solid #444444;
                border-radius: 3px;
                padding: 6px;
            }
            QTabWidget::pane {
                border: 1px solid #444444;
                background-color: #1e1e1e;
            }
            """
        else:
            return """
            QMainWindow {
                background-color: #f0f0f0;
                color: #333333;
            }
            QWidget {
                background-color: #f0f0f0;
                color: #333333;
            }
            QLabel {
                color: #333333;
            }
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
            }
            QLineEdit, QComboBox {
                background-color: white;
                color: #333333;
                border: 1px solid #cccccc;
                border-radius: 3px;
                padding: 6px;
            }
            """
    
    def apply_dark_palette(self):
        app = QApplication.instance()
        if not app:
            return
        dark_palette = app.palette()
        pal = app.palette()
        pal.setColor(pal.Window, QColor(45, 45, 45))
        pal.setColor(pal.WindowText, QColor(255, 255, 255))
        pal.setColor(pal.Base, QColor(30, 30, 30))
        pal.setColor(pal.Text, QColor(255, 255, 255))
        pal.setColor(pal.Button, QColor(45, 45, 45))
        pal.setColor(pal.ButtonText, QColor(255, 255, 255))
        app.setPalette(pal)

    def apply_light_palette(self):
        app = QApplication.instance()
        if app:
            app.setPalette(app.style().standardPalette())
    
    def toggle_theme(self):
        self.apply_theme("dark" if self.current_theme == "light" else "light")
    
    def get_current_theme(self):
        return self.current_theme
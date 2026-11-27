"""Warm desktop identity, with the portfolio's fonts bundled for offline use."""
from PySide6.QtGui import QFontDatabase
from ...paths import PROJECT_ROOT

ASSETS = PROJECT_ROOT / 'assets' / 'desktop'
_loaded = False


def load_fonts():
    global _loaded
    if not _loaded:
        for name in ('fraunces', 'geist', 'jetbrains-mono'):
            QFontDatabase.addApplicationFont(str(ASSETS / (name + '.ttf')))
        _loaded = True


STYLE = """
QWidget { color: #292c2d; font-family: 'Geist'; font-size: 14px; }
QMainWindow, QDialog, QWidget#workspace { background: #f6f3ed; }
QWidget#sidebar { background: #ece6dc; border-right: 1px solid #d8d1c6; }
QWidget#dockBody, QScrollArea { background: #f6f3ed; border: 0; }
QLabel#heading { font-family: 'Fraunces'; font-size: 36px; font-weight: 600; }
QLabel#pageHeading { font-family: 'Fraunces'; font-size: 26px; font-weight: 600; }
QLabel#section { font-weight: 600; margin-top: 12px; }
QLabel#muted, QLabel#state { color: #62666a; }
QLabel#technical { font-family: 'JetBrains Mono'; font-size: 12px; color: #555d65; }
QFrame#card { background: #fcfaf7; border: 1px solid #d8d1c6; border-radius: 12px; }
QTextBrowser#conversationHistory { border: 0; background: transparent; }
QPushButton, QToolButton { background: #fcfaf7; border: 1px solid #c9c1b5;
    border-radius: 8px; padding: 10px 14px; }
QPushButton:hover, QToolButton:hover { background: #e4eaf0; border-color: #48779e; }
QPushButton#primary { background: #48779e; color: white; border-color: #48779e; font-weight: 600; }
QPushButton#nav { text-align: left; background: transparent; border: 1px solid transparent; }
QPushButton#nav:checked { background: #d4dfe8; color: #203f59; }
QPushButton:disabled, QToolButton:disabled { color: #858583; background: #eeeae4; border-color: #ddd7ce; }
QPushButton#primary:disabled { color: #858583; background: #eeeae4; border-color: #ddd7ce; }
QLineEdit, QSpinBox, QDoubleSpinBox, QListWidget, QComboBox, QPlainTextEdit, QTextBrowser {
    background: #fcfaf7; color: #292c2d; border: 1px solid #c9c1b5;
    border-radius: 8px; padding: 8px; selection-background-color: #b7cede;
    selection-color: #182b3c; }
QComboBox { min-height: 25px; }
QComboBox QAbstractItemView { background: #fcfaf7; color: #292c2d; selection-background-color: #d4dfe8; }
QCheckBox { spacing: 8px; padding: 7px 0; }
QCheckBox::indicator { width: 16px; height: 16px; }
QSlider::groove:horizontal { height: 4px; background: #d8d1c6; border-radius: 2px; }
QSlider::handle:horizontal { background: #48779e; width: 14px; margin: -5px 0; border-radius: 7px; }
QScrollBar:vertical { background: #eee9e1; width: 10px; }
QScrollBar::handle:vertical { background: #b5b0a8; min-height: 24px; border-radius: 4px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QStatusBar { background: #ece6dc; color: #62666a; font-size: 12px; }
QMenu { background: #fcfaf7; border: 1px solid #c9c1b5; padding: 6px; }
QMenu::item { padding: 8px 20px; }
QMenu::item:selected { background: #d4dfe8; }
QPushButton:focus, QToolButton:focus, QComboBox:focus, QPlainTextEdit:focus,
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus { border: 2px solid #48779e; }
"""

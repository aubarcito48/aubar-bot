"""Warm desktop identity, with the portfolio's fonts bundled for offline use."""
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QFontDatabase, QIcon, QPainter, QPainterPath, QPen, QPixmap, QColor
from ...paths import PROJECT_ROOT

ASSETS = PROJECT_ROOT / 'assets' / 'desktop'
CARD_RADIUS = 12
_loaded = False


def load_fonts():
    global _loaded
    if not _loaded:
        for name in ('fraunces', 'geist', 'jetbrains-mono'):
            QFontDatabase.addApplicationFont(str(ASSETS / (name + '.ttf')))
        _loaded = True


def navigation_icon(name):
    """Small original line icons, rendered by Qt without extra dependencies."""
    pixmap = QPixmap(44, 44)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(2, 2)
    painter.setPen(QPen(QColor('#465b6b'), 1.5, Qt.PenStyle.SolidLine,
                        Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    if name == 'Inicio':
        path = QPainterPath(QPointF(2, 10))
        for x, y in ((11, 2), (20, 10), (17, 10), (17, 20), (5, 20), (5, 10)):
            path.lineTo(x, y)
        painter.drawPath(path)
        painter.drawRect(QRectF(9, 14, 4, 6))
    elif name == 'Conversación':
        painter.drawRoundedRect(QRectF(2, 3, 18, 13), 4, 4)
        painter.drawLine(7, 16, 5, 20)
        painter.drawLine(5, 20, 12, 16)
    elif name == 'Cámara':
        painter.drawRoundedRect(QRectF(2, 6, 18, 13), 3, 3)
        painter.drawEllipse(QRectF(8, 9, 6, 6))
        painter.drawLine(7, 6, 9, 3)
        painter.drawLine(9, 3, 14, 3)
        painter.drawLine(14, 3, 16, 6)
    elif name == 'Proyección':
        painter.drawRect(QRectF(2, 3, 18, 12))
        painter.drawLine(11, 15, 11, 21)
        painter.drawLine(6, 21, 16, 21)
    elif name == 'Dispositivos':
        painter.drawRoundedRect(QRectF(6, 6, 10, 10), 2, 2)
        for position in (8, 14):
            painter.drawLine(position, 2, position, 6)
            painter.drawLine(position, 16, position, 20)
            painter.drawLine(2, position, 6, position)
            painter.drawLine(16, position, 20, position)
    elif name == 'Conexiones':
        painter.drawEllipse(QRectF(2, 8, 5, 5))
        painter.drawEllipse(QRectF(15, 2, 5, 5))
        painter.drawEllipse(QRectF(15, 15, 5, 5))
        painter.drawLine(7, 10, 15, 5)
        painter.drawLine(7, 11, 15, 17)
    else:
        for y, x in ((5, 8), (11, 15), (17, 6)):
            painter.drawLine(2, y, 20, y)
            painter.drawEllipse(QRectF(x-2, y-2, 4, 4))
    painter.end()
    return QIcon(pixmap)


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
QFrame#card { background: #fcfaf7; border: 1px solid #d8d1c6; border-radius: CARD_RADIUSpx; }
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
""".replace('CARD_RADIUS', str(CARD_RADIUS))

"""Clean projector output driven by the desktop's existing animation frames."""
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QImage, QPainter, QPainterPath
from PySide6.QtWidgets import QWidget


from .theme import CARD_RADIUS


class ProjectionWindow(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent, Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.setWindowTitle('Aubar · Proyección')
        self.setCursor(Qt.CursorShape.BlankCursor)
        self.setStyleSheet('background: #000000;')
        self.image = QImage()
        self.scale_percent = 100
        self.offset_x = 0
        self.offset_y = 0
        self.mirror = False
        self.resize(1280, 720)

    def present(self, screen):
        self.hide()
        self.setWindowState(Qt.WindowState.WindowNoState)
        self.setScreen(screen)
        self.setGeometry(screen.geometry())
        self.showFullScreen()
        self.raise_()
        self.activateWindow()

    def set_framing(self, scale, x, y, mirror):
        self.scale_percent = max(20, min(100, int(scale)))
        self.offset_x = max(-100, min(100, int(x)))
        self.offset_y = max(-100, min(100, int(y)))
        self.mirror = bool(mirror)
        self.update()

    def set_image(self, image):
        self.image = image.copy()
        self.update()

    def target_rect(self):
        if self.image.isNull():
            return QRectF()
        scale = min(self.width()/self.image.width(), self.height()/self.image.height()) * self.scale_percent/100
        width, height = self.image.width()*scale, self.image.height()*scale
        margin_x, margin_y = (self.width()-width)/2, (self.height()-height)/2
        return QRectF(margin_x*(1+self.offset_x/100), margin_y*(1+self.offset_y/100), width, height)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), Qt.GlobalColor.black)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if not self.image.isNull():
            if self.mirror:
                painter.translate(self.target_rect().center().x()*2, 0)
                painter.scale(-1, 1)
            clip = QPainterPath()
            clip.addRoundedRect(self.target_rect(), CARD_RADIUS, CARD_RADIUS)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setClipPath(clip)
            painter.drawImage(self.target_rect(), self.image)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)

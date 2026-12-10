"""Clean projector output driven by the desktop's existing animation frames."""
from PySide6.QtCore import Qt, QRectF, Signal, QTimer
from PySide6.QtGui import QImage, QPainter, QPainterPath, QColor, QPen
from PySide6.QtWidgets import QWidget


from .theme import CARD_RADIUS


class ProjectionWindow(QWidget):
    scaleChanged = Signal(int)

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
        self._drag = None
        self._show_grip = False
        self.setMouseTracking(True)
        self._grip_timer = QTimer(self)
        self._grip_timer.setSingleShot(True)
        self._grip_timer.setInterval(1500)
        self._grip_timer.timeout.connect(self.hide_grip)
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
            painter.save()
            if self.mirror:
                painter.translate(self.target_rect().center().x()*2, 0)
                painter.scale(-1, 1)
            clip = QPainterPath()
            clip.addRoundedRect(self.target_rect(), CARD_RADIUS, CARD_RADIUS)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setClipPath(clip)
            painter.drawImage(self.target_rect(), self.image)
            painter.restore()
            if self._show_grip or self._drag is not None:
                corner = self.target_rect().bottomRight()
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                painter.setPen(QPen(QColor('#365f80'), 2))
                for length in (6, 11, 16):
                    painter.drawLine(int(corner.x()-length-7), int(corner.y()-7),
                                     int(corner.x()-7), int(corner.y()-length-7))

    def grip_rect(self):
        rect = self.target_rect()
        if rect.isEmpty():
            return QRectF()
        return QRectF(rect.right()-30, rect.bottom()-30, 30, 30)

    def hide_grip(self):
        if self._drag is None:
            self._show_grip = False
            self.setCursor(Qt.CursorShape.BlankCursor)
            self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.grip_rect().contains(event.position()):
            self._drag = (event.position(), self.target_rect().size(), self.scale_percent)
            self._show_grip = True
            self._grip_timer.stop()
            self.setCursor(Qt.CursorShape.SizeFDiagCursor)
            self.update()
            event.accept()
        else:
            super().mousePressEvent(event)

    def resize_from_pointer(self, position):
        origin, size, original_scale = self._drag
        delta = position-origin
        # Project movement onto the diagonal, preserving proportions and framing.
        growth = 2*(delta.x()*size.width()+delta.y()*size.height()) / (
            size.width()**2+size.height()**2)
        scale = max(20, min(100, round(original_scale*(1+growth))))
        if scale != self.scale_percent:
            self.set_framing(scale, self.offset_x, self.offset_y, self.mirror)
            self.scaleChanged.emit(scale)

    def mouseMoveEvent(self, event):
        if self._drag is not None:
            self.resize_from_pointer(event.position())
        else:
            self._show_grip = self.target_rect().contains(event.position())
            self.setCursor(Qt.CursorShape.SizeFDiagCursor if self.grip_rect().contains(event.position())
                           else Qt.CursorShape.BlankCursor)
            self._grip_timer.start()
            self.update()
        event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._drag is not None:
            self.resize_from_pointer(event.position())
            self._drag = None
            self._grip_timer.start()
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def leaveEvent(self, event):
        self.hide_grip()
        super().leaveEvent(event)

    def closeEvent(self, event):
        self._drag = None
        self._grip_timer.stop()
        self.hide_grip()
        super().closeEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)

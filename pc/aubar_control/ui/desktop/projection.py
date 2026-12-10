"""Clean projector output driven by the desktop's existing animation frames."""
import numpy as np

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QWidget


def connected_region(allowed, seeds):
    reached = seeds & allowed
    while True:
        expanded = reached.copy()
        expanded[1:] |= reached[:-1]
        expanded[:-1] |= reached[1:]
        expanded[:, 1:] |= reached[:, :-1]
        expanded[:, :-1] |= reached[:, 1:]
        expanded &= allowed
        if np.array_equal(expanded, reached):
            return reached
        reached = expanded


def projection_image(image):
    """Remove edge-connected light scenery, retaining enclosed face highlights.

    This matte targets the existing light-room footage. It is deliberately not
    a general person segmenter; new backgrounds need a separately authored matte.
    Work at source resolution, never at projector resolution.
    """
    if image.isNull():
        return QImage()
    source = image.convertToFormat(QImage.Format.Format_RGBA8888)
    pixels = np.frombuffer(source.constBits(), dtype=np.uint8).reshape(
        source.height(), source.bytesPerLine())[:, :source.width()*4].reshape(
            source.height(), source.width(), 4).copy()
    rgb = pixels[..., :3].astype(np.int16)
    light = (rgb.min(axis=2) >= 155) & (np.ptp(rgb, axis=2) <= 65)
    light |= pixels[..., 3] == 0
    background = np.zeros(light.shape, dtype=bool)
    background[0] = light[0]
    background[-1] = light[-1]
    background[:, 0] = light[:, 0]
    background[:, -1] = light[:, -1]
    background = connected_region(light, background)
    foreground = ~background & (pixels[..., 3] > 0)
    # The authored footage keeps Aubar's torso in the centre. Keep its connected
    # silhouette and discard isolated remnants of furniture near the frame edges.
    ys, xs = np.nonzero(foreground)
    if len(xs):
        nearest = np.argmin((xs-source.width()*.5)**2 + (ys-source.height()*.5)**2)
        seed = np.zeros(light.shape, dtype=bool)
        seed[ys[nearest], xs[nearest]] = True
        foreground = connected_region(foreground, seed)
    pixels[~foreground] = 0
    return QImage(pixels.data, source.width(), source.height(), source.width()*4,
                  QImage.Format.Format_RGBA8888).copy()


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
        self.image = projection_image(image)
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
            painter.drawImage(self.target_rect(), self.image)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)

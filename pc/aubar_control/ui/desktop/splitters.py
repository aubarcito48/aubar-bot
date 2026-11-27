"""Visible, keyboard-accessible resize handles for the desktop panels."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QColor
from PySide6.QtWidgets import QSplitter, QSplitterHandle


class ResizeHandle(QSplitterHandle):
    def __init__(self, splitter):
        super().__init__(Qt.Orientation.Horizontal, splitter)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.SplitHCursor)
        self.setAccessibleName(splitter.label)
        self.setToolTip(splitter.label+' · Arrastrá o usá las flechas. Doble clic para restaurar.')

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setPen(QColor('#48779e' if self.hasFocus() or self.underMouse() else '#a9a195'))
        x, y = self.width()//2, self.height()//2
        for offset in (-8, 0, 8):
            painter.drawLine(x-1, y+offset, x+1, y+offset)

    def keyPressEvent(self, event):
        splitter = self.splitter()
        if event.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            delta = -16 if event.key() == Qt.Key.Key_Left else 16
            splitter.moveSplitter(self.x()+delta, 1)
            event.accept()
        elif event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            splitter.reset_requested()
            event.accept()
        else:
            super().keyPressEvent(event)

    def mouseDoubleClickEvent(self, event):
        self.splitter().reset_requested()
        event.accept()


class AdjustableSplitter(QSplitter):
    def __init__(self, label, parent=None):
        self.label = label
        self.reset_requested = lambda: None
        super().__init__(Qt.Orientation.Horizontal, parent)
        self.setHandleWidth(12)
        self.setChildrenCollapsible(False)

    def createHandle(self):
        return ResizeHandle(self)

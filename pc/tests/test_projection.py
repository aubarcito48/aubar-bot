"""Projector rendering tests without microphone, speakers or external services."""
import unittest

from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QImage, QColor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from pc.aubar_control.ui.desktop.projection import ProjectionWindow


class ProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.window = ProjectionWindow()

    def tearDown(self):
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()

    def frame(self):
        image = QImage(20, 30, QImage.Format.Format_RGBA8888)
        image.fill(QColor('#eeeeee'))
        for y in range(5, 25):
            for x in range(5, 15):
                image.setPixelColor(x, y, QColor('#505050'))
        image.setPixelColor(10, 10, QColor('white'))
        image.setPixelColor(1, 1, QColor('#505050'))
        return image

    def test_projection_keeps_complete_original_frame_and_background(self):
        source = self.frame()
        self.window.set_image(source)
        self.assertEqual(self.window.image, source)
        source.fill(QColor('red'))
        self.assertEqual(self.window.image.pixelColor(0, 0), QColor('#eeeeee'))

    def test_centered_proportional_frame_and_pure_black_output(self):
        self.window.resize(800, 600)
        self.window.set_image(self.frame())
        self.window.show()
        self.app.processEvents()
        rect = self.window.target_rect()
        self.assertAlmostEqual(rect.center().x(), 400)
        self.assertAlmostEqual(rect.center().y(), 300)
        self.assertAlmostEqual(rect.width()/rect.height(), 2/3)
        output = self.window.grab().toImage()
        self.assertEqual(output.pixelColor(0, 0), QColor('black'))
        self.assertEqual(output.pixelColor(270, 60), QColor('#eeeeee'))
        self.assertEqual(output.pixelColor(200, 0), QColor('black'))
        self.assertEqual(output.pixelColor(400, 300), QColor('#505050'))

    def test_empty_frames_clear_output_and_escape_closes_only_projection(self):
        self.window.set_image(self.frame())
        self.window.showFullScreen()
        self.app.processEvents()
        self.assertTrue(self.window.isFullScreen())
        self.window.set_image(QImage())
        self.assertEqual(self.window.grab().toImage().pixelColor(0, 0), QColor('black'))
        QTest.keyClick(self.window, Qt.Key.Key_Escape)
        self.assertFalse(self.window.isVisible())

    def test_framing_stays_inside_output_at_extreme_positions(self):
        self.window.resize(800, 600)
        self.window.set_image(self.frame())
        for scale in (20, 60, 100):
            for offset in (-100, 0, 100):
                self.window.set_framing(scale, offset, offset, False)
                rect = self.window.target_rect()
                self.assertGreaterEqual(rect.left(), 0)
                self.assertGreaterEqual(rect.top(), 0)
                self.assertLessEqual(rect.right(), 800)
                self.assertLessEqual(rect.bottom(), 600)
        self.window.set_framing(-10, -500, 500, False)
        self.assertEqual(self.window.scale_percent, 20)
        self.assertEqual(self.window.offset_x, -100)
        self.assertEqual(self.window.offset_y, 100)

    def test_mirror_flips_character_inside_same_displaced_frame(self):
        image = QImage(20, 30, QImage.Format.Format_RGBA8888)
        image.fill(QColor('#505050'))
        for y in range(30):
            for x in range(10):
                image.setPixelColor(x, y, QColor('red'))
        self.window.resize(800, 600)
        self.window.set_image(image)
        self.window.set_framing(50, 50, 0, False)
        self.window.show()
        self.app.processEvents()
        rect = self.window.target_rect()
        point = rect.topLeft().toPoint()
        point.setX(point.x()+20)
        point.setY(point.y()+20)
        self.assertEqual(self.window.grab().toImage().pixelColor(point), QColor('red'))
        self.window.set_framing(50, 50, 0, True)
        self.assertEqual(self.window.target_rect(), rect)
        self.assertEqual(self.window.grab().toImage().pixelColor(point), QColor('#505050'))

    def test_present_uses_selected_screen(self):
        screen = self.app.screens()[0]
        self.window.present(screen)
        self.app.processEvents()
        self.assertEqual(self.window.screen(), screen)
        self.assertTrue(self.window.isFullScreen())

    def drag_grip(self, delta):
        start = self.window.grip_rect().center().toPoint()
        QTest.mouseMove(self.window, start)
        QTest.mousePress(self.window, Qt.MouseButton.LeftButton, pos=start)
        QTest.mouseMove(self.window, start+delta)
        QTest.mouseRelease(self.window, Qt.MouseButton.LeftButton, pos=start+delta)

    def test_corner_drag_resizes_both_ways_without_distorting_or_mirroring_grip(self):
        self.window.resize(800, 600)
        self.window.set_image(self.frame())
        self.window.set_framing(70, 0, 0, True)
        self.window.show()
        self.app.processEvents()
        changes = []
        self.window.scaleChanged.connect(changes.append)
        self.drag_grip(QPoint(-30, -50))
        smaller = self.window.scale_percent
        self.assertLess(smaller, 70)
        self.drag_grip(QPoint(30, 50))
        self.assertGreater(self.window.scale_percent, smaller)
        rect = self.window.target_rect()
        self.assertAlmostEqual(rect.width()/rect.height(), 2/3)
        self.assertAlmostEqual(rect.center().x(), 400)
        self.assertAlmostEqual(rect.center().y(), 300)
        self.assertTrue(self.window.mirror)
        self.assertGreaterEqual(len(changes), 2)
        self.assertIsNone(self.window._drag)
        self.window.hide_grip()
        self.assertFalse(self.window._show_grip)
        self.assertEqual(self.window.cursor().shape(), Qt.CursorShape.BlankCursor)

    def test_drag_outside_grip_does_not_resize(self):
        self.window.set_image(self.frame())
        self.window.set_framing(60, 0, 0, False)
        self.window.show()
        self.app.processEvents()
        point = self.window.target_rect().center().toPoint()
        QTest.mousePress(self.window, Qt.MouseButton.LeftButton, pos=point)
        QTest.mouseMove(self.window, point+QPoint(30, 30))
        QTest.mouseRelease(self.window, Qt.MouseButton.LeftButton, pos=point+QPoint(30, 30))
        self.assertEqual(self.window.scale_percent, 60)


if __name__ == '__main__':
    unittest.main()

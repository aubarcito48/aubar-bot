"""Desktop navigation tests without microphone, serial or network access."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage, QColor
from PySide6.QtTest import QTest
from PySide6.QtCore import Qt, QPoint
from pc.aubar_control.ui.desktop.window import AubarWindow, AvatarView


class DesktopLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.settings = QSettings(str(Path(self.temp.name)/'ui.ini'), QSettings.Format.IniFormat)
        self.runtime = Mock(
            connected=False, busy=False, recording=False, auto=False,
            auto_starting=False, auto_ready=False, jobs={},
            session=SimpleNamespace(port=None, alert_supported=None),
            speech=SimpleNamespace(articulating=False, busy=False),
        )
        self.runtime.tick.return_value = []
        with patch('pc.aubar_control.ui.desktop.window.PortraitPlayer', side_effect=OSError('fixture')):
            self.window = AubarWindow(runtime=self.runtime, scan=False, settings=self.settings)
        self.window.timer.stop()

    def tearDown(self):
        self.window.close()
        self.window.deleteLater()
        self.app.processEvents()
        self.temp.cleanup()

    def test_navigation_preserves_chat_draft_and_does_not_open_camera(self):
        self.window.composer.setPlainText('Mi borrador')
        before = self.window.chat.toPlainText()
        for name in ('Conexiones', 'Dispositivos', 'Ajustes', 'Conversación', 'Inicio'):
            self.window.nav_buttons[name].click()
            self.assertIs(self.window.stack.currentWidget(), self.window.pages[name])
            self.assertTrue(self.window.nav_buttons[name].isChecked())
        self.assertEqual(self.window.composer.toPlainText(), 'Mi borrador')
        self.assertEqual(self.window.chat.toPlainText(), before)
        self.assertIsNone(self.window.vision_dialog)
        self.runtime.scan.assert_not_called()

    def test_prompt_routes_to_conversation_and_send_reuses_runtime(self):
        self.window.prompt('Hola')
        self.assertIs(self.window.stack.currentWidget(), self.window.pages['Conversación'])
        self.runtime.send.return_value = False
        self.window.send_button.click()
        self.assertEqual(self.window.composer.toPlainText(), 'Hola')
        self.runtime.send.return_value = True
        self.window.send_button.click()
        self.runtime.send.assert_called_with('Hola')
        self.assertEqual(self.window.composer.toPlainText(), '')

    def test_legacy_layout_is_not_restored_and_close_stops_runtime(self):
        self.settings.setValue('layout', b'obsolete docks')
        self.window._restore_layout()
        self.assertIs(self.window.stack.currentWidget(), self.window.home)
        self.window.close()
        self.window.close()
        self.runtime.close.assert_called_once()
        self.assertEqual(self.settings.value('desktopLayoutVersion'), 2)

    def test_home_and_conversation_share_one_live_chat(self):
        panel = self.window.chat_panel
        self.assertIs(panel.parentWidget(), self.window.home_content)
        self.window.navigate('Conversación')
        self.assertIs(panel.parentWidget(), self.window.chat_page)
        self.window.append('Aubar', 'Respuesta nueva')
        self.window.navigate('Inicio')
        self.assertIs(panel.parentWidget(), self.window.home_content)
        self.assertIn('Respuesta nueva', self.window.chat.toPlainText())

    def test_projection_shares_live_frames_without_changing_audio_or_draft(self):
        image = QImage(20, 30, QImage.Format.Format_RGBA8888)
        image.fill(QColor('#505050'))
        self.window.current_image = image
        self.window.player = Mock(bank=SimpleNamespace(width=20, height=30))
        self.window.player.render.return_value = bytes(image.constBits())
        self.window.composer.setPlainText('Conservar borrador')
        self.runtime.auto = True
        self.runtime.reset_mock()
        self.window.projection_button.click()
        self.app.processEvents()
        self.assertTrue(self.window.projection.isFullScreen())
        self.assertEqual(self.runtime.mock_calls, [])
        self.window.tick()
        self.assertEqual(self.window.projection.image.pixelColor(10, 15), QColor('#505050'))
        QTest.keyClick(self.window.projection, Qt.Key.Key_Escape)
        self.assertFalse(self.window.projection.isVisible())
        self.assertTrue(self.runtime.auto)
        self.assertEqual(self.window.composer.toPlainText(), 'Conservar borrador')
        self.runtime.close.assert_not_called()
        self.runtime.stop_voice.assert_not_called()
        self.window.show_projection()
        self.window.close()
        self.assertFalse(self.window.projection.isVisible())

    def test_projection_unavailable_does_not_open_blank_window(self):
        self.window.projection_button.click()
        self.assertFalse(self.window.projection.isVisible())
        self.assertIn('no está disponible', self.window.state.text())

    def test_projection_controls_persist_and_reset_without_audio_changes(self):
        self.window.navigate('Proyección')
        self.window.projection_sliders['scale'].setValue(65)
        self.window.projection_sliders['x'].setValue(-40)
        self.window.projection_sliders['y'].setValue(20)
        self.window.projection_mirror.setChecked(True)
        self.window.save_projection_screen(0)
        self.window.close()
        with patch('pc.aubar_control.ui.desktop.window.PortraitPlayer', side_effect=OSError('fixture')):
            self.window = AubarWindow(runtime=self.runtime, scan=False, settings=self.settings)
        self.window.timer.stop()
        self.assertEqual(self.window.projection.scale_percent, 65)
        self.assertEqual(self.window.projection.offset_x, -40)
        self.assertEqual(self.window.projection.offset_y, 20)
        self.assertTrue(self.window.projection.mirror)
        self.assertEqual(self.window.projection_screens.currentData(), self.app.screens()[0])
        self.runtime.reset_mock()
        self.window.reset_projection()
        self.assertEqual(self.window.projection.scale_percent, 100)
        self.assertEqual(self.window.projection.offset_x, 0)
        self.assertEqual(self.window.projection.offset_y, 0)
        self.assertFalse(self.window.projection.mirror)
        self.assertEqual(self.runtime.mock_calls, [])

    def test_missing_saved_projector_falls_back_to_available_screen(self):
        self.settings.setValue('projection/screen', 'unplugged-projector')
        self.window.refresh_projection_screens()
        self.assertIn(self.window.projection_screens.currentData(), self.app.screens())

    def test_projector_drag_updates_size_control_and_saved_preference(self):
        image = QImage(20, 30, QImage.Format.Format_RGBA8888)
        image.fill(QColor('#eeeeee'))
        projection = self.window.projection
        projection.set_image(image)
        self.window.projection_sliders['scale'].setValue(80)
        projection.showFullScreen()
        self.app.processEvents()
        self.runtime.reset_mock()
        start = projection.grip_rect().center().toPoint()
        end = start-QPoint(40, 60)
        QTest.mousePress(projection, Qt.MouseButton.LeftButton, pos=start)
        QTest.mouseMove(projection, end)
        QTest.mouseRelease(projection, Qt.MouseButton.LeftButton, pos=end)
        self.assertLess(projection.scale_percent, 80)
        self.assertEqual(self.window.projection_sliders['scale'].value(), projection.scale_percent)
        self.assertEqual(int(self.settings.value('projection/scale')), projection.scale_percent)
        self.assertEqual(self.runtime.mock_calls, [])

    def test_home_microphone_uses_selected_input_and_stops_same_recording(self):
        self.window.inputs.addItem('Micrófono de prueba', 7)
        self.window.tick()
        self.window.home_record.click()
        self.runtime.start_recording.assert_called_once_with(7)
        self.runtime.recording = True
        self.window.tick()
        self.window.home_record.click()
        self.runtime.finish_recording.assert_called_once()
        self.assertIn('Terminar', self.window.home_record.text())
        self.runtime.recording = False
        self.window.inputs.clear()
        self.window.tick()
        self.assertFalse(self.window.home_record.isEnabled())

    def test_summary_uses_actual_device_state_and_camera_stays_off(self):
        self.window.tick()
        self.assertEqual(self.window.summary_labels['ESP32'].text(), 'Desconectado')
        self.assertEqual(self.window.summary_labels['Cámara'].text(), 'Apagada')
        self.runtime.connected = True
        self.runtime.session.port = 'COM3'
        self.window.tick()
        self.assertEqual(self.window.summary_labels['ESP32'].text(), 'Conectado · COM3')
        self.assertIsNone(self.window.vision_dialog)

    def test_avatar_preserves_complete_original_framing(self):
        self.window.resize(820, 650)
        self.window.show()
        self.app.processEvents()
        image = QImage(172, 320, QImage.Format.Format_RGB32)
        self.window.avatar.set_image(image)
        avatar = self.window.avatar
        self.assertEqual(avatar.item.pixmap().size(), image.size())
        bounds = avatar.item.sceneBoundingRect()
        self.assertLessEqual(bounds.width(), avatar.viewport().width())
        self.assertLessEqual(bounds.height(), avatar.viewport().height())
        # Qt expands the painted bounds by half a pixel for smooth sampling.
        self.assertAlmostEqual(bounds.width()/bounds.height(), 172/320, delta=.003)
        self.window.home_content.setSizes([440, 300])
        self.app.processEvents()
        bounds = avatar.item.sceneBoundingRect()
        self.assertGreaterEqual(bounds.left(), 0)
        self.assertLessEqual(bounds.right(), avatar.viewport().width())
        self.assertLessEqual(bounds.height(), avatar.viewport().height())
        self.assertGreaterEqual(bounds.top(), 0)
        self.assertLessEqual(bounds.bottom(), avatar.viewport().height())
        original_width = bounds.width()
        avatar.set_zoom(60)
        self.assertAlmostEqual(avatar.item.sceneBoundingRect().width(), original_width*.6, delta=1)

    def test_successive_same_size_frames_are_painted_without_window_interaction(self):
        class ObservedAvatar(AvatarView):
            def __init__(self):
                super().__init__()
                self.painted = []

            def paintEvent(self, event):
                super().paintEvent(event)
                if not self.item.pixmap().isNull():
                    self.painted.append(self.item.pixmap().toImage().pixelColor(0, 0).name())

        avatar = ObservedAvatar()
        try:
            avatar.resize(240, 400)
            avatar.show()
            QTest.qWait(100)
            for red in range(20, 180, 20):
                image = QImage(172, 320, QImage.Format.Format_RGB32)
                color = QColor(red, 40, 60)
                image.fill(color)
                avatar.set_image(image)
                # Let the event loop paint naturally; grabbing the widget or
                # resizing it would force a repaint and conceal the regression.
                QTest.qWait(70)
                self.assertIn(color.name(), avatar.painted)
        finally:
            avatar.close()
            avatar.deleteLater()

    def test_enter_sends_and_shift_enter_keeps_multiline_draft(self):
        self.window.navigate('Conversación')
        self.window.composer.setPlainText('Primera línea')
        self.window.composer.moveCursor(self.window.composer.textCursor().MoveOperation.End)
        QTest.keyClick(self.window.composer, Qt.Key.Key_Return, Qt.KeyboardModifier.ShiftModifier)
        self.runtime.send.assert_not_called()
        self.assertIn('\n', self.window.composer.toPlainText())
        QTest.keyClick(self.window.composer, Qt.Key.Key_Return)
        self.runtime.send.assert_called_once()

    def test_manual_portrait_split_is_not_overwritten_by_playback(self):
        self.window.resize(1440, 900)
        self.window.show()
        self.app.processEvents()
        image = QImage(172, 320, QImage.Format.Format_RGB32)
        self.window.avatar.set_image(image)
        self.window.home_content.setSizes([320, 700])
        self.app.processEvents()
        before = self.window.home_content.sizes()
        self.window.tick()
        self.app.processEvents()
        panel = self.window.assistant_panel
        self.assertEqual(self.window.home_content.sizes(), before)
        self.assertGreater(self.window.chat_panel.width(), panel.width())
        self.assertEqual(self.window.avatar.item.pixmap().size(), image.size())

    def test_sidebar_can_collapse_expand_and_resize_with_keyboard(self):
        self.window.show()
        self.app.processEvents()
        self.window.toggle_sidebar()
        self.app.processEvents()
        self.assertLess(self.window.shell_splitter.sizes()[0], 140)
        self.assertEqual(self.window.nav_buttons['Inicio'].text(), '')
        self.assertEqual(self.window.nav_buttons['Inicio'].accessibleName(), 'Inicio')
        self.window.toggle_sidebar()
        self.app.processEvents()
        self.assertGreaterEqual(self.window.shell_splitter.sizes()[0], 140)
        handle = self.window.shell_splitter.handle(1)
        before = self.window.shell_splitter.sizes()[0]
        QTest.keyClick(handle, Qt.Key.Key_Right)
        self.assertGreater(self.window.shell_splitter.sizes()[0], before)

    def test_home_split_survives_navigation_and_is_saved_from_chat_page(self):
        self.window.show()
        self.app.processEvents()
        self.window.home_content.setSizes([310, 600])
        before = self.window.home_content.sizes()
        self.window.navigate('Conversación')
        self.window.navigate('Inicio')
        self.app.processEvents()
        after = self.window.home_content.sizes()
        self.assertLess(abs(after[0]-before[0]), 3)
        self.window.navigate('Conversación')
        self.window.close()
        self.assertTrue(self.settings.value('homeSplitter'))
        self.assertTrue(self.settings.value('sidebarSplitter'))

    def test_saved_widths_restore_after_reopening_including_collapsed_menu(self):
        self.window.show()
        self.app.processEvents()
        self.window.shell_splitter.setSizes([270, 900])
        self.window.sidebar_resized()
        expanded = self.window.shell_splitter.sizes()[0]
        self.window.home_content.setSizes([260, 600])
        ratio = self.window.home_content.sizes()[0]/sum(self.window.home_content.sizes())
        self.window.toggle_sidebar()
        self.window.close()
        with patch('pc.aubar_control.ui.desktop.window.PortraitPlayer', side_effect=OSError('fixture')):
            self.window = AubarWindow(runtime=self.runtime, scan=False, settings=self.settings)
        self.window.timer.stop()
        self.window.show()
        self.app.processEvents()
        self.assertLess(self.window.shell_splitter.sizes()[0], 140)
        actual = self.window.home_content.sizes()
        self.assertAlmostEqual(actual[0]/sum(actual), ratio, delta=.03)
        self.window.toggle_sidebar()
        self.app.processEvents()
        self.assertAlmostEqual(self.window.shell_splitter.sizes()[0], expanded, delta=3)

    def test_dragging_portrait_handle_changes_panel_width(self):
        self.window.show()
        self.app.processEvents()
        splitter = self.window.home_content
        handle = splitter.handle(1)
        before = splitter.sizes()[0]
        center = handle.rect().center()
        QTest.mousePress(handle, Qt.MouseButton.LeftButton, pos=center)
        QTest.mouseMove(handle, center+QPoint(60, 0))
        QTest.mouseRelease(handle, Qt.MouseButton.LeftButton, pos=center+QPoint(60, 0))
        self.app.processEvents()
        self.assertGreater(splitter.sizes()[0], before+20)

    def test_camera_entry_remains_opt_in_and_reports_errors_in_summary(self):
        with patch('pc.aubar_control.services.vision.recognition.Registry', return_value=SimpleNamespace(people=[])):
            self.window.nav_buttons['Cámara'].click()
        panel = self.window.vision_dialog
        self.assertIsNone(panel.monitor)
        self.window.update_summary()
        self.assertEqual(self.window.summary_labels['Cámara'].text(), 'Apagada')
        panel.capture_state = 'Error'
        self.window.update_summary()
        self.assertEqual(self.window.summary_labels['Cámara'].text(), 'Error')

    def test_mascot_roundtrip_preserves_draft_and_page(self):
        self.window.player = SimpleNamespace()
        self.window.navigate('Conversación')
        self.window.composer.setPlainText('Todavía escribiendo')
        self.window.show_mascot()
        self.assertTrue(self.window.mascot.isVisible())
        self.window.mascot.restoreRequested.emit()
        self.assertFalse(self.window.mascot.isVisible())
        self.assertIs(self.window.stack.currentWidget(), self.window.pages['Conversación'])
        self.assertEqual(self.window.composer.toPlainText(), 'Todavía escribiendo')


if __name__ == '__main__':
    unittest.main()

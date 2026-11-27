"""Desktop navigation tests without microphone, serial or network access."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
from pc.aubar_control.ui.desktop.window import AubarWindow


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


if __name__ == '__main__':
    unittest.main()

"""Qt lifecycle tests with synthetic frames; never touch a real webcam."""
import unittest
from queue import Queue
from unittest.mock import Mock, patch
from types import SimpleNamespace

from PySide6.QtWidgets import QApplication
from pc.aubar_control.ui.desktop.vision import VisionDialog


class PanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.registry = patch('pc.aubar_control.services.vision.recognition.Registry', return_value=SimpleNamespace(people=[]))
        self.registry.start()
        self.panel = VisionDialog()

    def tearDown(self):
        self.panel.shutdown(); self.panel.deleteLater()
        self.registry.stop()

    def test_panel_does_not_start_capture_and_empty_registry_cannot_arm(self):
        self.assertIsNone(self.panel.monitor)
        self.assertFalse(self.panel.armed.isEnabled())
        monitor = Mock(running=True, events=Queue(), frames=Queue())
        monitor.events.put(('ready',0))
        self.panel.monitor = monitor
        self.panel.poll()
        self.assertFalse(self.panel.armed.isEnabled())

    def test_sustained_alert_reaches_ui_only_while_armed(self):
        monitor = Mock(running=True, events=Queue(), frames=Queue())
        self.panel.monitor = monitor
        monitor.events.put(('ready',1)); self.panel.poll()
        self.panel.armed.setChecked(True)
        callback = Mock(); self.panel.alertRaised.connect(callback)
        with patch.object(QApplication,'beep') as beep:
            monitor.events.put(('alert','Aviso de prueba')); self.panel.poll()
            callback.assert_called_once_with('Aviso de prueba'); beep.assert_called_once()
            self.panel.armed.setChecked(False)
            monitor.events.put(('alert','Evento anterior')); self.panel.poll()
            self.assertEqual(callback.call_count,1)

    def test_close_requests_stop_without_starting_another_owner(self):
        monitor = Mock(running=True, events=Queue(), frames=Queue())
        self.panel.monitor = monitor
        self.panel.show(); self.panel.close()
        monitor.stop.assert_called_once()
        self.assertIs(self.panel.monitor, monitor)
        self.assertFalse(self.panel.isVisible())


if __name__ == '__main__': unittest.main()

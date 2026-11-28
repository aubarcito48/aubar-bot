"""Qt lifecycle tests with synthetic frames; never touch a real webcam."""
import unittest
from concurrent.futures import Future
from queue import Queue
from unittest.mock import Mock, patch
from types import SimpleNamespace

from PySide6.QtWidgets import QApplication, QFileDialog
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

    def test_camera_error_state_remains_visible_after_worker_releases(self):
        monitor = Mock(running=True, events=Queue(), frames=Queue())
        self.panel.monitor = monitor
        monitor.events.put(('ready', 0))
        self.panel.poll()
        self.assertEqual(self.panel.capture_state, 'Activa')
        monitor.events.put(('error', 'No se pudo abrir la cámara'))
        monitor.running = False
        self.panel.poll()
        self.assertEqual(self.panel.capture_state, 'Error')
        self.assertIsNone(self.panel.monitor)

    def test_registration_fields_stay_usable_during_capture(self):
        monitor = Mock(running=True, events=Queue(), frames=Queue())
        self.panel.monitor = monitor
        self.panel.update_controls()
        self.assertTrue(self.panel.name.isEnabled())
        self.assertTrue(self.panel.add_button.isEnabled())
        self.assertTrue(self.panel.remove_button.isEnabled())
        self.assertFalse(self.panel.camera_index.isEnabled())
        self.assertFalse(self.panel.start_button.isEnabled())

    def test_esp32_selector_prefers_usb_device_and_emits_connection_request(self):
        ports = [('COM1','Serial COM1',False),('COM3','ESP32 COM3',True)]
        self.panel.set_device_state(False, None, ports)
        self.assertEqual(self.panel.device_port.currentData(), 'COM3')
        callback = Mock(); self.panel.deviceConnectRequested.connect(callback)
        self.panel.device_connect.click()
        callback.assert_called_once_with('COM3')
        self.panel.set_device_state(True, 'COM3', ports, supported=True)
        self.assertIn('conectado en COM3', self.panel.device_status.text())
        self.assertFalse(self.panel.device_connect.isEnabled())
        self.panel.set_device_state(True, 'COM3', ports, supported=False)
        self.assertIn('actualizarse', self.panel.device_status.text())

    def test_recognized_signal_is_opt_in_and_does_not_sound_alarm(self):
        monitor = Mock(running=True, events=Queue(), frames=Queue())
        self.panel.monitor = monitor
        monitor.events.put(('ready',1)); self.panel.poll()
        self.panel.armed.setChecked(True)
        callback = Mock(); self.panel.recognizedRaised.connect(callback)
        with patch.object(QApplication,'beep') as beep:
            monitor.events.put(('recognized','Coincidencia registrada')); self.panel.poll()
            callback.assert_called_once_with('Coincidencia registrada')
            beep.assert_not_called()
            self.panel.armed.setChecked(False)
            monitor.events.put(('recognized','Evento viejo')); self.panel.poll()
            self.assertEqual(callback.call_count,1)

    def test_enrollment_waits_for_camera_release_before_writing_registry(self):
        monitor = Mock(running=True, events=Queue(), frames=Queue())
        self.panel.monitor = monitor
        self.panel.name.setText('Prueba')
        pending = Future()
        with patch.object(QFileDialog, 'getOpenFileNames', return_value=(['test.png'], '')), \
             patch.object(self.panel.pool, 'submit', return_value=pending) as submit:
            self.panel.enroll()
            monitor.stop.assert_called_once()
            submit.assert_not_called()
            self.panel.poll()
            submit.assert_not_called()
            monitor.running = False
            self.panel.poll()  # Observe that capture has actually released.
            self.panel.poll()  # Start enrollment only after release.
            submit.assert_called_once_with(self.panel._enroll, 'Prueba', ['test.png'])
            self.assertFalse(self.panel.name.isEnabled())
            pending.set_result('Registro actualizado.')
            self.panel.poll()
            self.assertTrue(self.panel.name.isEnabled())
            self.assertTrue(self.panel.start_button.isEnabled())


if __name__ == '__main__': unittest.main()

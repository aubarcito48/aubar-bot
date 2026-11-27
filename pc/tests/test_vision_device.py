import unittest
from unittest.mock import Mock
from pc.aubar_control.device.session import DeviceSession
from pc.aubar_control.device.protocol import DeviceError
from pc.aubar_control.services.desktop.runtime import DesktopRuntime


class AlertDeviceTests(unittest.TestCase):
    def session(self, replies):
        session = DeviceSession()
        session._serial = Mock(is_open=True)
        session._readline = Mock(side_effect=replies)
        return session

    def test_acknowledgement_and_old_firmware(self):
        session = self.session(['OK APPLIED ALERT red', 'OK APPLIED ALERT off'])
        self.assertTrue(session.set_alert()); self.assertTrue(session.set_alert(False))
        self.assertEqual([c.args[0] for c in session._serial.write.call_args_list], [b'ALERT red\n', b'ALERT off\n'])
        session = self.session(['ERR UNKNOWN_COMMAND'])
        self.assertFalse(session.set_alert()); self.assertFalse(session.set_alert())
        session._serial.write.assert_called_once()
        self.assertTrue(session.connected)

    def test_wrong_acknowledgement_disconnects_without_retry(self):
        session = self.session(['OK APPLIED SPEECH on'])
        connection = session._serial
        with self.assertRaises(DeviceError): session.set_alert()
        self.assertFalse(session.connected)
        connection.write.assert_called_once()

    def test_green_compatibility_and_red_priority_are_not_serial_failures(self):
        session = self.session(['OK APPLIED ALERT green','OK ALERT HELD red'])
        self.assertEqual(session.set_indicator('green'), 'applied')
        self.assertEqual(session.set_indicator('green'), 'held')
        self.assertTrue(session.connected)
        session = self.session(['ERR INVALID_ARGUMENT','OK APPLIED ALERT red'])
        self.assertEqual(session.set_indicator('green'), 'unsupported')
        self.assertEqual(session.set_indicator('green'), 'unsupported')
        self.assertTrue(session.set_alert())
        self.assertTrue(session.connected)
        with self.assertRaises(DeviceError): session.set_indicator('blue')

    def test_disconnected_device_does_not_block_pc_alert(self):
        runtime = DesktopRuntime.__new__(DesktopRuntime)
        runtime.session = Mock(connected=False)
        runtime.closed = False; runtime.events = []
        runtime.camera_alert()
        self.assertEqual(runtime.events[0][0], 'camera_led')
        runtime.session.set_alert.assert_not_called()

    def test_led_uses_existing_serial_worker_and_does_not_change_avatar(self):
        runtime = DesktopRuntime.__new__(DesktopRuntime)
        runtime.session = Mock(connected=True)
        runtime.serial = Mock(); runtime.closed = False; runtime.events = []
        runtime.jobs = {}; runtime.revision = 0
        runtime.select = Mock()
        runtime.camera_alert()
        runtime.serial.submit.assert_called_once_with(runtime.session.set_alert)
        runtime.select.assert_not_called()
        runtime._complete('camera_alert', False, None)
        self.assertIn('firmware', runtime.events[-1][1])


if __name__ == '__main__': unittest.main()

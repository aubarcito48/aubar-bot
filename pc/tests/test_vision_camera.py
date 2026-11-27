import tempfile
import importlib.util
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import numpy as np

from pc.aubar_control.services.vision.camera import CameraMonitor


class CameraTests(unittest.TestCase):
    def test_starts_only_on_request_and_releases_after_read_failure(self):
        cv = SimpleNamespace(CAP_PROP_FRAME_WIDTH=3, CAP_PROP_FRAME_HEIGHT=4)
        engine = SimpleNamespace(cv=cv, analyze=Mock())
        capture = Mock(); capture.isOpened.return_value = True
        capture.read.return_value = (False, None)
        factory = Mock(return_value=capture)
        monitor = CameraMonitor(engine_factory=lambda:engine,
                                registry_factory=lambda:SimpleNamespace(people=[]), capture_factory=factory)
        factory.assert_not_called()
        monitor.start(); monitor.thread.join(3)
        self.assertFalse(monitor.running)
        capture.release.assert_called_once()
        self.assertFalse(monitor.armed.is_set())
        events = list(monitor.events.queue)
        self.assertEqual([e[0] for e in events], ['ready','error','stopped'])
        engine.analyze.assert_not_called()

    @unittest.skipUnless(importlib.util.find_spec('cv2'), 'Visión opcional no instalada')
    def test_stop_releases_camera_and_preview_queue_is_bounded(self):
        import cv2
        capture = Mock(); capture.isOpened.return_value = True
        engine = SimpleNamespace(cv=cv2, analyze=lambda *args: [])
        monitor = CameraMonitor(engine_factory=lambda:engine,
                                registry_factory=lambda:SimpleNamespace(people=[]), capture_factory=lambda _:capture)
        calls = []
        def read():
            calls.append(1)
            if len(calls) == 3: monitor.stop()
            return True, np.zeros((100,100,3),dtype=np.uint8)
        capture.read.side_effect = read
        monitor.start(); monitor.thread.join(3)
        self.assertFalse(monitor.running)
        self.assertEqual(monitor.frames.qsize(), 1)
        capture.release.assert_called_once()

    def test_bad_model_or_registry_never_opens_camera(self):
        factory = Mock()
        def broken(): raise ValueError('Registro dañado')
        monitor = CameraMonitor(engine_factory=broken, capture_factory=factory)
        monitor.start(); monitor.thread.join(3)
        factory.assert_not_called()
        self.assertEqual(list(monitor.events.queue)[0], ('error','Registro dañado'))

    @unittest.skipUnless(importlib.util.find_spec('cv2') and importlib.util.find_spec('PIL'), 'Visión opcional no instalada')
    def test_real_engine_rejects_photo_without_face(self):
        from PIL import Image
        from pc.aubar_control.services.vision.recognition import FaceEngine
        from pc.aubar_control.services.vision.assets import require_models
        try: require_models()
        except ValueError: self.skipTest('Modelos opcionales no preparados')
        with tempfile.TemporaryDirectory() as directory:
            photo = Path(directory)/'empty.png'
            Image.new('RGB',(640,480),'white').save(photo)
            with self.assertRaisesRegex(ValueError, 'exactamente un rostro'):
                FaceEngine().load_photo(photo)


if __name__ == '__main__': unittest.main()

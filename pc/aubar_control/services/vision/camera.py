"""Single owner of the camera and inference; bounded preview queue."""
import os
from queue import Queue, Empty, Full
from threading import Event, Thread
import time

from .alerts import AlertPolicy


class CameraMonitor:
    def __init__(self, index=0, threshold=.45, *, engine_factory=None, registry_factory=None, capture_factory=None):
        self.index, self.threshold = index, threshold
        self.engine_factory, self.registry_factory = engine_factory, registry_factory
        self.capture_factory = capture_factory
        self.frames = Queue(maxsize=1)
        self.events = Queue(maxsize=16)
        self.stop_requested, self.armed = Event(), Event()
        self.thread = None

    @property
    def running(self):
        return self.thread is not None and self.thread.is_alive()

    def start(self):
        if self.thread is not None:
            raise ValueError('Creá una sesión nueva para volver a iniciar la cámara.')
        self.thread = Thread(target=self._run, name='aubar-camera', daemon=True)
        self.thread.start()

    def stop(self):
        self.armed.clear()
        self.stop_requested.set()

    def _event(self, kind, value):
        try: self.events.put_nowait((kind, value))
        except Full: pass  # Only sparse lifecycle/error/alert events, never video here.

    def _run(self):
        capture = None
        try:
            from .recognition import FaceEngine, Registry
            engine = (self.engine_factory or FaceEngine)()
            registry = (self.registry_factory or Registry)()
            cv = engine.cv
            if self.stop_requested.is_set(): return
            capture = (self.capture_factory(self.index) if self.capture_factory else
                       cv.VideoCapture(self.index, cv.CAP_DSHOW if os.name == 'nt' else cv.CAP_ANY))
            if not capture.isOpened():
                raise ValueError('No se pudo abrir la cámara. Revisá permisos de Windows, el índice y otras apps que la usan.')
            capture.set(cv.CAP_PROP_FRAME_WIDTH, 640)
            capture.set(cv.CAP_PROP_FRAME_HEIGHT, 480)
            self._event('ready', len(registry.people))
            policy = AlertPolicy()
            known_policy = AlertPolicy(target='known')
            while not self.stop_requested.is_set():
                started = time.monotonic()
                ok, frame = capture.read()
                if not ok or frame is None:
                    raise ValueError('Se perdió la imagen de la cámara. La vigilancia está detenida.')
                height, width = frame.shape[:2]
                if max(height, width) > 640:
                    frame = cv.resize(frame, (round(width*640/max(height,width)), round(height*640/max(height,width))))
                observations = engine.analyze(frame, registry, self.threshold)
                now = time.monotonic()
                if policy.update(observations, now, armed=self.armed.is_set(), enrolled=bool(registry.people)):
                    self._event('alert', 'Rostro sin identificar sostenido. Revisá la cámara; no confirma una intrusión.')
                if known_policy.update(observations, now, armed=self.armed.is_set(), enrolled=bool(registry.people)):
                    self._event('recognized', 'Coincidencia sostenida con una persona registrada. Señal verde solicitada; no confirma que la escena sea segura.')
                for face in observations:
                    x,y,w,h = face.box
                    color = (80,210,80) if face.status == 'known' else (30,30,230) if face.status == 'unknown' else (0,190,230)
                    cv.rectangle(frame, (x,y), (x+w,y+h), color, 2)
                rgb = cv.cvtColor(frame, cv.COLOR_BGR2RGB)
                try: self.frames.get_nowait()
                except Empty: pass
                self.frames.put_nowait((rgb, observations))
                self.stop_requested.wait(max(0, .15-(time.monotonic()-started)))
        except ImportError:
            self._event('error', 'Instalá pc/requirements-vision.txt y ejecutá tools/vision/prepare_vision.py.')
        except (ValueError, OSError) as error:
            self._event('error', str(error))
        except Exception:
            self._event('error', 'Falló el motor de visión. La cámara se detuvo; revisá los modelos y reiniciá la prueba.')
        finally:
            self.armed.clear()
            if capture is not None: capture.release()
            self._event('stopped', None)

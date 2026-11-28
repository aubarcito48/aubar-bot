"""Opt-in camera panel. No image capture or biometric enrollment on construction."""
from concurrent.futures import ThreadPoolExecutor
from queue import Empty
import time

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QApplication, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QSpinBox, QDoubleSpinBox, QCheckBox, QLineEdit, QListWidget, QFileDialog, QComboBox,
    QScrollArea, QWidget,
)


class VisionDialog(QDialog):
    alertRaised = Signal(str)
    recognizedRaised = Signal(str)
    deviceConnectRequested = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Aubar · Cámara y personas registradas')
        from .theme import STYLE, load_fonts
        load_fonts()
        self.setStyleSheet(STYLE)
        self.resize(760, 840)
        self.setMinimumSize(560, 420)
        self.monitor = None
        self.capture_state = 'Apagada'
        self.task = None
        self.pending_registration = None
        self.stopping = False
        self.device_ports = ()
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='aubar-enrollment')
        self.shutting_down = False
        outer = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        body.setObjectName('dockBody')
        layout = QVBoxLayout(body)
        scroll.setWidget(body)
        outer.addWidget(scroll)
        intro = QLabel('Comparación facial local de prueba. No confirma identidad ni peligro.\n'
                       'Sin rostro visible no puede identificar personas. No detecta incendios ni violencia.')
        intro.setWordWrap(True); layout.addWidget(intro)
        row = QHBoxLayout()
        row.addWidget(QLabel('Índice de cámara'))
        self.camera_index = QSpinBox(); self.camera_index.setRange(0,9)
        self.camera_index.setMaximumWidth(60)
        self.camera_index.setAccessibleName('Índice de cámara'); row.addWidget(self.camera_index)
        row.addWidget(QLabel('Umbral de coincidencia'))
        self.threshold = QDoubleSpinBox(); self.threshold.setRange(.35,.85); self.threshold.setSingleStep(.01); self.threshold.setValue(.45)
        self.threshold.setMaximumWidth(80)
        self.threshold.setAccessibleName('Umbral de coincidencia facial')
        self.threshold.setToolTip('Similitud coseno, no porcentaje de confianza. Más alto exige mayor similitud.')
        row.addWidget(self.threshold)
        self.start_button = QPushButton('Iniciar cámara'); self.start_button.clicked.connect(self.start_camera); row.addWidget(self.start_button)
        self.stop_button = QPushButton('Detener cámara'); self.stop_button.clicked.connect(self.stop_camera); self.stop_button.setEnabled(False); row.addWidget(self.stop_button)
        layout.addLayout(row)
        self.armed = QCheckBox('Activar señales: rojo sin identificar · verde para coincidencias registradas')
        self.armed.setEnabled(False); self.armed.toggled.connect(self.set_armed); layout.addWidget(self.armed)
        self.preview = QLabel('Cámara apagada'); self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumSize(320,240); self.preview.setMaximumHeight(300)
        self.preview.setStyleSheet('background:#292c2d; color:#f6f3ed; border:1px solid #c9c1b5; border-radius:8px;')
        layout.addWidget(self.preview, 1)
        self.status = QLabel('La cámara se enciende sólo al pulsar Iniciar.'); self.status.setWordWrap(True); layout.addWidget(self.status)
        layout.addWidget(QLabel('Personas registradas · fotos autorizadas, con un solo rostro por imagen'))
        enrollment_hint = QLabel('Podés agregar fotos mientras ves la cámara: se detendrá automáticamente antes de guardar el registro.')
        enrollment_hint.setWordWrap(True); layout.addWidget(enrollment_hint)
        self.people = QListWidget(); self.people.setMaximumHeight(100); self.people.setAccessibleName('Personas registradas'); layout.addWidget(self.people)
        row = QHBoxLayout()
        self.name = QLineEdit(); self.name.setPlaceholderText('Nombre de la persona'); self.name.setAccessibleName('Nombre para registrar'); row.addWidget(self.name)
        self.add_button = QPushButton('Agregar fotos'); self.add_button.clicked.connect(self.enroll); row.addWidget(self.add_button)
        self.remove_button = QPushButton('Eliminar registro'); self.remove_button.clicked.connect(self.remove); row.addWidget(self.remove_button)
        layout.addLayout(row)
        privacy = QLabel('Los nombres y descriptores se guardan en data/vision/people.json, sin cifrado. '
                         'Las fotos originales no se copian. No se graba video ni se envían imágenes a internet.')
        privacy.setWordWrap(True); layout.addWidget(privacy)
        row = QHBoxLayout()
        self.device_port = QComboBox(); self.device_port.setAccessibleName('Puerto del ESP32 para la señal roja')
        row.addWidget(self.device_port, 1)
        self.device_connect = QPushButton('Conectar ESP32')
        self.device_connect.clicked.connect(self.connect_device); row.addWidget(self.device_connect)
        layout.addLayout(row)
        self.device_status = QLabel('ESP32 desconectado: el aviso de PC funciona, pero el LED necesita conexión.')
        self.device_status.setWordWrap(True); layout.addWidget(self.device_status)
        self.history = QListWidget(); self.history.setMaximumHeight(110); self.history.setAccessibleName('Avisos de cámara'); layout.addWidget(self.history)
        row = QHBoxLayout()
        test_button = QPushButton('Probar aviso y LED rojo')
        test_button.clicked.connect(self.test_alert); row.addWidget(test_button)
        green_button = QPushButton('Probar LED verde')
        green_button.clicked.connect(self.test_positive); row.addWidget(green_button)
        layout.addLayout(row)
        self.timer = QTimer(self); self.timer.setInterval(100); self.timer.timeout.connect(self.poll); self.timer.start()
        self.refresh_people()
        self.update_controls()

    def set_device_state(self, connected, port, ports=(), *, busy=False, supported=None):
        ports = tuple(ports)
        if ports != self.device_ports:
            selected = self.device_port.currentData()
            self.device_ports = ports
            self.device_port.clear()
            for device, label, preferred in ports:
                self.device_port.addItem(label, device)
            index = self.device_port.findData(selected)
            if index < 0:
                index = next((i for i, item in enumerate(ports) if item[2]), 0)
            self.device_port.setCurrentIndex(index)
        if connected and port:
            index = self.device_port.findData(port)
            if index >= 0: self.device_port.setCurrentIndex(index)
        self.device_port.setEnabled(not connected and not busy)
        self.device_connect.setEnabled(not connected and not busy and self.device_port.count() > 0)
        text = ('ESP32 conectado en ' + str(port) + '. ' +
                ('Este firmware no admite la señal roja; necesita actualizarse.' if supported is False else
                 'Podés probar las señales roja y verde.')) if connected else (
                 'Conectando ESP32…' if busy else
                 'ESP32 desconectado: el aviso de PC funciona, pero el LED necesita conexión.')
        self.device_status.setText(text)

    def connect_device(self):
        port = self.device_port.currentData()
        if port:
            self.device_connect.setEnabled(False)
            self.device_status.setText('Conectando ESP32…')
            self.deviceConnectRequested.emit(port)

    def refresh_people(self):
        self.people.clear()
        try:
            from ...services.vision.recognition import Registry
            for person in Registry().people:
                self.people.addItem(person['name'] + f" · {len(person['samples'])} foto(s)")
                self.people.item(self.people.count()-1).setData(Qt.ItemDataRole.UserRole, person['id'])
        except (ImportError, ValueError, OSError):
            self.status.setText('No se pudo leer el registro. Revisá la instalación y data/vision/people.json antes de iniciar.')

    def update_controls(self):
        busy = self.task is not None or self.pending_registration is not None
        for widget in (self.name, self.add_button, self.remove_button):
            widget.setEnabled(not busy)
        for widget in (self.camera_index, self.threshold, self.start_button):
            widget.setEnabled(self.monitor is None and not busy)
        self.stop_button.setEnabled(self.monitor is not None and not self.stopping)

    def start_camera(self):
        from ...services.vision.camera import CameraMonitor
        self.monitor = CameraMonitor(self.camera_index.value(), self.threshold.value())
        self.stopping = False
        self.capture_state = 'Iniciando'
        self.update_controls()
        self.status.setText('Iniciando cámara y modelos…')
        self.monitor.start()

    def set_armed(self, enabled):
        if self.monitor:
            if enabled: self.monitor.armed.set()
            else: self.monitor.armed.clear()

    def stop_camera(self):
        self.armed.setChecked(False); self.armed.setEnabled(False)
        if self.monitor: self.monitor.stop()
        self.stopping = self.monitor is not None
        self.capture_state = 'Deteniendo' if self.monitor else 'Apagada'
        self.stop_button.setEnabled(False)
        self.status.setText('Deteniendo cámara…' if self.monitor else 'Cámara apagada.')

    def enroll(self):
        name = self.name.text().strip()
        if not name:
            self.status.setText('Escribí el nombre antes de elegir las fotos.'); return
        files, _ = QFileDialog.getOpenFileNames(self, 'Fotos de una misma persona', '', 'Fotos (*.png *.jpg *.jpeg *.webp)')
        if not files: return
        if len(files) > 10:
            self.status.setText('Elegí como máximo 10 fotos de la misma persona.'); return
        self.queue_registration(self._enroll, name, files)

    def queue_registration(self, function, *args):
        # Keep forms usable during preview; stop the sole camera owner before
        # changing the registry snapshot used for recognition.
        self.pending_registration = (function, args)
        self.stop_camera()
        self.update_controls()
        self.status.setText('Deteniendo cámara para actualizar el registro…' if self.monitor else
                            'Preparando la actualización del registro…')

    @staticmethod
    def _enroll(name, files):
        from ...services.vision.recognition import Registry, FaceEngine
        registry, engine = Registry(), FaceEngine()
        vectors = []
        for index, path in enumerate(files, 1):
            try: vectors.append(engine.load_photo(path))
            except Exception as error:
                reason = str(error) if isinstance(error, ValueError) else 'No se pudo leer la imagen.'
                raise ValueError(f'Foto {index}: {reason} No se guardó este lote.') from error
        registry.add(name, vectors)
        return 'Registro actualizado. Podés iniciar la cámara y comprobar la coincidencia.'

    def remove(self):
        selected = self.people.currentItem()
        if not selected: return
        self.queue_registration(self._remove, selected.data(Qt.ItemDataRole.UserRole))

    @staticmethod
    def _remove(identifier):
        from ...services.vision.recognition import Registry
        registry = Registry(); registry.remove(identifier)
        return 'Registro eliminado. Podés volver a iniciar la cámara.'

    def poll(self):
        if self.task and self.task.done():
            try: self.status.setText(self.task.result())
            except ImportError: self.status.setText('Instalá pc/requirements-vision.txt y prepará los modelos de visión.')
            except (ValueError, OSError) as error: self.status.setText(str(error))
            except Exception: self.status.setText('No se pudo completar el registro. Revisá las fotos y los modelos.')
            self.task = None; self.update_controls(); self.refresh_people()
        if not self.monitor:
            if self.pending_registration and not self.shutting_down:
                function, args = self.pending_registration
                self.pending_registration = None
                self.task = self.pool.submit(function, *args)
                self.update_controls()
                self.status.setText('Actualizando registro…')
            return
        while True:
            try: kind, value = self.monitor.events.get_nowait()
            except Empty: break
            if kind == 'ready':
                self.capture_state = 'Deteniendo' if self.stopping else 'Activa'
                self.armed.setEnabled(value > 0 and not self.stopping)
                self.status.setText('Cámara activa. Activá los avisos si querés vigilar.' if value else 'Registro vacío: escribí un nombre y agregá fotos. La cámara se detendrá para registrarlas.')
            elif kind == 'error':
                self.capture_state = 'Error'
                self.status.setText(value)
                self.add_notice('Error: ' + value)
            elif kind == 'alert' and self.armed.isChecked():
                self.add_notice(value); QApplication.beep(); self.alertRaised.emit(value)
            elif kind == 'recognized' and self.armed.isChecked():
                self.add_notice(value); self.recognizedRaised.emit(value)
            elif kind == 'stopped':
                self.armed.setChecked(False); self.armed.setEnabled(False)
                self.stop_button.setEnabled(False)
        try:
            rgb, faces = self.monitor.frames.get_nowait()
            height,width,_ = rgb.shape
            image = QImage(rgb.data, width, height, rgb.strides[0], QImage.Format.Format_RGB888).copy()
            self.preview.setPixmap(QPixmap.fromImage(image).scaled(self.preview.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            if self.monitor.running and not self.stopping:
                self.status.setText(' · '.join(face.label for face in faces) if faces else 'No se detectan rostros visibles; esto no descarta presencia de personas.')
        except Empty: pass
        if not self.monitor.running:
            if self.capture_state != 'Error':
                self.capture_state = 'Apagada'
            self.monitor = None; self.preview.clear(); self.preview.setText('Cámara apagada')
            self.stopping = False
            self.update_controls()

    def add_notice(self, text):
        self.history.insertItem(0, time.strftime('%H:%M:%S') + ' · ' + text)
        while self.history.count() > 20: self.history.takeItem(20)

    def test_alert(self):
        text = 'Prueba manual de aviso. No corresponde a una detección de cámara.'
        self.add_notice(text); QApplication.beep(); self.alertRaised.emit(text)

    def test_positive(self):
        text = 'Prueba manual del LED verde. No confirma una identidad ni seguridad.'
        self.add_notice(text); self.recognizedRaised.emit(text)

    def shutdown(self):
        if self.shutting_down: return
        self.shutting_down = True
        self.pending_registration = None
        self.stop_camera(); self.timer.stop()
        self.pool.shutdown(wait=False, cancel_futures=True)

    def closeEvent(self, event):
        self.stop_camera()
        # Keep polling a stopping worker; don't permit a second camera owner.
        self.hide(); event.ignore()

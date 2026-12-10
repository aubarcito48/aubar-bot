"""Aubar desktop: warm identity, persistent conversation and sidebar navigation."""
import html
import time

from PySide6.QtCore import Qt, QTimer, QSettings, Signal, QSize, QRectF
from PySide6.QtGui import QFont, QImage, QPainter, QPixmap, QTextCursor, QIcon, QBrush, QTransform
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QToolButton, QComboBox, QCheckBox, QSlider, QTextBrowser,
    QPlainTextEdit, QMenu, QGraphicsView, QGraphicsScene, QGraphicsPixmapItem,
    QFrame, QScrollArea, QStackedWidget, QButtonGroup,
)

from ...models.avatar.catalog import EXPRESSIONS, ANIMATIONS
from ...models.avatar.portrait import PortraitPlayer
from ...services.recognition.voice_commands import VoiceAction
from ...services.desktop.runtime import DesktopRuntime


from .theme import STYLE, ASSETS, CARD_RADIUS, load_fonts, navigation_icon
from .splitters import AdjustableSplitter
from .projection import ProjectionWindow



class Composer(QPlainTextEdit):
    sendRequested = Signal()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and not event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            if not event.isAutoRepeat():
                self.sendRequested.emit()
            return
        super().keyPressEvent(event)


class AvatarView(QGraphicsView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('avatarView')
        scene = QGraphicsScene(self)
        self.setScene(scene)
        self.item = QGraphicsPixmapItem()
        self.item.setTransformationMode(Qt.TransformationMode.SmoothTransformation)
        scene.addItem(self.item)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.setStyleSheet('background: transparent; border: none;')
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._centered = False
        self.zoom = 1.0
        self.setMinimumSize(80, 200)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.setSceneRect(0, 0, max(1, self.viewport().width()), max(1, self.viewport().height()))
        self.center_avatar()

    def center_avatar(self):
        bounds = self.item.boundingRect()
        if bounds.width() and bounds.height():
            # Keep the complete original scene visible in either panel shape.
            scale = min(max(1, self.viewport().width()-16)/bounds.width(),
                        max(1, self.viewport().height()-16)/bounds.height())
            self.item.setScale(scale * self.zoom)
        self.item.setPos((self.viewport().width()-bounds.width()*self.item.scale())/2,
                         max(0, (self.viewport().height()-bounds.height()*self.item.scale())/2))
        self.viewport().update()

    def set_image(self, image):
        self.item.setPixmap(QPixmap.fromImage(image))
        if not self._centered:
            self.center_avatar()
            self._centered = True
        # paintEvent draws directly on the viewport, bypassing QGraphicsView's
        # item painting/dirty-region bookkeeping. Invalidate it for every frame.
        self.viewport().update()

    def set_zoom(self, value):
        self.zoom = max(60, min(100, value)) / 100
        self.center_avatar()

    def paintEvent(self, event):
        pixmap = self.item.pixmap()
        if pixmap.isNull():
            return
        target = self.item.sceneBoundingRect()
        visible = target.intersected(QRectF(self.viewport().rect()))
        painter = QPainter(self.viewport())
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        brush = QBrush(pixmap)
        brush.setTransform(QTransform().translate(target.x(), target.y()).scale(
            target.width()/pixmap.width(), target.height()/pixmap.height()))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(brush)
        painter.drawRoundedRect(visible, CARD_RADIUS, CARD_RADIUS)


class MascotWindow(QWidget):
    restoreRequested = Signal()
    listeningRequested = Signal(bool)
    stopVoiceRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle('Aubar · Mascota')
        self.setToolTip('Arrastrá para mover · clic derecho para volver al panel')
        self.resize(258, 480)
        self.image = QImage()
        self.drag_offset = None
        self.listening_enabled = False
        self.status_until = 0.0
        self.status_label = QLabel(self)
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setWordWrap(True)
        self.status_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.status_label.setStyleSheet('background: #f6f3ed; color: #365f80; border: 1px solid #c9c1b5; border-radius: 7px; padding: 5px; font-family: Geist; font-size: 12px;')
        self.set_status('Micrófono desactivado')

    def set_status(self, text, *, hold=0):
        if hold:
            self.status_until = time.monotonic()+hold
        self.status_label.setText(text)
        self.setToolTip(text+'\nArrastrá para mover · clic derecho para ver opciones')
        self.status_label.setGeometry(6, 6, max(1, self.width()-12), 58)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.status_label.setGeometry(6, 6, max(1, self.width()-12), 58)

    def paintEvent(self, event):
        if not self.image.isNull():
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.drawImage(self.rect(), self.image)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_offset = event.globalPosition().toPoint()-self.pos()

    def mouseMoveEvent(self, event):
        if self.drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint()-self.drag_offset)

    def mouseReleaseEvent(self, event):
        self.drag_offset = None

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.addAction('Volver al espacio de trabajo', self.restoreRequested.emit)
        listening = menu.addAction('Escucha automática')
        listening.setCheckable(True)
        listening.setChecked(self.listening_enabled)
        listening.triggered.connect(self.listeningRequested.emit)
        menu.addAction('Detener voz', self.stopVoiceRequested.emit)
        menu.addSeparator()
        menu.addAction('Más pequeño', lambda: self.resize(172, 320))
        menu.addAction('Más grande', lambda: self.resize(344, 640))
        menu.exec(event.globalPos())

    def closeEvent(self, event):
        self.restoreRequested.emit()
        event.accept()


class AubarWindow(QMainWindow):
    def __init__(self, runtime=None, *, scan=True, settings=None):
        super().__init__()
        self.runtime = runtime or DesktopRuntime()
        self.settings = settings or QSettings('Aubar', 'Desktop')
        self.player = None
        self.current_image = QImage()
        self.last_error = ''
        self.closed = False
        self.vision_dialog = None
        self.projection = ProjectionWindow(self)
        self.setObjectName('aubarDesktop')
        self.setWindowTitle('Aubar · Tu asistente personal')
        self.resize(1280, 860)
        self.setMinimumSize(820, 650)
        load_fonts()
        self.setStyleSheet(STYLE)
        self._build_workspace()
        self._build_connections()
        self._build_devices()
        self._build_chat()
        self._build_projection()
        self._build_navigation()
        self.mascot = MascotWindow()
        self.mascot.restoreRequested.connect(self.restore_workspace)
        self.mascot.listeningRequested.connect(self.auto.setChecked)
        self.mascot.stopVoiceRequested.connect(self.runtime.stop_voice)
        self.statusBar().showMessage('Tus mensajes se conservan solo durante esta sesión.')
        self._restore_layout()
        try:
            self.player = PortraitPlayer(animated_wait=True)
            self.runtime.speech_visual_available = lambda emotion: (
                self.player is not None and self.player.can_speak_emotion(emotion))
        except (OSError, ValueError, KeyError, IndexError) as error:
            self.avatar_hint.setText('No se pudo cargar el retrato. Revisá el banco de imágenes del firmware.')
            self.last_error = str(error)
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.setInterval(42)
        self.timer.timeout.connect(self.tick)
        self.timer.start()
        if scan:
            self.runtime.scan()

    def label(self, text, section=False):
        label = QLabel(text)
        label.setObjectName('section' if section else 'muted')
        label.setWordWrap(True)
        return label

    def button(self, text, callback, primary=False):
        button = QPushButton(text)
        if primary:
            button.setObjectName('primary')
        button.clicked.connect(callback)
        return button

    def page(self, key, title):
        body = QWidget()
        body.setObjectName('dockBody')
        layout = QVBoxLayout(body)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)
        heading = QLabel(title)
        heading.setObjectName('pageHeading')
        layout.addWidget(heading)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(body)
        self.pages[key] = scroll
        self.stack.addWidget(scroll)
        return body, layout

    def _build_workspace(self):
        workspace = QWidget()
        workspace.setObjectName('workspace')
        shell = QHBoxLayout(workspace)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)
        self.sidebar = QWidget()
        self.sidebar.setObjectName('sidebar')
        self.sidebar.setMinimumWidth(80)
        self.sidebar.setMaximumWidth(320)
        self.sidebar_layout = QVBoxLayout(self.sidebar)
        self.sidebar_layout.setContentsMargins(16, 20, 16, 16)
        self.sidebar_layout.setSpacing(8)
        self.shell_splitter = AdjustableSplitter('Ajustar ancho del menú lateral')
        self.shell_splitter.addWidget(self.sidebar)
        shell.addWidget(self.shell_splitter)
        self.stack = QStackedWidget()
        self.shell_splitter.addWidget(self.stack)
        self.shell_splitter.setStretchFactor(1, 1)
        self.pages = {}
        self.home = QWidget()
        self.home_layout = QVBoxLayout(self.home)
        self.home_layout.setContentsMargins(28, 22, 28, 22)
        self.home_layout.setSpacing(14)
        heading = QLabel('Hola, Nahuel')
        heading.setObjectName('heading')
        self.home_layout.addWidget(heading)
        self.home_layout.addWidget(self.label('¿Qué hacemos hoy?'))
        self.state = QLabel('Listo para conversar')
        self.state.setObjectName('state')
        self.home_layout.addWidget(self.state)
        self.avatar = AvatarView()
        self.home_content = AdjustableSplitter('Ajustar espacio entre Aubar y la conversación')
        self.home_content.setStretchFactor(1, 1)
        self.home_sizes = [280, 700]
        self.assistant_panel = QFrame()
        self.assistant_panel.setObjectName('assistantPanel')
        self.assistant_panel.setStyleSheet('QFrame#assistantPanel { background: transparent; border: 0; }')
        self.assistant_panel.setMinimumWidth(180)
        self.assistant_layout = QVBoxLayout(self.assistant_panel)
        self.assistant_layout.setContentsMargins(0, 0, 0, 0)
        self.assistant_layout.setSpacing(10)
        self.assistant_layout.addWidget(self.avatar, 1)
        self.avatar_hint = self.label('Aubar · Tu asistente personal')
        self.avatar_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.assistant_layout.addWidget(self.avatar_hint)
        self.home_record = self.button('Hablar con Aubar', self.toggle_record, True)
        self.home_record.setEnabled(False)
        self.assistant_layout.addWidget(self.home_record)
        self.projection_button = self.button('Proyectar Aubar', self.show_projection)
        self.assistant_layout.addWidget(self.projection_button)
        self.home_mic = self.label('Micrófono desactivado')
        self.home_mic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.assistant_layout.addWidget(self.home_mic)
        self.home_content.addWidget(self.assistant_panel)
        self.home_layout.addWidget(self.home_content, 1)
        status_row = QHBoxLayout()
        status_row.setSpacing(12)
        self.summary_labels = {}
        for title, detail in (('ESP32', 'Desconectado'), ('Micrófono', 'Sin seleccionar'), ('Cámara', 'Apagada')):
            card = QFrame()
            card.setObjectName('card')
            box = QVBoxLayout(card)
            box.setContentsMargins(14, 10, 14, 10)
            name = QLabel(title)
            name.setStyleSheet('font-weight: 600;')
            box.addWidget(name)
            detail_label = self.label(detail)
            if title == 'ESP32':
                detail_label.setObjectName('technical')
            box.addWidget(detail_label)
            self.summary_labels[title] = detail_label
            status_row.addWidget(card, 1)
        self.home_layout.addLayout(status_row)
        footer = QHBoxLayout()
        footer.addWidget(self.button('Abrir cámara', self.open_vision))
        footer.addWidget(self.label('La cámara se activa solo cuando vos lo indicás.'), 1)
        self.home_layout.addLayout(footer)
        self.pages['Inicio'] = self.home
        self.stack.addWidget(self.home)
        self.chat_page, self.chat_page_layout = self.page('Conversación', 'Conversación')
        self.setCentralWidget(workspace)

    def _build_connections(self):
        body, layout = self.page('Conexiones', 'Conexiones')
        layout.addWidget(self.label('Conversación e información', True))
        self.config_label = self.label('Leyendo configuración local…')
        layout.addWidget(self.config_label)
        layout.addWidget(self.button('Recargar configuración', self.reload))
        layout.addWidget(self.label('Portfolio', True))
        layout.addWidget(self.label('Consultá los proyectos y la experiencia publicados.'))
        layout.addWidget(self.button('Consultar portfolio', lambda: self.prompt('¿Qué proyectos tiene Nahuel en su portfolio?')))
        layout.addWidget(self.label('WhatsApp', True))
        self.whatsapp_state = self.label('Control local sin configurar')
        layout.addWidget(self.whatsapp_state)
        self.inbox = QTextBrowser()
        self.inbox.setObjectName('whatsappInbox')
        self.inbox.setMaximumHeight(130)
        self.inbox.setPlaceholderText('Los mensajes nuevos de contactos autorizados aparecerán acá.')
        self.inbox.setOpenExternalLinks(False)
        layout.addWidget(self.inbox)
        layout.addWidget(self.button('Consultar mensajes', lambda: self.prompt('¿Qué mensajes recientes tengo en WhatsApp?')))
        self.read_notices = QCheckBox('Leer notificaciones en voz alta')
        layout.addWidget(self.read_notices)
        layout.addWidget(self.label('YouTube', True))
        layout.addWidget(self.button('Buscar un video', lambda: self.prompt('Buscá en YouTube ')))
        layout.addStretch()
        layout.addWidget(self.button('Cámara y personas registradas', self.open_vision))
        layout.addWidget(self.label('Próximamente: correo.'))

    def _build_devices(self):
        body, layout = self.page('Dispositivos', 'Dispositivos')
        layout.addWidget(self.label('ESP32 · opcional', True))
        self.ports = QComboBox()
        self.ports.setAccessibleName('Puerto del ESP32')
        layout.addWidget(self.ports)
        row = QHBoxLayout()
        self.connect_button = self.button('Conectar', self.connect_device)
        self.disconnect_button = self.button('Desconectar', self.runtime.disconnect)
        row.addWidget(self.connect_button)
        row.addWidget(self.disconnect_button)
        layout.addLayout(row)
        self.device_state = self.label('Usando el avatar de la PC')
        layout.addWidget(self.device_state)
        layout.addWidget(self.label('Micrófono', True))
        self.inputs = QComboBox()
        self.inputs.setAccessibleName('Micrófono de entrada')
        layout.addWidget(self.inputs)
        self.auto = QCheckBox('Escucha automática')
        self.auto.toggled.connect(self.toggle_auto)
        layout.addWidget(self.auto)
        self.record = self.button('Hablar', self.toggle_record)
        layout.addWidget(self.record)
        self.mic_level = self.label('Micrófono desactivado')
        layout.addWidget(self.mic_level)
        layout.addWidget(self.button('Buscar dispositivos', self.runtime.scan))
        layout.addStretch()
        body, layout = self.page('Ajustes', 'Ajustes')
        layout.addWidget(self.label('Voz · Kokoro / Onyx', True))
        self.voice = QCheckBox('Escuchar las respuestas')
        self.voice.setChecked(True)
        self.voice.toggled.connect(self.set_voice)
        layout.addWidget(self.voice)
        self.volume = QSlider(Qt.Orientation.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setValue(80)
        self.volume.setAccessibleName('Volumen de Aubar')
        self.volume.valueChanged.connect(lambda value: setattr(self.runtime, 'volume', value))
        layout.addWidget(self.volume)
        layout.addWidget(self.label('Salida: dispositivo de audio predeterminado de Windows.'))
        layout.addWidget(self.button('Detener voz', self.runtime.stop_voice))
        layout.addWidget(self.label('Actuación', True))
        self.expressions = QComboBox()
        self.expressions.setAccessibleName('Expresión o animación de Aubar')
        for kind, catalog in (('EXPRESSION', EXPRESSIONS), ('ANIMATION', ANIMATIONS)):
            for identifier, label in catalog.items():
                self.expressions.addItem(('Cara · ' if kind == 'EXPRESSION' else 'Gesto · ')+label, (kind, identifier, label))
        layout.addWidget(self.expressions)
        layout.addWidget(self.button('Mostrar gesto', self.select_expression))
        self.zoom = QSlider(Qt.Orientation.Horizontal)
        self.zoom.setRange(60, 100)
        self.zoom.setValue(100)
        self.zoom.setAccessibleName('Tamaño del avatar')
        self.zoom.valueChanged.connect(self.avatar.set_zoom)
        layout.addWidget(self.label('Tamaño del retrato · 60–100 % del espacio disponible'))
        layout.addWidget(self.zoom)
        layout.addStretch()
        layout.addWidget(self.button('Centrar avatar', self.reset_layout))
        layout.addWidget(self.button('Modo mascota', self.show_mascot))

    def _build_projection(self):
        _, layout = self.page('Proyección', 'Proyección / Holograma')
        layout.addWidget(self.label('Aubar sobre negro puro. Los controles quedan en la PC. Esc cierra la proyección.'))
        layout.addWidget(self.label('Pantalla de salida', True))
        self.projection_screens = QComboBox()
        self.projection_screens.setAccessibleName('Pantalla de proyección')
        self.projection_screens.currentIndexChanged.connect(self.save_projection_screen)
        layout.addWidget(self.projection_screens)
        layout.addWidget(self.button('Actualizar pantallas', self.refresh_projection_screens))
        self.projection_sliders = {}
        for key, title, low, high, default in (
            ('scale', 'Tamaño', 20, 100, 100),
            ('x', 'Posición horizontal', -100, 100, 0),
            ('y', 'Posición vertical', -100, 100, 0),
        ):
            value_label = self.label('')
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(low, high)
            slider.setAccessibleName(title+' de proyección')
            try:
                value = int(self.settings.value('projection/'+key, default))
            except (TypeError, ValueError):
                value = default
            slider.setValue(max(low, min(high, value)))
            slider.valueChanged.connect(lambda value, label=value_label, name=title: label.setText(f'{name} · {value} %'))
            value_label.setText(f'{title} · {slider.value()} %')
            layout.addWidget(value_label)
            layout.addWidget(slider)
            self.projection_sliders[key] = slider
        self.projection_mirror = QCheckBox('Espejo horizontal para reflejo')
        self.projection_mirror.setChecked(str(self.settings.value('projection/mirror', 'false')).lower() == 'true')
        layout.addWidget(self.projection_mirror)
        for slider in self.projection_sliders.values():
            slider.valueChanged.connect(self.update_projection_framing)
        self.projection_mirror.toggled.connect(self.update_projection_framing)
        self.projection.scaleChanged.connect(self.projection_sliders['scale'].setValue)
        layout.addWidget(self.label('En pantalla completa, acercá el mouse a Aubar y arrastrá el tirador de su esquina inferior derecha para cambiar el tamaño.'))
        layout.addWidget(self.button('Restablecer encuadre', self.reset_projection))
        layout.addWidget(self.label('La posición recorre el espacio libre sin recortar la imagen. Para desplazarla en vertical, reducí primero el tamaño.'))
        layout.addWidget(self.button('Proyectar Aubar', self.show_projection, True))
        layout.addWidget(self.button('Cerrar proyección', self.projection.close))
        layout.addWidget(self.label('Para conversar: seleccioná un micrófono y activá Escucha automática en Dispositivos; habilitá Escuchar las respuestas en Ajustes.'))
        layout.addWidget(self.label('Se conserva la imagen completa con su fondo original. Fuente: 172 × 320 píxeles; verificá el enfoque con el proyector.'))
        layout.addStretch()
        self.refresh_projection_screens()
        self.update_projection_framing()

    def refresh_projection_screens(self):
        preferred = self.settings.value('projection/screen', '')
        screens = QApplication.screens()
        self.projection_screens.blockSignals(True)
        self.projection_screens.clear()
        for screen in screens:
            size = screen.geometry().size()
            self.projection_screens.addItem(f'{screen.name()} · {size.width()} × {size.height()}', screen)
        selected = next((i for i, screen in enumerate(screens) if screen.name() == preferred),
                        next((i for i, screen in enumerate(screens) if screen != self.screen()), 0))
        self.projection_screens.setCurrentIndex(selected)
        self.projection_screens.blockSignals(False)

    def save_projection_screen(self, index):
        screen = self.projection_screens.itemData(index)
        if screen is not None:
            self.settings.setValue('projection/screen', screen.name())

    def update_projection_framing(self, *_):
        values = [self.projection_sliders[key].value() for key in ('scale', 'x', 'y')]
        mirror = self.projection_mirror.isChecked()
        self.projection.set_framing(*values, mirror)
        for key, value in zip(('scale', 'x', 'y', 'mirror'), [*values, mirror]):
            self.settings.setValue('projection/'+key, value)

    def reset_projection(self):
        for key, value in (('scale', 100), ('x', 0), ('y', 0)):
            self.projection_sliders[key].setValue(value)
        self.projection_mirror.setChecked(False)

    def _build_chat(self):
        self.chat_panel = QFrame()
        self.chat_panel.setObjectName('card')
        layout = QVBoxLayout(self.chat_panel)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)
        title = QLabel('Conversación')
        title.setObjectName('pageHeading')
        layout.addWidget(title)
        self.chat_page_layout.addWidget(self.chat_panel, 1)
        self.chat = QTextBrowser()
        self.chat.setObjectName('conversationHistory')
        self.chat.setAccessibleName('Conversación con Aubar')
        self.chat.setOpenLinks(False)
        self.chat.setMinimumHeight(70)
        layout.addWidget(self.chat, 1)
        row = QHBoxLayout()
        self.composer = Composer()
        self.composer.setObjectName('messageComposer')
        self.composer.setAccessibleName('Mensaje para Aubar')
        self.composer.setPlaceholderText('Escribile a Aubar…')
        self.composer.setToolTip('Enter para enviar · Shift+Enter para otra línea')
        self.composer.setMaximumHeight(70)
        self.composer.sendRequested.connect(self.send)
        row.addWidget(self.composer, 1)
        self.send_button = self.button('Enviar', self.send, True)
        self.send_button.setObjectName('primary')
        row.addWidget(self.send_button)
        layout.addLayout(row)
        actions_row = QHBoxLayout()
        actions_row.addStretch()
        actions_row.addWidget(self.button('Cancelar', self.runtime.cancel))
        self.actions_button = QToolButton()
        self.actions_button.setText('Acciones')
        self.actions_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(self.actions_button)
        menu.addAction('Nueva conversación', self.runtime.reset)
        menu.addAction('Escuchar última respuesta', lambda: self.runtime.speak())
        menu.addAction('Consultar portfolio', lambda: self.prompt('¿Qué proyectos tiene Nahuel en su portfolio?'))
        menu.addAction('Consultar WhatsApp', lambda: self.prompt('¿Qué mensajes recientes tengo en WhatsApp?'))
        menu.addSeparator()
        menu.addAction('Detener voz', self.runtime.stop_voice)
        self.actions_button.setMenu(menu)
        actions_row.addWidget(self.actions_button)
        layout.addLayout(actions_row)
        self.append('Aubar', 'Hola, Nahuel. Podés escribirme o activar el micrófono. Mis conexiones se configuran desde el menú lateral.')

    def _build_navigation(self):
        self.sidebar_toggle = self.button('‹ Plegar menú', self.toggle_sidebar)
        self.sidebar_layout.addWidget(self.sidebar_toggle)
        logo = QLabel()
        pixmap = QPixmap(str(ASSETS / 'aubar-logo.webp'))
        # The source has generous transparent margins; crop to its visible artwork.
        logo.setPixmap(pixmap.copy(95, 170, 315, 160).scaled(
            145, 80, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation))
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setAccessibleName('Logo de Aubar')
        self.brand_label = logo
        self.brand_pixmap = pixmap
        self.setWindowIcon(QIcon(pixmap.copy(195, 170, 110, 90)))
        self.sidebar_layout.addWidget(logo)
        subtitle = self.label('Tu asistente personal')
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.brand_subtitle = subtitle
        self.sidebar_layout.addWidget(subtitle)
        self.sidebar_layout.addSpacing(20)
        self.navigation = QButtonGroup(self)
        self.nav_buttons = {}
        for key in ('Inicio', 'Conversación', 'Proyección', 'Cámara', 'Dispositivos', 'Conexiones'):
            button = self.button(key, self.open_vision if key == 'Cámara' else
                                 lambda checked=False, name=key: self.navigate(name))
            button.setObjectName('nav')
            button.setAccessibleName(key)
            button.setToolTip(key)
            button.setIcon(navigation_icon(key))
            button.setIconSize(QSize(22, 22))
            if key != 'Cámara':
                button.setCheckable(True)
                self.navigation.addButton(button)
            self.nav_buttons[key] = button
            self.sidebar_layout.addWidget(button)
        self.sidebar_layout.addStretch()
        self.sidebar_device = self.label('ESP32 desconectado')
        self.sidebar_layout.addWidget(self.sidebar_device)
        settings = self.button('Ajustes', lambda: self.navigate('Ajustes'))
        settings.setObjectName('nav')
        settings.setAccessibleName('Ajustes')
        settings.setToolTip('Ajustes')
        settings.setIcon(navigation_icon('Ajustes'))
        settings.setIconSize(QSize(22, 22))
        settings.setCheckable(True)
        self.navigation.addButton(settings)
        self.nav_buttons['Ajustes'] = settings
        self.sidebar_layout.addWidget(settings)
        self.expanded_sidebar_width = 190
        self.shell_splitter.splitterMoved.connect(self.sidebar_resized)
        self.shell_splitter.reset_requested = self.toggle_sidebar
        self.home_content.reset_requested = self.reset_panel_sizes
        self.navigate('Inicio')

    def navigate(self, name):
        if name == 'Proyección':
            self.refresh_projection_screens()
        if name != 'Inicio' and self.home_content.count() == 2:
            self.home_sizes = self.home_content.sizes()
        if name == 'Inicio':
            self.home_content.addWidget(self.chat_panel)
            self.home_content.setSizes(self.home_sizes)
        elif name == 'Conversación':
            self.chat_page_layout.addWidget(self.chat_panel, 1)
        self.stack.setCurrentWidget(self.pages[name])
        self.nav_buttons[name].setChecked(True)
        if name == 'Conversación':
            self.composer.setFocus()

    def sidebar_resized(self, *_):
        width = self.shell_splitter.sizes()[0]
        collapsed = width < 140
        if not collapsed:
            self.expanded_sidebar_width = width
        for name, button in self.nav_buttons.items():
            button.setText('' if collapsed else name)
        self.brand_subtitle.setVisible(not collapsed)
        self.sidebar_device.setVisible(not collapsed)
        self.sidebar_toggle.setText('›' if collapsed else '‹ Plegar menú')
        self.sidebar_toggle.setToolTip('Expandir menú' if collapsed else 'Plegar menú')
        self.sidebar_layout.setContentsMargins(8 if collapsed else 16, 20, 8 if collapsed else 16, 16)
        artwork = self.brand_pixmap.copy(195, 170, 110, 90) if collapsed else self.brand_pixmap.copy(95, 170, 315, 160)
        self.brand_label.setPixmap(artwork.scaled(48 if collapsed else 145, 80,
                                  Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def toggle_sidebar(self):
        collapsed = self.shell_splitter.sizes()[0] < 140
        width = self.expanded_sidebar_width if collapsed else 80
        # Hide labels before shrinking so their size hints do not hold the menu open.
        if not collapsed:
            for button in self.nav_buttons.values():
                button.setText('')
            self.brand_subtitle.hide()
            self.sidebar_device.hide()
        self.shell_splitter.setSizes([width, max(1, self.width()-width-12)])
        self.sidebar_resized()

    def reset_panel_sizes(self):
        self.home_sizes = [280, 700]
        self.home_content.setSizes(self.home_sizes)

    def open_vision(self):
        if self.vision_dialog is None:
            from .vision import VisionDialog
            self.vision_dialog = VisionDialog(self)
            self.vision_dialog.alertRaised.connect(self.camera_alert)
            self.vision_dialog.recognizedRaised.connect(self.camera_positive)
            self.vision_dialog.deviceConnectRequested.connect(self.runtime.connect)
        self.update_vision_device()
        self.vision_dialog.show()
        self.vision_dialog.raise_()

    def update_vision_device(self):
        if self.vision_dialog is not None:
            ports = [(self.ports.itemData(i), self.ports.itemText(i),
                      bool(self.ports.itemData(i, Qt.ItemDataRole.UserRole+1)))
                     for i in range(self.ports.count())]
            self.vision_dialog.set_device_state(
                self.runtime.connected, self.runtime.session.port, ports,
                busy='connect' in self.runtime.jobs,
                supported=self.runtime.session.alert_supported)

    def camera_alert(self, message):
        self.append('Cámara', message)
        self.statusBar().showMessage(message, 10000)
        if hasattr(self.runtime, 'camera_alert'):
            self.runtime.camera_alert()

    def camera_positive(self, message):
        self.statusBar().showMessage(message, 7000)
        self.runtime.camera_positive()

    def _restore_layout(self):
        geometry = self.settings.value('geometry')
        if geometry:
            self.restoreGeometry(geometry)
        # Legacy dock state deliberately does not apply to sidebar pages.
        state = self.settings.value('sidebarSplitter')
        if not state or not self.shell_splitter.restoreState(state):
            self.shell_splitter.setSizes([190, 1090])
        try:
            self.expanded_sidebar_width = max(140, min(320, int(self.settings.value('sidebarExpandedWidth', 190))))
        except (TypeError, ValueError):
            self.expanded_sidebar_width = 190
        self.sidebar_resized()
        state = self.settings.value('homeSplitter')
        if state and self.home_content.restoreState(state):
            self.home_sizes = self.home_content.sizes()
        else:
            self.reset_panel_sizes()
        self.navigate('Inicio')

    def reset_layout(self):
        self.reset_panel_sizes()
        self.avatar.center_avatar()
        self.navigate('Inicio')

    def show_projection(self):
        if self.player is None:
            self.state.setText('El retrato no está disponible para proyectar.')
            return
        self.projection.set_image(self.current_image)
        self.refresh_projection_screens()
        screen = self.projection_screens.currentData()
        if screen is not None:
            self.projection.present(screen)

    def show_mascot(self):
        if self.player is None:
            self.state.setText('El retrato no está disponible. Revisá sus archivos antes de usar la miniatura.')
            return
        screen = self.screen().availableGeometry()
        self.mascot.move(screen.right()-self.mascot.width()-24, screen.bottom()-self.mascot.height()-24)
        self.mascot.image = self.current_image
        self._update_mascot_status()
        self.mascot.show()
        self.hide()

    def restore_workspace(self):
        self.mascot.hide()
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def append(self, author, text):
        color = '#365f80' if author == 'Aubar' else '#5b5142'
        safe = html.escape(text).replace('\n', '<br>')
        self.chat.append(f'<p style="margin:8px 0"><b style="color:{color}">{html.escape(author)}</b><br>{safe}</p>')
        self.chat.moveCursor(QTextCursor.MoveOperation.End)

    def prompt(self, text):
        self.navigate('Conversación')
        self.composer.setPlainText(text)
        self.composer.setFocus()
        self.composer.moveCursor(QTextCursor.MoveOperation.End)

    def send(self):
        if self.runtime.send(self.composer.toPlainText()):
            self.composer.clear()

    def reload(self):
        self.runtime.reload()

    def connect_device(self):
        port = self.ports.currentData()
        if port:
            self.runtime.connect(port)

    def toggle_auto(self, enabled):
        self.runtime.set_auto(enabled, self.inputs.currentData())

    def toggle_record(self):
        if self.runtime.recording:
            self.runtime.finish_recording()
        else:
            self.runtime.start_recording(self.inputs.currentData())

    def set_voice(self, enabled):
        self.runtime.voice = enabled
        if not enabled:
            self.runtime.stop_voice()

    def select_expression(self):
        kind, identifier, label = self.expressions.currentData()
        self.runtime.select(VoiceAction(kind, identifier, label))

    def _event(self, kind, value):
        if kind == 'camera_led':
            if self.vision_dialog is not None:
                self.vision_dialog.add_notice(value)
        elif kind in ('user', 'assistant'):
            self.append('Vos' if kind == 'user' else 'Aubar', value)
        elif kind == 'clear':
            self.chat.clear()
        elif kind in ('status', 'error'):
            self.state.setText(value)
            self.statusBar().showMessage(value, 10000)
            self.mascot.set_status(value, hold=8 if kind == 'error' else 3)
            if kind == 'error':
                self.last_error = value
                self.append('Aviso', value)
        elif kind == 'config':
            self.config_label.setText('Groq · texto / Director local · actuación\n'+value)
            config = self.runtime.config
            self.whatsapp_state.setText('Puente configurado · comprobando conexión' if config and config.whatsapp_control_url else 'Control local sin configurar')
        elif kind == 'visual':
            if self.player:
                self.player.select(value)
        elif kind == 'social_smile':
            if self.player:
                self.player.set_social_smile(value)
        elif kind == 'speech_frame':
            if self.player:
                self.player.set_speech_frame(value)
        elif kind == 'speaking':
            if self.player:
                self.player.set_speaking(value)
        elif kind == 'recognized':
            self.statusBar().showMessage('Reconocido: '+value, 12000)
        elif kind == 'voice_rejected':
            text, message = value
            self.append('Micrófono', 'Frase reconocida: '+text+'\n'+message)
        elif kind == 'device':
            self.device_state.setText('ESP32 conectado · PC y placa' if value else 'Usando el avatar de la PC')
        elif kind in ('ports', 'inputs'):
            combo = self.ports if kind == 'ports' else self.inputs
            selected = combo.currentData()
            combo.clear()
            for item in value:
                combo.addItem(item.label, item.device if kind == 'ports' else item.index)
                if kind == 'ports':
                    combo.setItemData(combo.count()-1, item.is_esp32, Qt.ItemDataRole.UserRole+1)
            index = combo.findData(selected)
            if index < 0 and kind == 'ports':
                index = next((i for i, item in enumerate(value) if item.is_esp32), 0)
            if index < 0 and kind == 'inputs':
                index = next((i for i, item in enumerate(value) if item.is_default), 0)
            combo.setCurrentIndex(max(0, index))
        elif kind == 'whatsapp':
            status, events, missed = value
            self.whatsapp_state.setText('Puente conectado' if status == 'connected' else 'Puente no disponible · reintentando')
            for event in events:
                name = event['name'] or 'Contacto …'+event['sender'][-4:]
                self.inbox.append(html.escape(name+': '+event['text']).replace('\n', '<br>'))
                if self.read_notices.isChecked() and self.runtime.voice and not self.runtime.busy and not self.runtime.speech.busy:
                    from ...models.avatar.ai_avatar import normalize_reply
                    self.runtime.speak(normalize_reply(('Mensaje de '+name+': '+event['text'])[:1800]))
            if missed:
                self.inbox.append('Hay mensajes anteriores fuera de la ventana del puente. Revisá WhatsApp.')

    def _update_mascot_status(self):
        runtime = self.runtime
        self.mascot.listening_enabled = runtime.auto
        if time.monotonic() < self.mascot.status_until:
            return
        if runtime.speech.articulating:
            text = 'Hablando…'
        elif runtime.speech.busy:
            text = 'Preparando la voz…'
        elif runtime.busy:
            text = self.state.text()
        elif runtime.recording:
            text = 'Grabando una frase…'
        elif runtime.auto_starting:
            text = 'Preparando micrófono…'
        elif runtime.auto_ready and runtime.automatic.listening.is_set():
            text = ('Calibrando micrófono…' if runtime.automatic.calibrating else
                    'Te escucho…' if runtime.automatic.speaking else 'Escuchando · podés hablar')
        elif runtime.auto:
            text = 'Escucha en pausa · esperando audio'
        else:
            text = 'Micrófono desactivado · clic derecho'
        self.mascot.set_status(text)

    def tick(self):
        for kind, value in self.runtime.tick():
            self._event(kind, value)
        self.send_button.setEnabled(not self.runtime.busy)
        self.connect_button.setEnabled(not self.runtime.connected and self.ports.count() > 0)
        self.disconnect_button.setEnabled(self.runtime.connected)
        self.record.setText('Terminar' if self.runtime.recording else 'Hablar')
        self.record.setEnabled(self.inputs.count() > 0 and (self.runtime.recording or not self.runtime.busy and not self.runtime.auto))
        self.home_record.setText('Terminar grabación' if self.runtime.recording else 'Hablar con Aubar')
        self.home_record.setEnabled(self.record.isEnabled())
        self.inputs.setEnabled(not self.runtime.recording and not self.runtime.auto)
        if self.auto.isChecked() != self.runtime.auto:
            self.auto.blockSignals(True)
            self.auto.setChecked(self.runtime.auto)
            self.auto.blockSignals(False)
        self.mic_level.setText('Escucha automática activa' if self.runtime.auto else 'Grabando…' if self.runtime.recording else 'Micrófono desactivado')
        self.update_summary()
        self._update_mascot_status()
        self.update_vision_device()
        if self.player:
            try:
                data = self.player.render()
                if data is not None:
                    bank = self.player.bank
                    self.current_image = QImage(data, bank.width, bank.height, bank.width*4, QImage.Format.Format_RGBA8888).copy()
                    self.avatar.set_image(self.current_image)
                    if self.projection.isVisible():
                        self.projection.set_image(self.current_image)
                    if self.mascot.isVisible():
                        self.mascot.image = self.current_image
                        self.mascot.update()
            except (ValueError, IndexError, KeyError):
                self.state.setText('No se pudo reproducir el retrato. Revisá el banco de imágenes.')
                self.player = None

    def update_summary(self):
        connected = self.runtime.connected
        port = self.runtime.session.port
        self.sidebar_device.setText('ESP32 conectado' if connected else 'ESP32 desconectado')
        self.summary_labels['ESP32'].setText('Conectado · '+str(port) if connected else 'Desconectado')
        mic = ('Grabando' if self.runtime.recording else
               'Escucha activa' if self.runtime.auto and self.runtime.auto_ready
               and self.runtime.automatic.listening.is_set() else
               'Preparando escucha' if self.runtime.auto_starting else
               'Escucha en pausa' if self.runtime.auto else
               'Disponible' if self.inputs.count() else 'No disponible')
        self.summary_labels['Micrófono'].setText(mic)
        self.home_mic.setText(mic if self.runtime.auto or self.runtime.recording else 'Micrófono desactivado')
        panel = self.vision_dialog
        camera = panel.capture_state if panel else 'Apagada'
        self.summary_labels['Cámara'].setText(camera)

    def closeEvent(self, event):
        if not self.closed:
            self.closed = True
            self.timer.stop()
            self.projection.close()
            if self.vision_dialog is not None:
                self.vision_dialog.shutdown()
            self.settings.setValue('geometry', self.saveGeometry())
            self.settings.setValue('desktopLayoutVersion', 2)
            self.settings.setValue('sidebarSplitter', self.shell_splitter.saveState())
            self.settings.setValue('sidebarExpandedWidth', self.expanded_sidebar_width)
            if self.home_content.count() == 2:
                self.settings.setValue('homeSplitter', self.home_content.saveState())
            else:
                # Reattach only at shutdown to save the last home split, not a one-pane state.
                self.home_content.addWidget(self.chat_panel)
                self.home_content.setSizes(self.home_sizes)
                self.settings.setValue('homeSplitter', self.home_content.saveState())
            self.mascot.hide()
            self.mascot.deleteLater()
            self.runtime.close()
        event.accept()


def main():
    app = QApplication.instance() or QApplication([])
    app.setApplicationName('Aubar Desktop')
    app.setOrganizationName('Aubar')
    load_fonts()
    app.setFont(QFont('Geist', 10))
    window = AubarWindow()
    window.show()
    return app.exec()

"""Serial operations. Call from a worker, not the Tk event loop."""
from dataclasses import dataclass
import time

import serial
from serial.tools import list_ports

from .protocol import DeviceError, DeviceStatus, parse_status, encode_action


@dataclass(frozen=True)
class DevicePort:
    device: str
    description: str
    is_esp32: bool = False

    @property
    def label(self) -> str:
        return f"{self.device} — {self.description}"


def available_ports() -> list[DevicePort]:
    return [DevicePort(p.device, p.description or "Puerto serie", p.vid == 0x303A)
            for p in sorted(list_ports.comports())]


class DeviceSession:
    def __init__(self, serial_factory=serial.Serial, timeout: float = 2.5):
        self._factory = serial_factory
        self._timeout = timeout
        self._serial = None
        self.port: str | None = None
        self.version: int | None = None
        self.speech_supported = None
        self.smile_supported = None
        self.alert_supported = None
        self.green_supported = None

    @property
    def connected(self) -> bool:
        return self._serial is not None and self._serial.is_open

    def close(self) -> None:
        connection, self._serial = self._serial, None
        self.port = None
        self.version = None
        self.speech_supported = None
        self.smile_supported = None
        self.alert_supported = None
        self.green_supported = None
        if connection is not None:
            try:
                connection.close()
            except (serial.SerialException, OSError):
                pass

    def _readline(self, deadline: float) -> str:
        data = bytearray()
        while time.monotonic() < deadline:
            byte = self._serial.read(1)
            if not byte:
                continue
            if byte == b"\n":
                try:
                    return data.decode("ascii").rstrip("\r")
                except UnicodeDecodeError as exc:
                    raise DeviceError("La respuesta USB no pertenece al protocolo de Aubar Bot.") from exc
            data.extend(byte)
            if len(data) > 256:
                raise DeviceError("El dispositivo envió una respuesta demasiado larga.")
        raise DeviceError("El dispositivo no responde. Revisá el cable y volvé a conectar.")

    def connect(self, port: str) -> DeviceStatus:
        self.close()
        try:
            # Configure lines before opening to avoid an RTS/DTR reset pulse.
            self._serial = self._factory(port=None, baudrate=115200, timeout=0.1, write_timeout=1)
            self._serial.dtr = True
            self._serial.rts = False
            self._serial.port = port
            self._serial.open()
            self._serial.reset_input_buffer()
            self._serial.write(b"\nPING\n")
            deadline = time.monotonic() + self._timeout
            while True:
                reply = self._readline(deadline)
                if reply in ("OK PONG 2", "OK PONG 3", "OK PONG 4"):
                    self.version = int(reply.rsplit(' ',1)[1])
                    break
                if reply.startswith("OK PONG "):
                    raise DeviceError("El firmware usa otra versión del protocolo; se necesita la versión 2, 3 o 4.")
            self.port = port
            return self.status()
        except DeviceError:
            self.close()
            raise
        except (serial.SerialException, OSError, ValueError) as exc:
            self.close()
            raise DeviceError(f"No se pudo abrir {port}. Revisá el cable y cerrá otros monitores serie.") from exc

    def status(self) -> DeviceStatus:
        if not self.connected:
            raise DeviceError("Primero conectá el dispositivo.")
        try:
            self._serial.write(b"STATUS\n")
            reply = self._readline(time.monotonic() + self._timeout)
            return parse_status(reply)
        except DeviceError:
            self.close()
            raise
        except (serial.SerialException, OSError) as exc:
            self.close()
            raise DeviceError("Se perdió la conexión USB. Revisá el cable y volvé a conectar.") from exc

    def set_speaking(self, speaking: bool, *, smile=False) -> bool:
        """Optional v4 extension; old firmware safely declines the feature."""
        if not self.connected:
            raise DeviceError('Primero conectá el dispositivo.')
        if self.speech_supported is False:
            return False
        smiling = speaking and smile and self.smile_supported is not False
        message = 'SPEECH ' + ('smile' if smiling else 'on' if speaking else 'off')
        self._serial.write((message+'\n').encode('ascii'))
        reply = self._readline(time.monotonic()+self._timeout)
        if smiling and reply in ('ERR UNKNOWN_COMMAND', 'ERR INVALID_ARGUMENT'):
            self.smile_supported = False
            return self.set_speaking(speaking)
        if reply == 'ERR UNKNOWN_COMMAND':
            self.speech_supported = False
            return False
        if reply != 'OK APPLIED '+message:
            raise DeviceError('El ESP32 no confirmó la animación de habla.')
        self.speech_supported = True
        if smiling:
            self.smile_supported = True
        return True

    def set_alert(self, red=True) -> bool:
        """Optional extension; a red pulse expires on the device after 5 seconds."""
        return self.set_indicator('red' if red else 'off') == 'applied'

    def set_indicator(self, color):
        """Return applied/held/unsupported without treating an old firmware as a disconnect."""
        if color not in ('red', 'green', 'off'):
            raise DeviceError('El color de la señal no es válido.')
        if not self.connected:
            raise DeviceError('Primero conectá el ESP32 para usar la señal luminosa.')
        if self.alert_supported is False or color == 'green' and self.green_supported is False:
            return 'unsupported'
        message = 'ALERT ' + color
        try:
            self._serial.write((message+'\n').encode('ascii'))
            reply = self._readline(time.monotonic()+self._timeout)
            if reply == 'ERR UNKNOWN_COMMAND':
                self.alert_supported = False
                return 'unsupported'
            if color == 'green' and reply == 'ERR INVALID_ARGUMENT':
                self.green_supported = False
                return 'unsupported'
            if color == 'green' and reply == 'OK ALERT HELD red':
                self.green_supported = True
                return 'held'
            if reply != 'OK APPLIED '+message:
                raise DeviceError('El ESP32 no confirmó la señal luminosa.')
            self.alert_supported = True
            if color == 'green': self.green_supported = True
            return 'applied'
        except (DeviceError, serial.SerialException, OSError) as error:
            self.close()
            raise DeviceError('No se confirmó la señal luminosa. El aviso de PC sigue disponible; reconectá el ESP32.') from error

    def apply_action(self, action) -> DeviceStatus:
        message = encode_action(action)
        if not self.connected:
            raise DeviceError('Conectá el ESP32 y repetí la orden de voz.')
        if getattr(action,'look',None) is not None and self.version!=4:
            raise DeviceError('Los comandos combinados requieren firmware USB v4. Actualizá la placa.')
        acknowledged = False
        try:
            self._serial.write(message)
            reply = self._readline(time.monotonic() + self._timeout)
            expected = 'OK APPLIED '+message.decode('ascii').rstrip('\n')
            if reply != expected:
                raise DeviceError('El ESP32 no confirmó la orden esperada.')
            acknowledged = True
            return self.status()
        except (DeviceError, serial.SerialException, OSError) as exc:
            self.close()
            if acknowledged:
                raise DeviceError('El ESP32 confirmó la orden, pero se perdió la consulta de estado. Reconectá para comprobarlo.') from exc
            raise DeviceError('No se pudo confirmar la orden. Puede haberse aplicado; no se reenviará. Reconectá y comprobá el estado.') from exc

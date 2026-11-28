"""Asynchronous local TTS. Text is independent of avatar commands."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from tempfile import TemporaryDirectory
from threading import Event, Lock


class SpeechError(Exception):
    """Actionable output error; callers can keep using the panel and USB."""


class SpeechCancelled(SpeechError):
    """Playback was explicitly stopped, rather than failing."""


@dataclass(frozen=True)
class SpeechVoice:
    id: str
    name: str
    language: str


class ProcessSpeechBackend:
    VOICE_LANGUAGES=('es',)
    def __init__(self, process_factory=subprocess.Popen):
        self._factory = process_factory
        self._process = None
        self._lock = Lock()
        self._closed = False
        self._active_cancel = None

    def _command(self):
        raise NotImplementedError

    def _request(self, payload, timeout=30, cancel_event=None):
        if os.name != 'nt':
            raise SpeechError('La voz local de esta versión requiere Windows.')
        process=None
        try:
            with self._lock:
                if self._closed:
                    raise SpeechError('El motor de voz está cerrado.')
                if self._process is not None and self._process.poll() is None:
                    raise SpeechError('El proceso de voz anterior todavía no se cerró. Detenelo antes de volver a probar.')
                if cancel_event is not None and cancel_event.is_set():
                    raise SpeechCancelled('Reproducción detenida.')
                process = self._factory(
                    self._command(),
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    encoding='utf-8', creationflags=subprocess.CREATE_NO_WINDOW,
                )
                self._process = process
                self._active_cancel = cancel_event
            stdout, _ = process.communicate(json.dumps(payload, ensure_ascii=False), timeout=timeout)
            with self._lock:
                if cancel_event is not None and cancel_event.is_set():
                    raise SpeechCancelled('Reproducción detenida.')
                if self._closed:
                    raise SpeechError('Se canceló la reproducción al cerrar el motor de voz.')
            response = self._response(stdout)
            if process.returncode != 0:
                raise SpeechError('El motor de voz terminó con un error.')
            return response
        except subprocess.TimeoutExpired as exc:
            try:
                process.kill()
            except OSError:
                pass
            process.communicate()
            raise SpeechError('La reproducción de voz excedió el tiempo de espera y se detuvo.') from exc
        except OSError as exc:
            raise SpeechError('No se pudo iniciar el motor de voz local.') from exc
        finally:
            # A failed pipe read must not leave a helper (and its audio) alive.
            # Cleanup runs in the speech worker, never in the Tk event loop.
            if process is not None:
                try:
                    self._reap(process)
                except (OSError,subprocess.TimeoutExpired) as exc:
                    raise SpeechError('No se pudo cerrar el proceso de voz anterior. Cerrá el panel antes de volver a probar.') from exc
            with self._lock:
                if self._process is process:
                    self._process = None
                    self._active_cancel = None

    @staticmethod
    def _response(stdout):
        try:
            response = json.loads(stdout)
        except (ValueError, TypeError) as exc:
            raise SpeechError('El motor de voz no devolvió una respuesta válida.') from exc
        if not isinstance(response, dict):
            raise SpeechError('El motor de voz devolvió una respuesta inválida.')
        if not response.get('ok'):
            if response.get('code')=='MODEL_MISSING':
                raise SpeechError('Falta el modelo de Kokoro o está incompleto. Cerrá el panel y abrilo con start_control.ps1 para prepararlo.')
            if response.get('code')=='DEPENDENCY_MISSING':
                raise SpeechError('Faltan dependencias de la voz local. Cerrá el panel y abrilo con start_control.ps1 para instalarlas.')
            raise SpeechError('No se pudo reproducir la voz. Revisá la salida de audio y las voces de Windows.')
        return response

    @staticmethod
    def _reap(process):
        try:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=1)
        except OSError:
            try:
                process.kill()
                process.wait(timeout=1)
            except OSError:
                pass
        finally:
            for name in ('stdin','stdout','stderr'):
                stream=getattr(process,name,None)
                if stream is not None:
                    try:
                        stream.close()
                    except OSError:
                        pass

    def voices(self, *, cancel_event=None):
        response = self._request({'action':'voices'}, cancel_event=cancel_event)
        try:
            voices = [SpeechVoice(**voice) for voice in response['voices']]
            if not voices or any(not voice.language.startswith(self.VOICE_LANGUAGES) for voice in voices):
                raise ValueError('No compatible voice')
            return voices
        except (KeyError, TypeError, ValueError) as exc:
            raise SpeechError('No se pudo consultar una voz compatible.') from exc

    def speak(self, text, volume=100, rate=0, *, cancel_event=None, performance=None):
        payload={'action':'speak','text':text,'volume':volume,'rate':rate}
        if performance:
            payload['segments']=performance
        response = self._request(
            payload,
            timeout=max(30, min(300, len(text)*.3+15)),
            cancel_event=cancel_event,
        )
        try:
            voice = SpeechVoice(**response['voice'])
            if not voice.language.startswith(self.VOICE_LANGUAGES):
                raise ValueError('Unsupported voice language')
            return voice
        except (KeyError, TypeError, ValueError) as exc:
            raise SpeechError('El motor no confirmó una voz válida.') from exc

    def stop(self, cancel_event=None):
        with self._lock:
            if cancel_event is not None and self._active_cancel is not cancel_event:
                return
            process = self._process
            if process is not None and process.poll() is None:
                try:
                    process.terminate()
                except OSError:
                    pass

    def close(self):
        with self._lock:
            self._closed = True
            process = self._process
            if process is not None and process.poll() is None:
                try:
                    process.terminate()
                except OSError:
                    pass




class KokoroBackend(ProcessSpeechBackend):
    VOICE_LANGUAGES=('es','en')
    supports_performance=True
    _playback_state = None

    def __init__(self, process_factory=subprocess.Popen):
        super().__init__(process_factory)
        from .warm_worker import WarmWorker
        self._worker = WarmWorker(lambda: self._command() + ['--persistent'], process_factory)

    def _warm_request(self, payload, timeout=30, cancel_event=None):
        from .warm_worker import WorkerError
        try:
            return self._response(self._worker.request(payload, timeout, cancel_event))
        except (WorkerError, OSError) as error:
            if cancel_event is not None and cancel_event.is_set():
                raise SpeechCancelled('Reproducción detenida.') from error
            raise SpeechError(str(error) if isinstance(error, WorkerError)
                              else 'No se pudo iniciar el motor de voz local.') from error

    def stop(self, cancel_event=None):
        self._worker.stop(cancel_event)

    def close(self):
        self._worker.close()

    @property
    def playback(self):
        path = self._playback_state
        if path is None:
            return {}
        try:
            state = json.loads(path.read_text(encoding='utf-8'))
            return state if state['start'] <= time.monotonic() < state['end'] else {}
        except (OSError, ValueError, KeyError, TypeError):
            return {}

    @property
    def playing(self):
        return bool(self.playback)

    @property
    def speech_frame(self):
        state = self.playback
        motion = state.get('motion', {})
        if not isinstance(motion, dict) or motion.get('fps') != 24:
            return None
        frames = motion.get('frames')
        if not isinstance(frames, list) or not 1 <= len(frames) <= 7200:
            return None
        index = int((max(0., time.monotonic()-state.get('start', 0))+1e-6)*24)
        frame = frames[min(index, len(frames)-1)]
        return frame if type(frame) is int and 0 <= frame < 180 else None

    @property
    def performance(self):
        state=self.playback
        elapsed=time.monotonic()-state.get('start',0)
        for index,segment in enumerate(state.get('timeline',[])):
            if segment['from']<=elapsed<segment['until']:
                return {**segment,'index':index,'articulating':elapsed<segment['speech_end']}
        return None

    @property
    def articulating(self):
        segment=self.performance
        return segment['articulating'] if segment else self.playing

    def _request(self, payload, *args, **kwargs):
        if payload.get('action') != 'speak':
            return self._warm_request(payload, *args, **kwargs)
        # The worker only announces playback after synthesis has finished.
        # A tiny local marker keeps subprocess stdout reserved for JSON responses.
        with TemporaryDirectory(prefix='aubar-speech-') as directory:
            path = Path(directory) / 'playback.json'
            path.write_text('{}', encoding='utf-8')
            self._playback_state = path
            try:
                return self._warm_request({**payload, 'playback_state': str(path)}, *args, **kwargs)
            finally:
                self._playback_state = None

    def _command(self):
        # pythonw has no console streams; a hidden python.exe supplies JSON pipes.
        executable=Path(sys.executable)
        if executable.name.lower()=='pythonw.exe':
            executable=executable.with_name('python.exe')
        return [str(executable),'-X','utf8',str(Path(__file__).with_name('kokoro_speech.py'))]


class SpeechEngine:
    """Submit work from Tk; consume Future results without waiting in Tk."""
    MAX_TEXT_LENGTH = 2000

    def __init__(self, backend=None):
        self.backend = backend or KokoroBackend()
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='aubar-speech')
        self._lock = Lock()
        self._closed = False
        self._future = None
        self._cancel = None

    @property
    def busy(self):
        with self._lock:
            return self._future is not None and not self._future.done()

    @property
    def playing(self):
        with self._lock:
            active = (not self._closed and self._cancel is not None
                      and not self._cancel.is_set() and self._future is not None
                      and not self._future.done())
        return active and bool(getattr(self.backend, 'playing', False))

    @property
    def performance(self):
        return getattr(self.backend,'performance',None) if self.playing else None

    @property
    def speech_frame(self):
        return getattr(self.backend, 'speech_frame', None) if self.playing else None

    @property
    def articulating(self):
        return self.playing and bool(getattr(self.backend,'articulating',True))

    def _submit(self, operation):
        with self._lock:
            if self._closed:
                raise SpeechError('El motor de voz está cerrado.')
            if self._future is not None and not self._future.done():
                raise SpeechError('El motor de voz está ocupado. Esperá a que termine.')
            cancel = Event()
            self._cancel = cancel
            self._future = self._executor.submit(lambda:operation(cancel))
            return self._future

    def voices(self):
        return self._submit(lambda cancel:self.backend.voices(cancel_event=cancel))

    def speak(self, text, *, volume=100, rate=0, performance=None):
        if not isinstance(text, str) or not text.strip() or len(text)>self.MAX_TEXT_LENGTH or '\x00' in text:
            raise SpeechError('El texto de voz debe tener entre 1 y 2000 caracteres y no contener NUL.')
        if type(volume) is not int or not 0<=volume<=100 or type(rate) is not int or not -10<=rate<=10:
            raise SpeechError('El volumen debe estar entre 0 y 100 y la velocidad entre -10 y 10.')
        if performance:
            from ...models.avatar.ai_avatar import parse_segments
            payload=[segment.payload() for segment in performance]
            parse_segments(payload,text)
            if getattr(self.backend,'supports_performance',False):
                return self._submit(lambda cancel:self.backend.speak(text,volume,rate,cancel_event=cancel,performance=payload))
        return self._submit(lambda cancel:self.backend.speak(text,volume,rate,cancel_event=cancel))

    def stop(self):
        with self._lock:
            future, cancel = self._future, self._cancel
            if future is None or future.done():
                return
            cancel.set()
        future.cancel()
        self.backend.stop(cancel)

    def close(self):
        with self._lock:
            if self._closed:
                return
            self._closed = True
        try:
            self.stop()
            self.backend.close()
        finally:
            self._executor.shutdown(wait=False, cancel_futures=True)

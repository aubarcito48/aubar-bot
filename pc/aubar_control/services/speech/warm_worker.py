"""Single-flight JSON-lines helper, retained briefly between local voice requests."""
import json
import queue
import subprocess
from threading import Lock, Thread, Timer
import time


class WorkerError(Exception):
    pass


class WarmWorker:
    def __init__(self, command, factory=subprocess.Popen, idle_seconds=30):
        self.command = command
        self.factory = factory
        self.idle_seconds = idle_seconds
        self.lock = Lock()
        self.process = None
        self.responses = None
        self.timer = None
        self.active = False
        self.cancel = None
        self.closed = False
        self.generation = 0

    @staticmethod
    def _read(stream, responses):
        try:
            for line in stream:
                responses.put(line)
        except (OSError, ValueError):
            pass
        finally:
            responses.put(None)

    @staticmethod
    def _dispose(process):
        try:
            if process.poll() is None:
                process.terminate()
            try:
                process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=1)
        finally:
            for stream in (process.stdin, process.stdout, process.stderr):
                if stream is not None:
                    stream.close()

    def _expire(self, process, generation):
        with self.lock:
            if self.process is not process or self.active or generation != self.generation:
                return
            self.process = None
            self.timer = None
        self._dispose(process)

    def request(self, payload, timeout, cancel_event=None):
        with self.lock:
            if self.closed:
                raise WorkerError('El motor de voz está cerrado.')
            if self.active:
                raise WorkerError('El motor de voz está ocupado.')
            if cancel_event is not None and cancel_event.is_set():
                raise WorkerError('Reproducción detenida.')
            if self.timer:
                self.timer.cancel()
                self.timer = None
            self.generation += 1
            if self.process is None:
                self.process = self.factory(self.command(), stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, encoding='utf-8',
                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                self.responses = queue.Queue()
                Thread(target=self._read, args=(self.process.stdout, self.responses),
                       daemon=True, name='aubar-voice-output').start()
            process, responses = self.process, self.responses
            self.active, self.cancel = True, cancel_event
        succeeded = False
        try:
            process.stdin.write(json.dumps(payload, ensure_ascii=False) + '\n')
            process.stdin.flush()
            deadline = time.monotonic() + timeout
            while True:
                if cancel_event is not None and cancel_event.is_set():
                    raise WorkerError('Reproducción detenida.')
                with self.lock:
                    if self.closed:
                        raise WorkerError('El motor de voz está cerrado.')
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise WorkerError('La reproducción de voz excedió el tiempo de espera y se detuvo.')
                try:
                    response = responses.get(timeout=min(.1, remaining))
                except queue.Empty:
                    continue
                if response is None:
                    raise WorkerError('El motor de voz terminó sin responder.')
                try:
                    if not isinstance(json.loads(response), dict):
                        raise ValueError('Expected object')
                except ValueError as error:
                    raise WorkerError('El motor de voz no devolvió una respuesta válida.') from error
                with self.lock:
                    if self.closed or (cancel_event is not None and cancel_event.is_set()):
                        raise WorkerError('Reproducción detenida.')
                succeeded = True
                return response
        finally:
            with self.lock:
                self.active, self.cancel = False, None
                if succeeded and not self.closed and not (cancel_event and cancel_event.is_set()):
                    self.timer = Timer(self.idle_seconds, self._expire, args=(process, self.generation))
                    self.timer.daemon = True
                    self.timer.start()
                    dispose = False
                else:
                    self.process = None
                    dispose = True
            if dispose:
                self._dispose(process)

    def stop(self, cancel_event=None):
        with self.lock:
            if cancel_event is not None and self.cancel is not cancel_event:
                return
            if self.active and self.process is not None:
                if self.cancel is not None:
                    self.cancel.set()
                try:
                    self.process.terminate()
                except OSError:
                    pass

    def close(self):
        with self.lock:
            self.closed = True
            if self.timer:
                self.timer.cancel()
                self.timer = None
            process = self.process
            if self.active:
                if self.cancel is not None:
                    self.cancel.set()
                if process is not None:
                    try:
                        process.terminate()
                    except OSError:
                        pass
                return  # The request thread reaps an active helper.
            self.process = None
        if process is not None:
            Thread(target=self._dispose, args=(process,), daemon=True).start()

"""Optional, complete talking-face footage. Never composite facial patches."""
from pathlib import Path
from zipfile import ZipFile, BadZipFile

import numpy as np

from ...paths import PROJECT_ROOT
from .speech_policy import SUSTAINED


class SpeechClips:
    def __init__(self, width, height, folder=None):
        self.width, self.height = width, height
        self.folder = Path(folder or PROJECT_ROOT/'assets/avatar/speech-emotions')
        self.cache = {}
        self.errors = {}

    def get(self, emotion):
        if emotion not in SUSTAINED | {'social-smile'}:
            return None
        if emotion not in self.cache:
            self.cache[emotion] = self._load(emotion)
        return self.cache[emotion]

    def _load(self, emotion):
        path = self.folder/(emotion+'.npz')
        try:
            if not path.exists():
                return None
            if path.stat().st_size > 32*1024*1024:
                raise ValueError('Clip demasiado grande')
            with ZipFile(path) as archive:
                if (set(archive.namelist()) != {'frames.npy', 'fps.npy'} or
                        len(archive.namelist()) != 2 or
                        sum(i.file_size for i in archive.infolist()) > 64*1024*1024):
                    raise ValueError('Archivo de clip inválido')
            with np.load(path, allow_pickle=False) as data:
                frames, fps = data['frames'], data['fps']
                if (frames.dtype != np.uint16 or frames.ndim != 3 or
                        not 2 <= len(frames) <= 480 or
                        frames.shape[1:] != (self.height, self.width) or
                        fps.shape != () or fps.dtype.kind not in 'ifu' or
                        not np.isfinite(fps) or not 6 <= float(fps) <= 60):
                    raise ValueError('Geometría o frecuencia de clip inválida')
                frames.setflags(write=False)
                return frames, float(fps)
        except (OSError, ValueError, TypeError, KeyError, BadZipFile, EOFError) as error:
            self.errors[emotion] = str(error)
            return None

    def frame(self, emotion, elapsed):
        clip = self.get(emotion)
        if clip is None:
            return None
        frames, fps = clip
        index = int(max(0., elapsed)*fps)
        if emotion == 'angry' and index >= len(frames):
            return None
        index %= len(frames)
        return index, frames[index]

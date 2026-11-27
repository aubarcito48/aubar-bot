"""Local face comparison. A match is an estimate, never proof of identity."""
from dataclasses import dataclass
import json
import math
from pathlib import Path
import uuid

import numpy as np

from ...paths import PROJECT_ROOT
from .assets import require_models

REGISTRY_PATH = PROJECT_ROOT / 'data' / 'vision' / 'people.json'


def unit_vector(value):
    vector = np.asarray(value, dtype=np.float32).reshape(-1)
    if vector.size != 128 or not np.isfinite(vector).all():
        raise ValueError('Descriptor facial inválido.')
    norm = float(np.linalg.norm(vector))
    if norm < 1e-8:
        raise ValueError('Descriptor facial vacío.')
    return vector / norm


class Registry:
    def __init__(self, path=REGISTRY_PATH):
        self.path = Path(path)
        self.people = []
        if self.path.exists():
            if self.path.stat().st_size > 5_000_000:
                raise ValueError('El registro facial excede el tamaño admitido.')
            try:
                data = json.loads(self.path.read_text(encoding='utf-8'))
                if data['version'] != 1 or not isinstance(data['people'], list) or len(data['people']) > 100:
                    raise ValueError()
                ids, names = set(), set()
                for item in data['people']:
                    identifier = str(uuid.UUID(item['id']))
                    name = self.valid_name(item['name'])
                    if identifier in ids or name.casefold() in names or not 1 <= len(item['samples']) <= 10:
                        raise ValueError()
                    ids.add(identifier); names.add(name.casefold())
                    self.people.append(dict(id=identifier, name=name,
                                            samples=[unit_vector(v).tolist() for v in item['samples']]))
            except (KeyError, TypeError, ValueError, OverflowError) as error:
                raise ValueError('El registro facial está dañado. No se iniciará la vigilancia.') from error

    @staticmethod
    def valid_name(name):
        if not isinstance(name, str):
            raise ValueError('Ingresá un nombre válido.')
        name = name.strip()
        if not 1 <= len(name) <= 60 or any(ord(c) < 32 for c in name):
            raise ValueError('El nombre debe tener entre 1 y 60 caracteres, sin controles.')
        return name

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.path.with_suffix('.tmp')
        try:
            temp.write_text(json.dumps(dict(version=1, people=self.people), ensure_ascii=False,
                                       allow_nan=False), encoding='utf-8')
            temp.replace(self.path)
        finally:
            temp.unlink(missing_ok=True)

    def add(self, name, vectors):
        name = self.valid_name(name)
        existing = next((p for p in self.people if p['name'].casefold() == name.casefold()), None)
        samples = [unit_vector(v).tolist() for v in vectors]
        if not samples or len(samples) + (len(existing['samples']) if existing else 0) > 10:
            raise ValueError('Usá entre 1 y 10 fotos por persona en total.')
        if existing:
            existing['samples'].extend(samples)
        else:
            if len(self.people) >= 100:
                raise ValueError('El registro admite hasta 100 personas.')
            self.people.append(dict(id=str(uuid.uuid4()), name=name, samples=samples))
        self.save()

    def remove(self, identifier):
        self.people = [p for p in self.people if p['id'] != identifier]
        self.save()

    def classify(self, vector, threshold=.45, margin=.05):
        if not self.people:
            return 'empty', 'Registro vacío'
        query = unit_vector(vector)
        scores = sorted(((max(float(query @ unit_vector(v)) for v in p['samples']), p['name'])
                         for p in self.people), reverse=True)
        best, name = scores[0]
        second = scores[1][0] if len(scores) > 1 else -1.0
        if best >= threshold and best - second >= margin:
            return 'known', name
        if best >= threshold - margin:
            return 'uncertain', 'Coincidencia ambigua'
        return 'unknown', 'Sin identificar'


@dataclass(frozen=True)
class Observation:
    box: tuple
    status: str
    label: str


class FaceEngine:
    def __init__(self):
        import cv2
        self.cv = cv2
        detector, recognizer = require_models()
        self.detector = cv2.FaceDetectorYN.create(str(detector), '', (640, 480), .9, .3, 1000)
        self.recognizer = cv2.FaceRecognizerSF.create(str(recognizer), '')

    def faces(self, frame):
        self.detector.setInputSize((frame.shape[1], frame.shape[0]))
        _, faces = self.detector.detect(frame)
        return [] if faces is None else faces

    def quality(self, frame, face):
        x, y, w, h = map(int, face[:4])
        height, width = frame.shape[:2]
        if min(w, h) < 60 or min(x, y) < 2 or x+w >= width-2 or y+h >= height-2:
            return 'Rostro pequeño o recortado'
        gray = self.cv.cvtColor(frame[y:y+h, x:x+w], self.cv.COLOR_BGR2GRAY)
        if not 30 <= float(gray.mean()) <= 230:
            return 'Iluminación insuficiente o excesiva'
        if self.cv.Laplacian(gray, self.cv.CV_64F).var() < 30:
            return 'Rostro desenfocado'
        if math.dist(face[4:6], face[6:8]) < 18:
            return 'Acercá el rostro y mirá hacia la cámara'
        return ''

    def feature(self, frame, face):
        return unit_vector(self.recognizer.feature(self.recognizer.alignCrop(frame, face)))

    def load_photo(self, path):
        path = Path(path)
        if path.stat().st_size > 10 * 1024 * 1024:
            raise ValueError('Cada foto debe ocupar como máximo 10 MB.')
        # Read dimensions before decoding the full raster; handle EXIF orientation.
        from PIL import Image, ImageOps
        with Image.open(path) as image:
            if image.width * image.height > 16_000_000:
                raise ValueError('Cada foto debe tener como máximo 16 megapíxeles.')
            image = ImageOps.exif_transpose(image).convert('RGB')
            image.thumbnail((1280, 1280))
            frame = self.cv.cvtColor(np.asarray(image), self.cv.COLOR_RGB2BGR)
        faces = self.faces(frame)
        if len(faces) != 1:
            raise ValueError('Cada foto debe mostrar exactamente un rostro visible.')
        reason = self.quality(frame, faces[0])
        if reason:
            raise ValueError(reason + '. Elegí otra foto.')
        return self.feature(frame, faces[0])

    def analyze(self, frame, registry, threshold=.45):
        result = []
        for face in self.faces(frame):
            reason = self.quality(frame, face)
            status, label = ('unusable', reason) if reason else registry.classify(self.feature(frame, face), threshold)
            result.append(Observation(tuple(map(int, face[:4])), status, label))
        return result

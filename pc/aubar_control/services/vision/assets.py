"""Pinned OpenCV Zoo model files; no download or network access on import."""
import hashlib
from ...paths import PROJECT_ROOT

MODEL_DIR = PROJECT_ROOT / 'models' / 'vision'
REVISION = '48b10fa505aeb51fbd127fc60a5c660040e823b7'
MODELS = (
    ('face_detection_yunet', 'face_detection_yunet_2023mar.onnx', 232589,
     '8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4'),
    ('face_recognition_sface', 'face_recognition_sface_2021dec.onnx', 38696353,
     '0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79'),
)


def valid_model(path, size, digest):
    return (path.is_file() and path.stat().st_size == size
            and hashlib.sha256(path.read_bytes()).hexdigest() == digest)


def require_models(directory=MODEL_DIR):
    paths = []
    for _, filename, size, digest in MODELS:
        path = directory / filename
        if not valid_model(path, size, digest):
            raise ValueError('Faltan modelos de visión o están dañados. Ejecutá tools/vision/prepare_vision.py.')
        paths.append(path)
    return paths

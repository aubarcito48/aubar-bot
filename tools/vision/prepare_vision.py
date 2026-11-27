"""Download pinned public models and license notices. Does not open the camera."""
from pathlib import Path
import sys
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from pc.aubar_control.services.vision.assets import MODEL_DIR, REVISION, MODELS, valid_model


def main():
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    for folder, filename, size, digest in MODELS:
        path = MODEL_DIR / filename
        if not valid_model(path, size, digest):
            url = f'https://media.githubusercontent.com/media/opencv/opencv_zoo/{REVISION}/models/{folder}/{filename}'
            temp = path.with_suffix('.download')
            try:
                with urllib.request.urlopen(url, timeout=60) as response, temp.open('wb') as output:
                    count = 0
                    while chunk := response.read(1024 * 1024):
                        count += len(chunk)
                        if count > size:
                            raise ValueError('La descarga excede el tamaño esperado.')
                        output.write(chunk)
                if not valid_model(temp, size, digest):
                    raise ValueError('La descarga no coincide con el SHA-256 esperado.')
                temp.replace(path)
            finally:
                temp.unlink(missing_ok=True)
        license_path = MODEL_DIR / (folder + '-LICENSE.txt')
        if not license_path.exists():
            url = f'https://raw.githubusercontent.com/opencv/opencv_zoo/{REVISION}/models/{folder}/LICENSE'
            with urllib.request.urlopen(url, timeout=30) as response:
                license_path.write_bytes(response.read(100000))
        print(f'Verificado: {filename}')
    print('Modelos listos. La cámara permanece apagada hasta que la actives en Aubar.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as error:
        print(f'No se pudo preparar la visión: {error}', file=sys.stderr)
        raise SystemExit(1)

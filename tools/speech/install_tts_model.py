"""Download verified Kokoro assets once; synthesis itself remains offline."""
from pathlib import Path
import sys
import urllib.request

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from pc.aubar_control.services.speech.tts_assets import ASSETS, BASE_URL, MODEL_DIR
from pc.aubar_control.services.asset_verification import verified_asset


def verified(path,size,digest):
    return verified_asset(path,size,digest)


def install(target=MODEL_DIR,opener=urllib.request.urlopen,assets=ASSETS):
    target.mkdir(parents=True,exist_ok=True)
    for name,size,digest in assets:
        path=target/name
        if verified(path,size,digest):
            continue
        partial=path.with_suffix(path.suffix+'.partial')
        print(f'Descargando voz local: {name} ({size//1_000_000} MB)',flush=True)
        try:
            total=0
            with opener(BASE_URL+name,timeout=30) as response,partial.open('wb') as output:
                while chunk:=response.read(1024*1024):
                    total+=len(chunk)
                    if total>size:
                        raise RuntimeError('El archivo de voz excede el tamano esperado.')
                    output.write(chunk)
            if not verified(partial,size,digest):
                raise RuntimeError('La descarga no coincide con el modelo de voz verificado.')
            partial.replace(path)
        finally:
            partial.unlink(missing_ok=True)
    print(f'Modelo Kokoro disponible: {target}',flush=True)


if __name__=='__main__':
    install()

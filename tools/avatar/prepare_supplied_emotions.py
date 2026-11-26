"""Deterministic full-frame selections from the supplied videos; originals intact.

Run with the authoring Python containing Pillow, NumPy and PyAV. No generation,
network, face patches or source audio. Export both firmware WebPs and desktop
RGB565 arrays. Frame zero is the reviewed closed-mouth rest for audio pauses.
"""
from pathlib import Path
import hashlib
import json

import av
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SOURCES = {
    'angry': ('tramo-06-enojo/videos/enojado.mp4', list(range(30, 119))),
    'social-smile': ('tramo-05-saludo/videos/gemini_generated_video_845898de.mp4',
                     [66, *range(38, 78)]),
}


def main():
    out = ROOT/'assets/avatar/speech-emotions'
    out.mkdir(exist_ok=True)
    report = {}
    for emotion, (relative, selected) in SOURCES.items():
        source = ROOT/'assets/avatar'/relative
        folder = out/emotion/'con-fondo'
        folder.mkdir(parents=True, exist_ok=True)
        # Only remove obsolete numbered exports in this generated directory.
        for old in folder.glob('*.webp'):
            if old.stem.isdigit() and int(old.stem) >= len(selected):
                old.unlink()
        images = {}
        with av.open(str(source)) as container:
            for i, frame in enumerate(container.decode(video=0)):
                if i in selected:
                    image = frame.to_image().resize((180, 320), Image.Resampling.LANCZOS)
                    image.thumbnail((172, 320), Image.Resampling.LANCZOS)
                    rgb = np.asarray(image)
                    top = (320-image.height)//2
                    images[i] = Image.fromarray(np.pad(rgb,
                        ((top, 320-image.height-top), (0, 0), (0, 0)), mode='edge'))
                if i >= max(selected):
                    break
        frames = []
        for index, original in enumerate(selected):
            image = images[original]
            image.save(folder/f'{index:03d}.webp', lossless=True)
            rgb = np.asarray(image, dtype=np.uint16)
            frames.append(((rgb[..., 0] >> 3) << 11) |
                          ((rgb[..., 1] >> 2) << 5) | (rgb[..., 2] >> 3))
        np.savez_compressed(out/(emotion+'.npz'), frames=np.stack(frames), fps=np.array(24.))
        report[emotion] = {'source': relative, 'sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                           'sourceFrames': selected, 'restIndex': 0, 'fps': 24, 'size': [172, 320]}
    (out/'supplied-selections.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('Prepared selected full-frame footage: '+', '.join(report))


if __name__ == '__main__':
    main()

"""Pack portraits with a shared palette and lossless keyframe/XOR zlib compression.

Explicit authoring operation. No network, image generation or source modifications.
Run again after moving the checkout: the assembly include uses an absolute path.
"""
from pathlib import Path
import argparse
import json
import zlib
import hashlib

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "assets/avatar/tramo-01-base-miradas"
DEST = ROOT / "firmware/KirbyPantalla"
WIDTH, HEIGHT = 172, 320
BACKGROUND = (13, 17, 23)


def screen(source, background='original'):
    from PIL import Image
    with Image.open(source) as image:
        frame = image.convert("RGBA")
        frame.thumbnail((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
    if background == 'original':
        import numpy as np
        pixels = np.asarray(frame.convert('RGB'))
        left, top = (WIDTH-frame.width)//2, (HEIGHT-frame.height)//2
        result = Image.fromarray(np.pad(pixels,
            ((top, HEIGHT-frame.height-top), (left, WIDTH-frame.width-left), (0, 0)), mode='edge'))
    else:
        result = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND)
        result.paste(frame, ((WIDTH-frame.width)//2, (HEIGHT-frame.height)//2), frame)
    return result


def write_assembly_paths():
    """Refresh checkout-specific paths without regenerating the asset bank."""
    asset_path = (DEST / "portrait_assets.dat").as_posix()
    digest = hashlib.sha256((DEST/'portrait_assets.dat').read_bytes()).hexdigest()
    (DEST / "portrait_asset_path.h").write_text(
        '// Generated local assembly path. Regenerate after moving the checkout.\n'
        f'#define AUBAR_PORTRAIT_DATA_FILE "{asset_path}"\n', encoding="utf-8")
    (DEST / "portrait_assets.S").write_text(
        f'// Asset content SHA256: {digest}\n'
        '#include "portrait_asset_path.h"\n.section .rodata.aubarPortraitData,"a"\n'
        '.balign 4\n.global aubarPortraitData\naubarPortraitData:\n'
        '.incbin AUBAR_PORTRAIT_DATA_FILE\n'
        '.size aubarPortraitData, .-aubarPortraitData\n', encoding="utf-8")


def main(background='original', colors=None):
    from PIL import Image, ImageDraw
    import numpy as np
    color_count = colors or (160 if background == 'original' else 256)
    groups = [
        ("Vertical", [SOURCE / "frames-preparados/vertical/sin-fondo" / f"{i:03d}.webp" for i in range(240)]),
        ("Horizontal", [SOURCE / "frames-preparados/horizontal/sin-fondo" / f"{i:03d}.webp" for i in range(240)]),
        ("Stills", [SOURCE / "animaciones-sin-fondo/formato webp" / f"{n}-Photoroom.webp"
                    for n in ["frente", "mira-pc", "pensando", "dormido", "boca-semi-abierta", "boca-abierta"]]),
        ("Speech", [ROOT / "assets/avatar/tramo-04-hablar/frames-preparados/hablar/sin-fondo" / f"{i:03d}.webp" for i in range(36,216)]),
        ("Emotions", [ROOT / "assets/avatar/tramo-02-emociones/frames-preparados/emociones/sin-fondo" / f"{i:03d}.webp" for i in range(240)]),
        ("Gestures", [ROOT / "assets/avatar/tramo-03-gestos-restantes/frames-preparados/gestos/sin-fondo" / f"{i:03d}.webp" for i in range(240)]),
    ]
    if background == 'original':
        groups = [(name, [Path(str(path).replace('/sin-fondo/', '/con-fondo/').replace('\\sin-fondo\\', '\\con-fondo\\'))
                          if name != 'Stills' else SOURCE/'animaciones-original/formato webp'/path.name.replace('-Photoroom', '')
                          for path in paths]) for name, paths in groups]
        for name, emotion in (('AngrySpeech', 'angry'), ('SocialSpeech', 'social-smile')):
            paths = sorted((ROOT/'assets/avatar/speech-emotions'/emotion/'con-fondo').glob('*.webp'))
            if not paths:
                raise ValueError('Prepare supplied emotions before packing: '+emotion)
            groups.append((name, paths))
    # A single palette prevents independent quantizers from changing skin colors
    # between adjacent frames. No dithering: avoid temporal speckles at LCD size.
    samples = [screen(p, background).resize((86, 160)) for _, paths in groups
               for i, p in enumerate(paths) if len(paths) < 24 or i % 12 == 0]
    palette_sample = Image.new("RGB", (86 * len(samples), 160))
    for i, sample in enumerate(samples):
        palette_sample.paste(sample, (86*i, 0))
    palette = palette_sample.quantize(colors=color_count, method=Image.Quantize.MEDIANCUT)
    rgb_palette = palette.getpalette()
    rgb_palette += [0] * (768-len(rgb_palette))
    colors = [((rgb_palette[i] >> 3) << 11) | ((rgb_palette[i+1] >> 2) << 5)
              | (rgb_palette[i+2] >> 3) for i in range(0, 768, 3)]
    offsets, lengths, records, previews, deltas = [], [], [], [], []
    reverse_offsets, reverse_lengths = [], []
    blob = bytearray()
    bases = {}
    for name, paths in groups:
        bases[name] = len(offsets)
        previous = None
        for i, path in enumerate(paths):
            image = screen(path, background)
            indexed = image.quantize(palette=palette, dither=Image.Dither.NONE)
            raw = indexed.tobytes()
            compressed = zlib.compress(raw, level=9)
            assert zlib.decompress(compressed) == raw
            use_delta = False
            packed = None
            # Exact XOR deltas with a keyframe every 12 frames bound seek work.
            if previous is not None:
                difference=np.bitwise_xor(np.frombuffer(raw,dtype=np.uint8),
                    np.frombuffer(previous,dtype=np.uint8)).tobytes()
                packed=zlib.compress(difference,level=9)
                if i % 12 and len(packed)<len(compressed):
                    restored=np.bitwise_xor(np.frombuffer(zlib.decompress(packed),dtype=np.uint8),
                        np.frombuffer(previous,dtype=np.uint8)).tobytes()
                    assert restored==raw
                    compressed=packed; use_delta=True
            deltas.append(int(use_delta))
            previous=raw
            offsets.append(len(blob)); lengths.append(len(compressed))
            blob.extend(compressed)
            # Keep the inverse step at full keyframes too: reverse playback
            # must not rebuild an entire chain every half second.
            # Only these native tracks run backwards. Other groups can use
            # bounded keyframe seeks without storing unused inverse payloads.
            if packed is not None and not use_delta and name in ('Vertical', 'Speech', 'Gestures'):
                reverse_offsets.append(len(blob)); reverse_lengths.append(len(packed))
                blob.extend(packed)
            else:
                reverse_offsets.append(0); reverse_lengths.append(0)
            records.append({"id": len(offsets)-1, "source": path.relative_to(ROOT).as_posix()})
            show_preview = (
                name in ("Vertical", "Horizontal") and i in (0,42,72,126,156,198,222)
                or name == "Stills"
                or name == "Emotions" and i in (40,88,112,160,192,222)
                or name == "Gestures" and i in (44,88,120,150,190,220))
            if show_preview:
                previews.append((f"{name} {i}", indexed.convert("RGB")))
        print(f"{name}: {len(paths)} frames", flush=True)
    if len(blob) > 11_900_000:
        raise ValueError(f"Asset bank exceeds the reserved 12 MiB application budget: {len(blob)}")
    (DEST / "portrait_assets.dat").write_bytes(blob)
    header = ["#pragma once", "#include <stdint.h>",
              "// Generated by tools/avatar/generate_portrait_firmware.py; original sources stay intact.",
              f"constexpr uint16_t PORTRAIT_WIDTH={WIDTH}, PORTRAIT_HEIGHT={HEIGHT};",
              f"constexpr uint16_t PORTRAIT_FRAME_COUNT={len(offsets)};",
              "constexpr uint32_t PORTRAIT_PIXELS=PORTRAIT_WIDTH*PORTRAIT_HEIGHT;",
              "constexpr uint16_t PORTRAIT_BACKGROUND=0x0882;",
              f"constexpr uint8_t PORTRAIT_OPAQUE={int(background == 'original')};",
              'extern "C" const uint8_t aubarPortraitData[];']
    for name, base in bases.items():
        header.append(f"constexpr uint16_t PORTRAIT_{name.upper()}={base};")
    header.append('constexpr uint16_t PORTRAIT_SPEECH_COUNT=180;')
    for name, paths in groups:
        if name in ('AngrySpeech', 'SocialSpeech'):
            header.append(f'constexpr uint16_t PORTRAIT_{name.upper()}_COUNT={len(paths)};')
    header.append('constexpr uint8_t PORTRAIT_DELTA[] = {' + ','.join(map(str,deltas)) + '};')
    header.append('constexpr uint32_t PORTRAIT_REVERSE_OFFSETS[] = {' + ','.join(map(str,reverse_offsets)) + '};')
    header.append('constexpr uint32_t PORTRAIT_REVERSE_LENGTHS[] = {' + ','.join(map(str,reverse_lengths)) + '};')
    header += ["constexpr uint16_t PORTRAIT_PALETTE[] = {" + ",".join(f"0x{x:04x}" for x in colors) + "};",
               "constexpr uint32_t PORTRAIT_OFFSETS[] = {" + ",".join(map(str, offsets)) + "};",
               "constexpr uint32_t PORTRAIT_LENGTHS[] = {" + ",".join(map(str, lengths)) + "};"]
    (DEST / "src/portrait/portrait_assets.h").write_text("\n".join(header)+"\n", encoding="utf-8")
    write_assembly_paths()
    review = SOURCE / "frames-preparados/firmware"
    review.mkdir(exist_ok=True)
    sheet = Image.new("RGB", (WIDTH*5, (HEIGHT+24)*((len(previews)+4)//5)), "#243448")
    for i, (name, image) in enumerate(previews):
        x, y = i%5*WIDTH, i//5*(HEIGHT+24)
        sheet.paste(image, (x,y))
        ImageDraw.Draw(sheet).text((x+4,y+HEIGHT+3), name, fill="white")
    sheet.save(review / "lcd-172x320.jpg", quality=92)
    (review / "asset-map.json").write_text(json.dumps({"assetBytes":len(blob),
        "paletteColors":color_count, "width":WIDTH,"height":HEIGHT,
        "background":background, "frames":records}, indent=2)+"\n",encoding="utf-8")
    print(f"Packed {len(offsets)} frames into {len(blob):,} bytes; LCD preview: {review}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--refresh-path', action='store_true',
                        help='Refresh the local assembly path; keep the supplied bank unchanged')
    parser.add_argument('--background', choices=('original', 'transparent'), default='original',
                        help='Keep original backgrounds (default), or pack the existing cutouts')
    parser.add_argument('--colors', type=int, choices=range(64, 257), metavar='64..256',
                        help='Palette size; defaults to 160 with original backgrounds, 256 with cutouts')
    args = parser.parse_args()
    if args.refresh_path:
        if not (DEST / 'portrait_assets.dat').is_file():
            parser.error('portrait_assets.dat is missing; prepare and pack the source frames first')
        write_assembly_paths()
        print('Local asset path refreshed; firmware bank unchanged.')
    else:
        main(args.background, args.colors)

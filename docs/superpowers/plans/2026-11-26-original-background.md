# Restore original image backgrounds

User selected the original background instead of further cutout work.
Use existing con-fondo video frames and original WebP stills. Preserve frame IDs,
source selection, dimensions and timing. Fill any letterbox margin with the
original edge pixels. Mark the new bank opaque so desktop color-keying cannot
punch holes in the original image. Retain a transparent export option.

- [x] Update reproducible authoring inputs and opaque-bank metadata.
- [x] Regenerate all 1146 frames; respect the firmware bank memory limit.
- [x] Verify frame decoding, desktop opacity and speech regressions.
- [x] Export a preview and document how to load the image bank.

Existing firmware on the connected ESP32 is not changed by regenerating files.

Validation: decoded all 1146 packed frames. Shared 192-color palette; bank size
11,305,866 bytes (limit 11,900,000). Original frame IDs, groups and speech
selection were preserved. Desktop uses PORTRAIT_OPAQUE=1 to retain dark pixels
that happen to match the previous transparency color key. All 68 speech/render
regressions passed. Reviewed generated LCD contact sheet and desktop RGBA export.
The original cutout bank/header are backed up under tmp/background-original-backup.

ESP32 compile passed: 11,665,141 / 12,582,912 bytes (92%), RAM 23,564 bytes.
Firmware artifacts: build/original-background-output. No upload performed; the
connected device retains its installed comparison version.

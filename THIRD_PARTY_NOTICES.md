# Desktop dependencies

The desktop interface uses PySide6 (Qt for Python), Community Edition.
PySide6 and its Qt modules are distributed under their applicable LGPL/GPL
licenses. A commercial edition is also available from Qt.

- [Qt for Python licensing](https://doc.qt.io/qtforpython-6/commercial/index.html)
- [Qt licensing information](https://www.qt.io/licensing/)

Keep the license notices distributed with PySide6/Qt when packaging the desktop
application. Verify the licenses of the modules included in a release. This file
does not replace the upstream license texts or grant a license to Aubar itself.

The existing voice models, encoder and avatar resources retain their own notices.

## Portfolio fonts

Fraunces, Geist and JetBrains Mono are bundled in `assets/desktop/` under the
SIL Open Font License 1.1. Their full license and copyright notices accompany each
family. The portfolio's Latin WOFF2 files were converted to TTF for Qt loading;
no font download is performed at runtime. The Aubar logo is the project's own
artwork supplied by Nahuel through his portfolio.

## Optional local vision

OpenCV Python headless is used for image processing, YuNet detection and SFace
comparison. OpenCV is distributed under Apache-2.0; retain its package notices.
The model installer pins OpenCV Zoo revision
`48b10fa505aeb51fbd127fc60a5c660040e823b7` and verifies each ONNX SHA-256.
It downloads each model's upstream license beside the local weights:

- [YuNet: MIT](https://github.com/opencv/opencv_zoo/tree/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_detection_yunet).
- [SFace: Apache-2.0 as distributed by OpenCV Zoo](https://github.com/opencv/opencv_zoo/tree/48b10fa505aeb51fbd127fc60a5c660040e823b7/models/face_recognition_sface).

Weights are downloaded to the ignored `models/vision/` directory. Registration
descriptors and names stay in ignored `data/vision/`; do not redistribute personal
registration data with application packages.

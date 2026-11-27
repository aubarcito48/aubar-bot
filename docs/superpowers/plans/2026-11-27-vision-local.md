# Visión local y alertas de Aubar

Fecha: 27 de noviembre de 2026. Alcance acordado: registrar personas mediante fotos locales, comparar rostros de la cámara y avisar en pantalla, con sonido en la PC y LED rojo del ESP32. Cada avance se confirma y se sube por separado.

## Diseño

Python y OpenCV, YuNet para detectar rostros y SFace para comparar descriptores. Inferencia local en CPU; no enviar fotos a Groq. Modelos descargables de OpenCV Zoo, fijados por revisión y SHA-256. Cámara desactivada al iniciar; inicio y parada explícitos. La UI Qt no debe bloquearse durante captura, importación ni inferencia.

Registro local con nombre y una o varias fotos por persona; exigir exactamente un rostro de calidad aceptable por foto. Guardar sólo descriptores y nombres en `data/vision/`, ignorado por Git; las fotos originales permanecen donde el usuario las seleccionó. Permitir eliminar registros. No registrar automáticamente personas desde la cámara ni desde los recursos del avatar.

Estados: coincidencia registrada, sin identificar, rostro no evaluable y registro vacío. Comparación por similitud coseno con umbral inicial 0,45 y margen mínimo de 0,05 respecto de otra identidad. Son valores iniciales configurables, no garantías de identidad ni porcentajes de confianza. Calidad: rostro de al menos 60 px, sin recorte en bordes, brillo y nitidez suficientes.

Alertar únicamente con el modo de vigilancia activado, un registro no vacío y un rostro evaluable sin coincidencia sostenido durante 2 segundos y al menos 5 observaciones. Asociar observaciones espacialmente para no sumar rostros distintos; interrumpir continuidad ante pérdida o cambio de estado. Pausa global de 30 segundos entre avisos. No identificar una cara oculta ni declarar que una persona es intrusa o peligrosa. Una foto frente a la cámara puede engañar al sistema: no hay prueba de vida.

La señal roja usa GPIO38 y el RGB incorporado, con orden USB opcional `ALERT red/off`. Una orden roja enciende durante 5 segundos; el firmware apaga automáticamente por tiempo aunque se desconecte la PC. No modificar expresiones ni los ciclos de habla. Firmware anterior puede rechazar la extensión sin impedir el aviso de PC. Las operaciones USB comparten el worker serie existente.

Fuera de esta versión: detección de cuerpos sin rostro, fuego/humo, violencia, anomalías generales, comportamiento del perro, gestos de escritorio y notificaciones remotas. La cámara no constituye una alarma certificada. Mostrar un fallo de cámara como fallo, nunca como ausencia confirmada de personas.

## Avances y comprobaciones

- [x] 1. Documentar diseño y separar datos privados de archivos versionados.
- [ ] 2. Instalar dependencia opcional y preparar modelos con integridad y avisos de licencia.
- [ ] 3. Implementar registro, calidad, comparación y política temporal; probar rechazos, ambigüedad y pausa de alertas.
- [ ] 4. Integrar captura en un worker con cola acotada, vista previa, registro y señal de PC; probar cierre y errores.
- [ ] 5. Añadir extensión USB y LED con apagado autónomo; compilar y probar protocolo y compatibilidad.
- [ ] 6. Documentar uso, ejecutar regresiones y verificar integración. La precisión con las fotos reales y el encaje del LED en la carcasa requieren prueba con Nahuel.

## Archivos previstos

- `pc/requirements-vision.txt` y `tools/vision/prepare_vision.py`: instalación optativa y modelos.
- `pc/aubar_control/services/vision/`: registro, motor facial, política de alertas y captura.
- `pc/aubar_control/ui/desktop/vision.py`: panel de cámara Qt.
- `pc/aubar_control/ui/desktop/window.py`: acceso y ciclo de vida del panel.
- `pc/aubar_control/device/session.py`, `services/desktop/runtime.py`: orden de alerta en el worker serie.
- `firmware/KirbyPantalla/src/usb/` y `src/alerts/`: parser y luz sin bloqueo.
- `pc/tests/test_vision*.py` y pruebas de firmware: casos deterministas con datos sintéticos, sin fotos personales.

## Referencias

- [Tutorial de detección y comparación facial de OpenCV](https://docs.opencv.org/4.x/d0/dd4/tutorial_dnn_face.html).
- [YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet), MIT.
- [SFace](https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface), Apache-2.0 según los avisos distribuidos por OpenCV Zoo.
- [Placa Waveshare y LED RGB en GPIO38](https://docs.waveshare.com/ESP32-S3-LCD-1.47B#rgb-led).

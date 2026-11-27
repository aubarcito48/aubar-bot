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
- [x] 2. Instalar dependencia opcional y preparar modelos con integridad y avisos de licencia.
- [x] 3. Implementar registro, calidad, comparación y política temporal; probar rechazos, ambigüedad y pausa de alertas.
- [x] 4. Integrar captura en un worker con cola acotada, vista previa, registro y señal de PC; probar cierre y errores.
- [x] 5. Añadir extensión USB y LED con apagado autónomo; compilar y probar protocolo y compatibilidad.
- [x] 6. Documentar uso, ejecutar regresiones y verificar integración. La precisión con las fotos reales y el encaje del LED en la carcasa requieren prueba con Nahuel.

## Verificación de esta entrega

105 pruebas de Python aprobadas, incluyendo comparación con descriptores sintéticos, registro, política temporal, ciclo de captura, panel Qt y compatibilidad USB. `firmware/tests/vision_alert.cpp` compilado con MSVC C++17 y ejecutado: parser, ACK, expiración de cinco segundos, desborde de contador y convivencia con habla aprobados. Panel revisado visualmente en Windows sin iniciar captura por defecto.

Firmware compilado con Arduino ESP32 3.3.8: 11.888.181 bytes de programa (94 %), 23.588 bytes de variables globales. Cargado en el ESP32-S3 de COM3, hash de escritura verificado. La placa confirmó `ALERT red` y `ALERT off`. Con expresión neutral y habla activa, la secuencia de cuadros fue 498, 509, 520 y 531 mientras la señal roja estaba solicitada; cero errores de decodificación. Se apagaron habla y señal y se cerró el puerto al terminar. La apariencia física del color sigue sujeta a observación del usuario.

Cámara real índice 0: doce fotogramas recibidos a 640 × 480, con un rostro detectado en cada uno. No se guardaron imágenes ni se registraron identidades durante la prueba; la cámara fue liberada. Falta la calibración con fotos registradas y personas no registradas en el entorno real. Estas pruebas no certifican precisión facial ni detección de peligros.

## Archivos previstos

- `pc/requirements-vision.txt` y `tools/vision/prepare_vision.py`: instalación optativa y modelos.
- `pc/aubar_control/services/vision/`: registro, motor facial, política de alertas y captura.
- `pc/aubar_control/ui/desktop/vision.py`: panel de cámara Qt.
- `pc/aubar_control/ui/desktop/window.py`: acceso y ciclo de vida del panel.
- `pc/aubar_control/device/session.py`, `services/desktop/runtime.py`: orden de alerta en el worker serie.
- `firmware/KirbyPantalla/src/usb/` y `src/alerts/`: parser y luz sin bloqueo.
- `pc/tests/test_vision*.py` y pruebas de firmware: casos deterministas con datos sintéticos, sin fotos personales.

## Referencias

Ampliación posterior solicitada por Nahuel: señal verde para coincidencias registradas sostenidas. Conserva dos segundos y cinco observaciones, exige continuidad de identidad y suprime verde ante cualquier rostro observado sin identificar, ambiguo o no evaluable. Señales de cinco segundos con prioridad roja en firmware. Pruebas ampliadas: 112 casos de Python aprobados y prueba C++17 de canales RGB, expiración y prioridad ejecutada. Los ensayos manuales siguen separados de las detecciones reales.

- [Tutorial de detección y comparación facial de OpenCV](https://docs.opencv.org/4.x/d0/dd4/tutorial_dnn_face.html).
- [YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet), MIT.
- [SFace](https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface), Apache-2.0 según los avisos distribuidos por OpenCV Zoo.
- [Placa Waveshare y LED RGB en GPIO38](https://docs.waveshare.com/ESP32-S3-LCD-1.47B#rgb-led).

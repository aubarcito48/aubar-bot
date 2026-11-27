# Cámara y reconocimiento facial local

Primera versión de prueba de Aubar Bot para comparar rostros visibles con un registro que el usuario prepara mediante fotos. Se ejecuta en la PC con Python, OpenCV, YuNet y SFace. La placa ESP32 muestra el avatar y, con el firmware actualizado, señales rojas y verdes.

## Iniciar

Desde la raíz de Aubar Bot, en PowerShell:

```powershell
.\tools\start_control.ps1 -Vision
```

La opción `-Vision` instala las dependencias opcionales y prepara los modelos si faltan. No inicia la captura. Si el entorno de Aubar ya está instalado, también se pueden preparar por separado:

```powershell
.\.venv\Scripts\python.exe -m pip install -r pc/requirements-vision.txt
.\.venv\Scripts\python.exe tools/vision/prepare_vision.py
.\.venv\Scripts\python.exe -m pc.aubar_control
```

La función está integrada en el panel Qt predeterminado, no en el panel antiguo `--legacy`.

## Registrar y probar

1. Abrir **Cámara** desde la barra superior o **Cámara y personas registradas** en Conexiones.
2. Escribir un nombre y pulsar **Agregar fotos**, incluso si la vista previa está activa. Al confirmar las fotos, Aubar detiene la cámara y espera a que se libere antes de guardar el registro. Elegir fotos autorizadas de esa misma persona, con exactamente un rostro visible por imagen. Se admite un máximo de diez fotos por persona, de hasta 10 MB y 16 megapíxeles cada una.
3. Usar fotos nítidas con buena iluminación y pequeñas variaciones de pose. Las fotos que no superan la revisión se rechazan; si falla una del lote, ese lote no se guarda. Agregar más fotos con el mismo nombre amplía el registro existente.
4. Pulsar **Iniciar cámara**. El índice inicial es `0`; probar otro si hay más de una cámara. Si otra aplicación está usándola o Windows deniega acceso, se mostrará el error.
5. Comprobar las etiquetas de coincidencia antes de habilitar avisos. El cuadro verde significa similitud con un registro, no identidad confirmada. Rojo significa sin identificar; amarillo, rostro no evaluable o coincidencia ambigua.
6. Activar **Activar señales** para recibir rojo cuando se sostenga una detección sin identificar y verde ante una coincidencia sostenida con una persona registrada. Con el registro vacío no se puede activar la vigilancia.
7. En el mismo panel, elegir el puerto del ESP32 y pulsar **Conectar ESP32**; se prioriza el dispositivo USB identificado como ESP32 frente a COM1. El estado de conexión aparece debajo. Usar **Probar aviso y LED rojo** para comprobar la ruta de señal sin simular una intrusión. Requiere sonido de sistema habilitado; la señal roja requiere ESP32 conectado y firmware compatible. El botón de prueba no necesita fotos registradas ni vigilancia activada.
8. Pulsar **Detener cámara** para liberar el dispositivo. Cerrar el panel solicita la parada; cerrar Aubar también detiene la captura. Durante la parada no se inicia otra sesión de cámara.

Para eliminar una persona, seleccionar su entrada y pulsar **Eliminar registro**. Si la cámara está activa se detiene automáticamente. Después de agregar o eliminar registros, pulsar **Iniciar cámara** para usar la lista actualizada.

**Probar LED verde** permite comprobar la señal positiva sin cámara ni registro. Es una prueba manual, no una verificación de identidad. Si hay un rojo activo se conserva hasta su expiración; para probar verde, esperar esos cinco segundos o detener la señal desde el protocolo.

## Señales y reglas

- El aviso requiere un rostro evaluable sin coincidencia, al menos cinco observaciones y dos segundos de continuidad espacial. Un hueco de más de 0,8 segundos interrumpe la secuencia; un equipo lento puede no llegar a emitir la alerta.
- Hay una pausa global de treinta segundos entre avisos. Una persona que continúa sin identificar puede volver a generar un aviso tras esa pausa.
- Se agrega un mensaje al panel de cámara y a la conversación, y se reproduce el sonido de sistema de la PC. No se envían mensajes remotos.
- Si el ESP32 está conectado, se encola `ALERT red` en el mismo worker USB que usa Aubar. El firmware confirma la orden lógica y enciende el WS2812B RGB de GPIO38 con brillo moderado durante cinco segundos. El apagado ocurre en la placa, incluso si se desconecta USB después de recibir la orden.
- La señal no modifica expresiones, miradas ni el ciclo de habla. El firmware anterior puede rechazar la extensión; la PC informa que hace falta actualizarlo y conserva sus propios avisos.
- El verde indica una coincidencia sostenida con un registro: exige al menos cinco observaciones y dos segundos de continuidad de la misma identidad. Tiene su propia pausa global de treinta segundos entre señales y no reproduce sonido de alarma.
- Si aparece otro rostro sin identificar, ambiguo o no evaluable en la misma imagen, no se genera verde. La ausencia de rostros tampoco genera verde. Estas reglas sólo consideran las caras observadas; no certifican la seguridad del lugar.
- Tanto verde como rojo se apagan automáticamente a los cinco segundos. El rojo reemplaza inmediatamente al verde; el verde no reemplaza un rojo activo ni se reenvía automáticamente después. La placa responde `OK ALERT HELD red` si conserva el rojo.
- El controlador fija explícitamente el orden de canales **RGB** del LED de esta placa. El orden GRB predeterminado de Arduino ESP32-S3 producía verde al pedir rojo, según la prueba física del usuario. La confirmación USB valida la recepción de la orden; el color se comprueba observando la placa.
- La ausencia de rostros no confirma una habitación vacía: una persona de espaldas o fuera de cuadro puede no detectarse. Esta primera versión no incluye un detector de cuerpos completos.

El umbral inicial de similitud coseno es `0,45`, con margen de `0,05` entre identidades. Se puede ajustar con la cámara detenida. El valor no representa un porcentaje de confianza. La calibración con personas conocidas y no registradas debe hacerse en el lugar real; una coincidencia incorrecta puede ocultar una presencia y una falta de coincidencia puede generar un aviso innecesario.

## Datos locales

- `models/vision/`: modelos públicos con revisión fijada, SHA-256 y licencias descargadas.
- `data/vision/people.json`: nombres y descriptores faciales, sin cifrado; son datos personales que deben protegerse. El directorio está ignorado por Git.
- Las fotos seleccionadas no se copian al proyecto. No se registra automáticamente a nadie desde la cámara ni desde los recursos del avatar.
- No se guarda video ni se mandan imágenes a Groq u otros servidores. La descarga inicial de los modelos sí requiere internet.
- El historial de avisos permanece en memoria durante la sesión. Un registro dañado impide iniciar la vigilancia en lugar de tratarlo como vacío.

## Límites

Puede fallar con cambios de iluminación, desenfoque, oclusiones, movimiento, rostros parecidos o fotos de registro insuficientes. No tiene prueba de vida: una imagen mostrada frente a la cámara puede engañar la comparación. No usar como control de acceso ni como única alarma de seguridad.

**Sin identificar no significa intruso ni peligro.** No se infieren intenciones, delitos, violencia, fuego, humo ni comportamiento del perro. Esas ideas quedan para módulos futuros con evaluación y pruebas propias.

## Firmware y verificación

Compilar y cargar según las instrucciones del [README](../readme.md#preparar-una-placa-nueva). El comando opcional admite `ALERT red`, `ALERT green` y `ALERT off`; `PING` conserva la versión 4 por compatibilidad. Una placa con la extensión antigua puede admitir rojo pero rechazar verde; Aubar informa que requiere actualizarla sin cortar la conexión.

Pruebas de Python (con las dependencias de visión instaladas y modelos preparados):

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s pc/tests -v
```

`firmware/tests/vision_alert.cpp` verifica el parser real, los mensajes de respuesta, la expiración y el desborde de `millis`, además de que la señal no cambie la pose ni cancele el habla. Compilarlo y ejecutarlo con un compilador C++17 del sistema, agregando `firmware/tests/stubs` al directorio de includes. El stub registra la llamada real del controlador para verificar GPIO38, orden RGB, canal rojo y apagado; no sustituye la comprobación física del color.

Las pruebas sintéticas de descriptores y los chequeos de cámara no certifican precisión biométrica. La evaluación de coincidencias con el registro real y de los avisos audibles requiere la prueba del usuario.

## Referencias

- [Detección y reconocimiento facial con OpenCV](https://docs.opencv.org/4.x/d0/dd4/tutorial_dnn_face.html).
- [YuNet y SFace en OpenCV Zoo](https://github.com/opencv/opencv_zoo).
- [LED y recursos de Waveshare](https://docs.waveshare.com/ESP32-S3-LCD-1.47B).
- [Licencias de terceros](../THIRD_PARTY_NOTICES.md).

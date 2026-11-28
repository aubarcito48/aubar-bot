# Revisión de cuadros de transición existentes

Revisión local del 28/11/2026. No modifica el reproductor ni regenera imágenes.

El video original `assets/avatar/tramo-04-hablar/videos/botbar-hablando.mp4`
tiene 240 cuadros preparados consecutivos a 24 FPS en
`frames-preparados/hablar/con-fondo/000.webp` a `239.webp`.
`tools/avatar/generate_portrait_firmware.py` incluye solamente 36–215 en
PORTRAIT_SPEECH. Por tanto, hay 60 cuadros originales de habla fuera del banco:

| Tramo | Cuadros de origen | Duración | Observación visual |
| --- | --- | --- | --- |
| Entrada | 0–35 | 1,50 s | Preparación, parpadeo y comienzo del movimiento de habla |
| Salida | 216–239 | 1,00 s | Cierre de boca, expresión tranquila y parpadeo |

Los cuadros se inspeccionaron en una hoja de contacto del material preparado.
La salida es candidata a un retorno natural; no se debe reproducir la entrada
completa antes de cada respuesta porque añadiría 1,5 s de espera. Debe coordinarse
con el comienzo real del audio y con el cuadro de entrada elegido por el plan.
El final de una respuesta tampoco debe saltar directamente al cuadro 216 si
el movimiento de habla se encontraba en otra fase.

En una distancia diagnóstica de diferencia RGB media (mitad imagen completa,
mitad región de cabeza), la mediana entre cuadros contiguos es 1,087 sobre 255;
el empalme actual 215→36 da 11,516. Esto señala una discontinuidad por revisar,
no una medida de calidad perceptual ni una prueba de que el banco completo
forme un bucle perfecto. El primer y último cuadro tampoco coinciden
exactamente con la imagen fija de frente.

Vista previa local: `tmp/continuity-source-audit/transiciones-encontradas.mp4`.
Incluye entrada original 0–60, salida 200–239 y el empalme del bucle actual.
La hoja `speech-native-frames.jpg` y `report.json` conservan las referencias.
No se generaron cuadros sintéticos, no se modificaron originales y no se
cambió el firmware. Las transiciones expresivas de otros videos necesitan
selección y revisión propias; este hallazgo verifica específicamente el habla.

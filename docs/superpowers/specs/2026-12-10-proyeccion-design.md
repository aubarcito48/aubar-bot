# Proyección de Aubar Desktop

Actualización aprobada por el usuario: conservar el fondo original del retrato,
con esquinas redondeadas como en Inicio y negro alrededor. Se retira la extracción
de fondo descrita en el diseño inicial de abajo; encuadre, espejo y audio continúan.

Diseño aprobado en conversación el 10/12/2026. El usuario pidió implementarlo,
verificarlo y organizarlo en dos commits con push.

Objetivo: mostrar Aubar centrado sobre negro puro en pantalla completa para
preparar una proyección por reflejo. La ventana comparte los cuadros, voz y
escucha del escritorio; abrirla no activa el micrófono. Escape cierra únicamente
la proyección. No se modifica el firmware.

## Enfoques

- Cambiar toda la ventana: sencillo, pero impide mantener el panel de control en la PC.
- Ventana independiente (elegida): permite proyectar mientras se opera el escritorio.
- Reproductor separado: duplicaría el estado de voz y animación; se descarta.

La implementación conserva proporciones, pinta negro antes de cada cuadro y
elimina el fondo claro conectado a los bordes para los materiales actuales.
Esta extracción determinista puede necesitar ajustes con otras tomas; no es
segmentación semántica. El escritorio conserva sus imágenes originales.

Segundo commit: sección Proyección con selección de pantalla, tamaño 20–100 %,
desplazamiento horizontal/vertical, espejo y restauración del centrado.
Los controles permanecen en el escritorio, fuera de la salida proyectada.
La configuración se conserva mediante QSettings.

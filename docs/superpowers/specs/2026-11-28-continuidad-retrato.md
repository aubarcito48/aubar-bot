# Continuidad del retrato de Aubar

Estado: primera etapa implementada tras la confirmación de Nahuel: espera animada,
enlaces suaves y recorridos nativos para miradas cercanas. Los puentes entre tomas
distintas siguen pendientes; una mezcla puede mostrar doble contorno.

Objetivo: que reposo, gestos y habla se perciban como un mismo personaje en
movimiento, tomando como referencia IsaBot en la app del clima.

## Evidencia

- IsaMotion conserva posición y velocidad cuando cambia el destino. No reinicia
  la secuencia con cada solicitud (`clima/app-clima/.../isa-motion.ts`).
- IsaPortrait interpola cuadros vecinos, conserva el último cuadro disponible
  y avanza hacia un cierre de boca antes de completar la salida del habla
  (`clima/app-clima/.../isa-portrait.ts`).
- PortraitPlayer reinicia relojes al cambiar de escena y al comenzar el habla;
  mezcla una imagen anterior fija con la nueva secuencia durante 220 ms.
- El plan de habla usa 180 cuadros y admite el salto del último al primero.
  Su continuidad numérica no demuestra que ambas poses encajen visualmente.

## Propuesta recomendada

1. Mantener identidad, encuadre y archivos originales de Aubar.
2. Evitar reiniciar el mismo gesto o secuencia ante eventos repetidos.
3. Conservar la fase visual mientras cambia el estado solicitado; seleccionar
   entradas, salidas y empalmes compatibles del material de Aubar.
4. Al terminar el audio, completar una salida corta hacia una boca cerrada y
   suavizar el retorno al reposo desde la imagen que realmente estaba visible.
5. Interpolar únicamente cuadros nativos contiguos donde ayude; no disolver
   poses lejanas como sustituto de un movimiento inexistente.
6. Revisar los bucles de habla y clips expresivos. Si falta un puente real,
   documentarlo y preparar tomas nuevas como una segunda etapa.

## Validación

Comparar videos antes/después a tiempo real: entrada al habla, silencios,
respuesta larga con varios bucles, final del audio, cancelación, mensajes
consecutivos y cambios de gesto durante una transición. Medir diferencias entre
cuadros en los empalmes frente a la variación del material contiguo, sin tratar
esa métrica como aprobación visual. Mantener las pruebas del repintado y del
reloj de audio. No modificar la app del clima ni el firmware en esta etapa.

## Alternativa

Preparar primero nuevas tomas con poses de entrada/salida comunes. Puede mejorar
el material disponible, pero requiere revisión visual de identidad y movimiento;
no resuelve por sí sola los reinicios del reproductor actual.

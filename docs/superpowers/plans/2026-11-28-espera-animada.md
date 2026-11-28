# Espera animada de Aubar — Implementation Plan

**Goal:** mantener a Aubar animado desde el arranque y entre respuestas, como un
asistente de atención al cliente que espera la siguiente pregunta.

**Architecture:** activar una espera animada solo en el escritorio Qt, utilizando
el tramo vertical nativo ya incluido en PortraitBank. Mantener un reloj propio
de espera que se pausa durante el habla; las peticiones neutrales repetidas no
reinician el movimiento. La voz conserva su reloj de audio. Al terminar o cancelar
el habla se abandona la imagen congelada y se entra al comienzo frontal de la
espera desde la imagen visible, usando la transición existente y suavizando el
empalme del bucle. No se vuelve a una mirada lateral de antes de la respuesta.

**Tech Stack:** Python, NumPy, PySide6 y banco original de retrato.

**Spec:** `docs/superpowers/specs/2026-11-28-continuidad-retrato.md`, concretada por
Nahuel: movimiento antes y después de hablar, esperando continuamente preguntas.

## Constraints

- No generar imágenes ni modificar el firmware o la app del clima.
- Conservar el comportamiento histórico de PortraitPlayer sin la opción de espera.
- Respetar gestos explícitos, emociones, cancelación y cuadros de habla del audio.
- Mantener los cambios locales previos y el encuadre original.

## Tasks

- [x] Añadir pruebas de reloj virtual: arranque animado, espera durante consultas,
  órdenes neutrales repetidas, inicio/final del habla, cancelación y gestos explícitos.
- [x] Implementar la espera opcional, su reloj y un empalme acotado del bucle nativo.
- [x] Activarla en AubarWindow. Escritorio y mascota comparten los cuadros del reproductor.
- [x] Exportar una vista previa real de espera–habla–espera; inspeccionar cuadros
  de transición y ejecutar las pruebas existentes del retrato e interfaz.

No hacer commit ni push sin un pedido posterior del usuario.

Validación: 154 pruebas de escritorio, voz, retrato y servicios pasaron. Vista
previa de 22 s en `tmp/animated-wait/espera-habla-espera.mp4`, con banco real y
reloj de habla simulado, sin micrófono, red ni placa. La naturalidad de los
empalmes de fuentes distintas sigue sujeta a revisión del usuario.

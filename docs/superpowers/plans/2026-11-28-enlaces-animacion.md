# Enlaces continuos entre animaciones

**Goal:** enlazar espera, habla y gestos desde el cuadro realmente visible,
sin reiniciar un gesto repetido ni congelar su salida durante el enlace.

**Spec:** `docs/superpowers/specs/2026-11-28-continuidad-retrato.md` y pedido de
Nahuel de continuidad entre las animaciones ya aprobadas de espera.

**Architecture:** conservar un muestreador acotado del movimiento saliente con
sus relojes originales; mezclarlo con el movimiento entrante mediante una curva
suave. Una interrupción parte exactamente de los píxeles visibles. El muestreador
saliente no conserva cadenas de transiciones. El audio mantiene sus cuadros y
tiempos propios. Limitar este comportamiento al escritorio con espera animada.

**Tech Stack:** Python y NumPy, usando el mismo banco y clips nativos.

- [x] Pruebas de repetición, movimiento saliente, primer cuadro de transición,
  interrupción a mitad del enlace y final exacto en el destino.
- [x] Implementar captura del movimiento antes del cambio de estado y enlace
  suave sin acumulación de muestreadores.
- [x] Exportar espera–gesto–habla–espera y cambios rápidos para revisión visual.
- [x] Ejecutar pruebas de retrato, reloj de audio e interfaz y medir el coste.

También se recorren cuadros nativos contiguos para miradas cercanas del mismo
video, sin disolver caras. Recorridos de más de 48 cuadros no se toman para
evitar pasar varios segundos por gestos ajenos al pedido. La llegada a una pose
fija no reinicia su entrada. Los cambios rápidos conservan la posición visible.

Vista previa: `tmp/animation-transitions/enlaces-continuos.mp4` (22 s, reloj de
audio simulado). Render local: mediana 0,454 ms, p95 1,754 ms, máximo 2,997 ms.
La hoja de contacto confirma la limitación de doble contorno en cambios muy
rápidos entre tomas/poses lejanas; esta primera mejora no los convierte en un
movimiento geométrico continuo. Requieren puentes de material específicos.

Una disolución no crea movimiento geométrico inexistente entre tomas distintas.
Si la revisión muestra doble contorno entre poses lejanas, habrá que seleccionar
o preparar un puente específico, en lugar de alargar la disolución.

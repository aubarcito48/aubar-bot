# Proyección de Aubar Implementation Plan

> **For agentic workers:** Implementar las tareas en orden en esta sesión; el usuario pidió dos commits y push.

**Goal:** Proyectar Aubar animado sobre negro usando la conversación y audio existentes.

**Architecture:** ProjectionWindow recibe QImage del único PortraitPlayer de AubarWindow. Una sección desktop controla la salida independiente.

**Tech Stack:** Python, PySide6, NumPy, unittest.

**Spec:** docs/superpowers/specs/2026-12-10-proyeccion-design.md

## Global Constraints

- Fondo #000000, proporciones originales, sin controles ni cursor en la proyección.
- No iniciar micrófono al abrir; conservar el runtime actual.
- Dos commits, luego push al remoto actual.

## Review Focus

- Escape y cierre de desktop deben liberar la ventana sin detener la conversación al salir de proyección.
- Cambio de cuadros debe borrar el anterior y conservar fondo negro.
- Fondo claro debe desaparecer sin quitar blancos interiores del personaje.
- Pantallas disponibles deben consultarse al abrir la salida.
- Tamaño y desplazamiento deben conservar el personaje dentro del área útil.

### Tarea 1: Salida de proyección (commit 1)

**Files:** crear ui/desktop/projection.py, modificar ui/desktop/window.py, crear pc/tests/test_projection.py y ampliar docs/desktop.md.

**Interfaces:** ProjectionWindow.set_image(QImage), AubarWindow.show_projection().

- [ ] Probar eliminación de fondo conectado, conservación de blancos interiores, centrado, negro y Escape.
- [ ] Implementar ventana independiente y botón en Inicio, compartir cuadros desde tick y cerrarla al salir.
- [ ] Ejecutar tests de proyección y desktop; revisar captura con cuadros reales.
- [ ] Commit feat: add fullscreen Aubar projection.

### Tarea 2: Ajustes de proyección (commit 2)

**Files:** projection.py, window.py, test_projection.py y docs/desktop.md.

**Interfaces:** ProjectionWindow.set_framing(scale, x, y, mirror), reset_projection().

- [ ] Probar espejo, encuadre, pantalla elegida, persistencia y continuidad de micrófono/runtime.
- [ ] Crear sección Proyección con controles y selector de pantalla; guardar preferencias.
- [ ] Ejecutar tests de proyección y desktop y suite existente; revisar diff.
- [ ] Commit feat: add projector framing controls; git push origin master.

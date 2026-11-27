# Rediseño cálido de Aubar Desktop

**Diseño aprobado:** segunda propuesta visual, fondo original del personaje,
logo del portfolio, crema y gris cálido con acentos azules. Fraunces para títulos,
Geist para controles y JetBrains Mono para datos técnicos. Implementación en Qt.

**Objetivo:** simplificar la presentación sin cambiar los servicios de conversación,
voz, cámara o ESP32. La cámara sigue apagada al iniciar.

## Cuatro commits como máximo

1. Identidad: recursos locales, licencias y tema compartido. Verificar carga de fuentes.
2. Navegación: Inicio, Conversación, Dispositivos, Conexiones y Ajustes; acceso a Cámara.
   Reutilizar los controles y callbacks existentes. Ignorar el estado antiguo de docks.
3. Inicio: avatar con fondo original, conversación y micrófono accesibles, resumen de
   estados reales. Conservar proporción del retrato, modo mascota y ajustes de tamaño.
4. Verificación y documentación: navegación, envío, estados, regreso de mascota,
   cámara optativa, tamaños de ventana y pruebas existentes. Capturas de revisión.

## Archivos y límites

- `ui/desktop/theme.py`: paleta y carga de fuentes desde `assets/desktop`.
- `ui/desktop/window.py`: composición visual; conservar API de DesktopRuntime.
- `ui/desktop/vision.py`: aplicar tema compartido manteniendo ciclo de captura.
- `pc/tests/test_desktop_layout.py`: comportamiento del nuevo espacio de trabajo.
- `docs/desktop.md`: uso y limitaciones de la interfaz.

Revisión: no restaurar docks anteriores sobre páginas; chat y borrador sobreviven
al navegar; controles desplazables; no inventar conexión ni escucha activa; avatar
sin recortes; cierre libera runtime y cámara. No modificar firmware ni protocolos.

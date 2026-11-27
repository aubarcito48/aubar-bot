# Aubar Desktop

La segunda propuesta visual guía este rediseño: logo del portfolio, superficies
crema y gris cálido y botones azules. Fraunces se usa en títulos, Geist en textos
y controles y JetBrains Mono en el puerto serie. Las fuentes se incluyen con
sus licencias y se cargan localmente, sin instalarlas en Windows.

![Inicio de Aubar Desktop](images/desktop-inicio.png)

Captura de la interfaz Qt real en 1440 × 900. Para la revisión se usó un runtime
simulado sin conexiones ni dispositivos; el retrato procede del banco original.
No es una imagen generada ni evidencia de una conversación con el servicio.

## Navegación

- **Inicio:** retrato con fondo original, conversación, botón para grabar una
  frase y estados actuales del ESP32, micrófono y cámara.
- **Conversación:** el mismo historial y borrador con más espacio para escribir.
  Enter envía; Shift+Enter agrega una línea. Cancelar y Acciones conservan las
  funciones de nueva conversación, voz, portfolio y WhatsApp.
- **Cámara:** abre el panel optativo. Abrirlo no inicia captura ni registra personas.
  El panel tiene desplazamiento para alcanzar todos sus controles en ventanas bajas.
- **Dispositivos:** puerto del ESP32, conexión/desconexión, selección de micrófono,
  escucha automática y búsqueda de dispositivos.
- **Conexiones:** configuración, portfolio, WhatsApp, lectura de notificaciones y YouTube.
- **Ajustes:** voz, volumen, gestos manuales, escala del retrato y modo mascota.

La conversación y el borrador se conservan al navegar. El historial continúa
siendo temporal: cerrar la aplicación no lo guarda. Las páginas de configuración
se desplazan verticalmente cuando no entra todo su contenido.

El retrato se ajusta proporcionalmente al espacio disponible, conserva la escena
original y permite reducir su tamaño al 60–100 %. Su tarjeta adapta el ancho al
retrato para evitar franjas laterales grandes y dar el espacio restante al chat.
En ventanas pequeñas se mantiene un ancho mínimo para los controles de voz.
Se puede arrastrar y volver a
centrar desde Ajustes. El modo mascota mantiene sus controles mediante clic derecho.
Al volver al escritorio se recuperan la sección y el borrador anteriores.

## Abrir la nueva versión

Cerrar la instancia anterior desde su ventana y ejecutar en la raíz de `botbar`:

```powershell
.\tools\start_control.ps1
```

Con el entorno preparado, también se puede ejecutar directamente:

```powershell
.\.venv\Scripts\python.exe -m pc.aubar_control
```

El lanzador admite `-Vision` para preparar las dependencias opcionales de cámara.
La versión anterior sigue disponible con `-Legacy`. No hace falta volver a
cargar firmware para aplicar este rediseño. El estado antiguo de los paneles
movibles se ignora; se conserva la geometría de ventana y se inicia en Inicio.

## Verificación y alcance

Pruebas de navegación, borrador, envío, teclado, estados, ajuste proporcional,
cámara optativa y regreso de mascota se encuentran en `pc/tests/test_desktop_layout.py`.
También se ejecutó la suite existente de voz, actuación y visión.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s pc/tests -q
```

Revisión visual en Windows en 1440 × 900, 1024 × 720 y 820 × 650. La ventana mínima
admite ambos paneles; en pantallas pequeñas se puede usar Conversación para ampliar
el chat. Los estados de cámara distinguen inicio, actividad, parada y error.

El cambio conserva DesktopRuntime, modelos, banco de animación y protocolo serie.
La revisión de este rediseño no incluye una nueva prueba física del LED o de voz
en la placa. Las limitaciones del reconocimiento siguen en [visión local](vision-local.md).

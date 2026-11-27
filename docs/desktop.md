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

El retrato ocupa el 100 % del ancho disponible y conserva sus proporciones. Si
la imagen resulta más alta que la zona, se recorta su parte inferior en pantalla,
conservando el archivo y la animación originales. Ajustes permite un zoom del
100–160 % del ancho; no se reduce por debajo del ancho para evitar franjas.
La zona del personaje usa el
fondo general de la aplicación, sin una tarjeta blanca alrededor de la imagen.
La imagen permanece alineada para que arrastrarla no deje huecos laterales.
El modo mascota mantiene sus controles mediante clic derecho.
Al volver al escritorio se recuperan la sección y el borrador anteriores.

## Barras ajustables como en BrotaIMS

Hay dos separadores verticales con una pequeña marca de agarre: entre el menú y
el contenido, y entre Aubar y la conversación. Arrastralos para repartir el
espacio; también reciben foco con Tab y aceptan flechas izquierda/derecha.
La reproducción respeta el ancho elegido. Se guardan ambos repartos al cerrar,
incluso si se cierra desde la sección Conversación.

El menú admite 80–320 píxeles; al achicarlo se muestran solamente los iconos, con
sus nombres disponibles como ayuda. **Plegar menú** alterna entre los iconos y el
último ancho expandido. Enter o doble clic sobre su separador también alterna.
En el separador de Aubar/chat, Enter o doble clic restaura el reparto inicial.

Referencia consultada: `brota/brotaIms/src/app/layouts/panel-layout/` (arrastre,
teclado, plegado y preferencia persistente), adaptada a separadores nativos Qt.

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

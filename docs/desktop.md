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

La identidad del asistente se comparte entre las consultas de texto y la
conversación hablada: su nombre es **Aubar**, también llamado **Aubar Bot**.
«Aubar, ¿cómo estás?» se interpreta como un saludo dirigido a él. Si una
respuesta anterior desconoció ese nombre, la instrucción pide reconocer el
error y retomar su identidad al recibir «vos sos Aubar».

Validación del 10/12/2026: 177 pruebas locales aprobadas y tres consultas al
modelo configurado (saludo por nombre, pregunta de nombre y corrección con un
historial previo equivocado). Las tres reconocieron a Aubar. Esto verifica la
respuesta del modelo; no incluye una nueva captura física del micrófono.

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

El retrato conserva el encuadre completo y sus proporciones originales: se ajusta
al ancho y al alto disponibles sin recortar la escena. Ajustes permite reducirlo
al 60–100 % del espacio disponible.
La zona del personaje usa el
fondo general de la aplicación, sin una tarjeta blanca alrededor de la imagen.
La imagen queda centrada en el espacio disponible.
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

## Proyección para holografía

En **Inicio → Proyectar Aubar** se abre una ventana independiente, en pantalla
completa, con fondo negro puro, sin cursor ni controles. Aubar aparece centrado
y conserva sus proporciones. **Esc** cierra solo esta ventana: el escritorio y
la conversación siguen funcionando. Cerrar el escritorio cierra ambas ventanas.

En la sección **Proyección** del menú lateral se puede elegir la pantalla de
salida y actualizar la lista después de conectar el proyector. Si la pantalla
guardada ya no está disponible, se elige otra conectada. Por defecto se propone
una pantalla distinta de la del escritorio cuando hay más de una.

Los controles de tamaño (20–100 %), posición horizontal y vertical y espejo
horizontal se aplican en vivo y se guardan para el próximo arranque. La posición
recorre el margen disponible sin recortar el cuadro: para desplazarlo en vertical
hay que reducir primero el tamaño. **Restablecer encuadre** vuelve al tamaño
máximo centrado y desactiva el espejo. **Cerrar proyección** también permite
retirar la salida desde la PC.

En pantalla completa también se puede ajustar el tamaño arrastrando la esquina
inferior derecha de la imagen, como el tirador de un área de texto. Al acercar
el mouse aparece la marca diagonal; arrastrar hacia adentro achica y hacia afuera
agranda, conservando proporciones y fondo original, dentro del rango 20–100 %.
El tamaño se sincroniza con el control de Proyección y queda guardado. La marca
y el cursor desaparecen tras 1,5 segundos sin movimiento para presentar la imagen.

La salida usa los mismos cuadros y el mismo audio del asistente. Para hablarle
sin usar botones, seleccionar el micrófono y activar **Escucha automática** en
Dispositivos; habilitar **Escuchar las respuestas** en Ajustes. Abrir la
proyección no activa el micrófono ni cambia el volumen.

La proyección conserva el cuadro completo con el fondo original de la habitación,
igual que el retrato del escritorio, con esquinas redondeadas. Solo el espacio
alrededor de la imagen queda negro: no se elimina ni modifica el fondo del video.
La fuente actual mide 172 × 320 píxeles: ampliarla no agrega detalle. La proyección
física y el enfoque deben verificarse con el proyector y el material de reflexión.

Validación del 10/12/2026: 172 pruebas aprobadas (incluye 26 de escritorio y
proyección) y revisión visual de la sección y la salida con un cuadro real.
La selección usa las pantallas que Qt detecta; no se probó un proyector físico
ni una conversación nueva con micrófono/parlantes durante esta validación.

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

### Arranque · 28 de noviembre de 2026

El lanzador consulta las versiones instaladas mediante metadatos, sin importar
Whisper, Kokoro y Qt solo para comprobar que están instalados. Los instaladores
conservan las verificaciones SHA256 y guardan el resultado de archivos verificados
en `.venv/aubar-verified-assets.json`. Si cambian la identidad, el tamaño, las fechas
del archivo o el checksum esperado, se calcula nuevamente su SHA256. Si la caché
falta, está dañada o no se puede escribir, se hace la verificación completa.

Comparación local de los mismos pasos de preparación antes de crear la ventana:
mediana de tres ejecuciones, 3,547 s antes y 1,758 s después (50,4 % menos).
La comparación usó archivos ya presentes, caché de disco caliente y red bloqueada;
no representa una medición completa del primer arranque en frío. Las verificaciones
leían aproximadamente 923 MiB de modelos en cada lanzamiento anterior.

Se aprobaron 22 pruebas de caché e interfaz (`test_asset_verification` y
`test_desktop_layout`), además del análisis sintáctico de PowerShell. No se cambió
el diseño, el banco del retrato ni la carga de los modelos durante su uso. Para
aplicar el cambio al siguiente arranque, usar `tools/start_control.ps1`.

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

La voz de escritorio reutiliza un proceso de Kokoro entre respuestas y lo libera
tras 30 segundos sin solicitudes. Detener la voz o cerrar la aplicación termina
el proceso; la siguiente respuesta vuelve a cargar el modelo. El estado cambia
de «Preparando la voz…» a «Hablando…» al comenzar la reproducción, incluso cuando
el retrato atraviesa una pausa de articulación.

Medición local del 28/11/2026 con modelo real, frase «Hola, amigo. Todo bien.» y
salida de audio simulada: primera síntesis 2,827 s; siguientes 0,693, 0,708 y
0,693 s. Estos tiempos excluyen la respuesta del asistente y la reproducción;
no representan el arranque completo de la aplicación.

El pintado con esquinas redondeadas invalida explícitamente el viewport al
recibir cada cuadro. Dibujar fuera del flujo de QGraphicsView sin invalidarlo
dejaba la imagen detenida aunque el reproductor siguiera avanzando. La prueba
de regresión entrega cuadros del mismo tamaño y verifica su pintado sin mover,
redimensionar ni capturar la ventana para forzar una actualización.

En una medición local de 5 segundos con el banco real y servicios simulados,
antes se preparaban 104 cuadros pero solo ocurrían 4 repintados; después se
observaron 118 repintados. El temporizador preciso mantiene intervalos de unos
42 ms, cercanos a los 24 FPS del material. La medición excluye llamadas de red,
reconocimiento y síntesis de voz.

El escritorio mantiene ahora una espera animada desde el arranque, usando el
movimiento vertical original (miradas, parpadeos y sonrisa). Sigue activa mientras
se prepara una respuesta; las órdenes neutrales repetidas no reinician su reloj.
El audio toma el control del retrato al comenzar a reproducirse. Al terminar o
cancelarse, la espera regresa por su comienzo frontal y continúa moviéndose;
los gestos explícitos, como dormir o mirar a un lado, se siguen respetando.
El bucle superpone seis cuadros originales de salida y entrada para evitar un
corte seco. Esta opción pertenece al escritorio; no cambia el firmware.

Los enlaces del escritorio conservan el movimiento saliente durante la mezcla,
usan una curva suave y parten de los píxeles visibles al interrumpirse. Repetir
el mismo gesto no vuelve a iniciarlo. Las miradas cercanas del tramo vertical
recorren sus cuadros originales a 24 FPS; al llegar no reproducen otra entrada.
Entre tomas muy distintas sigue usándose una mezcla: puede mostrar doble contorno
y necesita un puente específico para equivaler a un movimiento real continuo.

# Plan futuro: Aubar autónomo y asistente del hogar

**Fecha:** 27 de noviembre de 2026.  
**Ideas de:** Nahuel Argandoña, documentadas con Codex.  
**Estado:** propuestas para evaluar e implementar más adelante.  
**Entrega actual:** registro en Markdown; este documento no instala ni activa estas funciones.

## Objetivo

Permitir que Aubar controle dispositivos del hogar, avise de eventos y reproduzca mensajes en casa. Mantener controles locales cuando se pierda internet y estudiar qué tareas pueden ejecutarse directamente en el ESP32-S3, sin depender de la PC ni de un modelo conversacional externo.

## Qué tenemos hoy

| Parte | Estado actual |
| --- | --- |
| Conversación abierta | Usa Groq mediante internet. |
| Reconocimiento y síntesis de voz | Se ejecutan en la PC con Whisper y Kokoro. |
| Cámara y comparación facial | OpenCV, YuNet y SFace en la PC, con registro local preparado por el usuario. |
| Pantalla y animaciones | Firmware del ESP32-S3 conectado por USB. |
| Señales roja y verde | Órdenes desde la PC al RGB incorporado, con apagado automático y prioridad roja. |
| WhatsApp | Hay un puente Node.js y código para recepción de contactos autorizados y envío de texto. No está integrada todavía la automatización del hogar ni el envío automático de alertas de cámara. |
| Bluetooth, ESP-NOW y control de cargas | Pendientes de implementación y prueba en Aubar. |

La conexión actual entre la PC y el ESP32 no significa que todos los modelos o servicios estén ejecutándose dentro de la placa. Ver [visión local](vision-local.md) y [README](../readme.md).

## 1. Control de luces y tomacorrientes

Ejemplos de uso deseados:

- «Aubar, prendé la luz del patio».
- «Apagá la lámpara».
- «Deshabilitá el tomacorriente del escritorio».
- «¿La luz quedó encendida?».

### Trabajo pendiente

- [ ] Definir dispositivos, nombres y acciones permitidas, como encender, apagar y consultar estado.
- [ ] Empezar con una carga de baja tensión para probar la comunicación y las reglas.
- [ ] Elegir un actuador apropiado para cada carga: un módulo para corriente continua no se considera intercambiable con uno para corriente alterna.
- [ ] Definir cómo se conecta cada actuador con Aubar y qué ocurre al reiniciar o perder comunicación.
- [ ] Implementar órdenes explícitas e identificadores para evitar repetir una acción por reintentos.
- [ ] Distinguir orden recibida, orden aplicada por el controlador y estado físico comprobado. No confirmar una luz encendida sólo porque se envió una orden.

Las reglas de encendido y apagado no necesitan un modelo de lenguaje: pueden ejecutarse como lógica definida en el firmware. Para cargas de red, usar una solución eléctrica adecuada y un montaje protegido; el GPIO no alimenta directamente el foco o el tomacorriente.

### Lámpara Sunset por infrarrojo

Conservar como opción el control de la lámpara USB de 5 V mediante el control IR indicado por Nahuel. Evaluar un receptor para aprender los códigos originales y un emisor de 940 nm con transistor y resistencias dimensionadas. La lámpara mantendría su fuente USB propia. Verificar frecuencia, códigos, alcance y recepción antes de integrarla con las órdenes de Aubar.

## 2. Inteligencia y reglas dentro del ESP32-S3

### Idea

Ejecutar tareas pequeñas y específicas dentro de la placa: interpretar comandos limitados, evaluar una entrada con un modelo compatible y aplicar reglas. La conversación general puede seguir en la PC o en un servicio externo.

- [ ] Evaluar primero qué tareas se resuelven con reglas, sin añadir un modelo de IA innecesario.
- [ ] Investigar ESP-DL y ESP-WHO para detección y comparación facial en ESP32-S3.
- [ ] Elegir y medir un modelo compatible; no copiar directamente SFace de la PC, cuyos pesos actuales ocupan unos 39 MB.
- [ ] Resolver cómo llegan las imágenes a la placa. Nuestra Waveshare no trae cámara y no se presupone que pueda conectar directamente la webcam USB de la PC.
- [ ] Medir flash, PSRAM, latencia, consumo y convivencia con el avatar. El firmware actual ya ocupa gran parte de su espacio de programa.
- [ ] Probar coincidencias registradas, falta de coincidencia y entradas no evaluables, con un registro preparado para el modelo elegido.
- [ ] Registrar los límites antes de decidir si trasladar la función a esta placa o usar otro nodo de visión.

Los ejemplos de modelos pequeños ejecutados dentro de un ESP32 demuestran viabilidad para tareas acotadas; no garantizan conservar la conversación de Groq, la voz y la visión actuales dentro de nuestra placa al mismo tiempo.

## 3. Alertas de Aubar hacia WhatsApp

Ejemplo: un rostro sin identificar se mantiene en una zona configurada y Aubar envía al contacto autorizado: «Detecté una presencia sin identificar en la entrada. Revisá la cámara».

- [ ] Conectar eventos de visión con el puente existente, mediante un canal definido y autenticado.
- [ ] Configurar destinatarios autorizados y permitir activar o pausar las alertas.
- [ ] Añadir continuidad temporal, pausa entre avisos e identificadores de evento para evitar duplicados.
- [ ] Registrar si el envío fue aceptado por el puente y mostrar fallos sin prometer entrega o lectura.
- [ ] Definir si se enviará sólo texto o si el usuario habilitará adjuntos en una ampliación.
- [ ] Definir expiración de avisos pendientes durante una caída de internet para no enviar alertas viejas como si fueran actuales.

No convertir «sin identificar» en una afirmación de intrusión, delito o intención. El envío automático de estas alertas es una función futura que deberá activarse explícitamente.

## 4. Órdenes recibidas por WhatsApp

Ejemplos: «Prendé la luz del patio», «Apagá el tomacorriente del escritorio» y «Mostrame el estado de las luces».

- [ ] Extender el puente para reconocer un conjunto limitado de órdenes de domótica.
- [ ] Validar contacto, dispositivo y acción autorizados antes de ejecutar.
- [ ] Enviar la orden al controlador local y esperar una respuesta correlacionada.
- [ ] Contestar con el resultado real disponible o indicar que no pudo comprobarse.
- [ ] Evitar ejecución de mensajes antiguos, repetidos, citados o no autorizados.

El texto que genere un modelo conversacional no debe convertirse por sí solo en una orden al hardware. La ruta de ejecución tendrá acciones y validaciones definidas.

## 5. Dejar un mensaje para escuchar en casa

Ejemplo: desde WhatsApp, Nahuel envía «Decile a quien esté en casa: llego en diez minutos». Aubar podría leer el texto en casa o dejarlo pendiente hasta detectar presencia.

- [ ] Definir reproducción inmediata, reproducción al detectar presencia y cancelación del mensaje.
- [ ] Usar al principio la voz y los parlantes de la PC, que ya forman parte de Aubar.
- [ ] Añadir límites de volumen, horarios, longitud del texto y cantidad de mensajes pendientes.
- [ ] Evitar repetir continuamente el mensaje si una persona permanece frente a la cámara.
- [ ] Diferenciar presencia detectada de coincidencia con un destinatario concreto; no prometer que escuchó la persona correcta.
- [ ] Para funcionamiento sin PC, evaluar parlante, amplificador y generación o reproducción de audio compatibles con el ESP32.

Detectar presencia o iniciar una reproducción no demuestra que alguien haya oído el mensaje. Definir qué confirmación, si la hubiera, se enviará al remitente.

## 6. Conexiones locales y respaldo sin internet

| Conexión propuesta | Uso | Condiciones |
| --- | --- | --- |
| USB actual | PC con Aubar y ESP32 | Requiere PC encendida y cable. |
| Wi-Fi de la red local | Control dentro de casa | Puede funcionar sin salida a internet, si el router y los dispositivos siguen conectados. |
| Bluetooth Low Energy (BLE) | Control cercano desde una futura app o dispositivo compatible | Nuestro ESP32-S3 admite BLE, no Bluetooth Classic. Deben coincidir los servicios y protocolos de los dispositivos. |
| ESP-NOW | Órdenes y estados entre placas compatibles | Enlace local sin router; requiere configurar pares, canales y el protocolo de mensajes. |
| Internet y WhatsApp | Control desde afuera y alertas remotas | Requiere internet y el puente activo. BLE no permite enviar WhatsApp sin internet. |

### Trabajo pendiente

- [ ] Probar BLE con una orden pequeña y una confirmación antes de conectarlo con una carga real.
- [ ] Definir la futura app de control local: conexión, selección de dispositivo, estado y desconexión.
- [ ] Evaluar ESP-NOW si agregamos nodos para luces, tomacorrientes o sensores.
- [ ] Autorizar dispositivos y proteger los canales locales; no aceptar órdenes de cualquier equipo cercano.
- [ ] Definir prioridades, tiempos de espera y confirmaciones para el cambio entre conexiones.
- [ ] Evitar que una misma orden se ejecute dos veces si pasa de Wi-Fi a un enlace de respaldo.
- [ ] Mostrar cuándo una función remota está sin conexión y cuáles siguen disponibles localmente.

**Sin internet y sin PC son escenarios distintos.** Para operar con la PC apagada, las reglas necesarias deben residir en los nodos y éstos deben tener alimentación. Una batería en el ESP32 no mantiene encendidos por sí sola el router, la cámara ni los actuadores.

## 7. Otras ideas de visión para evaluar después

Conservar como líneas separadas la detección de fuego o humo, situaciones de violencia y señales de que el perro espera junto a la salida al patio. No están implementadas. Cada una necesita definir qué evento observable se busca, conseguir datos adecuados y medir errores; estar cerca de una puerta no demuestra que el perro necesite salir.

Estas funciones no deben presentarse como sustituto de detectores de incendio ni sistemas de seguridad validados.

## Orden sugerido al retomar

1. Probar una orden local y su confirmación con una carga de baja tensión.
2. Integrar alertas de texto de cámara con el puente de WhatsApp.
3. Recibir órdenes de domótica desde contactos autorizados.
4. Reproducir mensajes en casa usando la PC.
5. Probar BLE y, si agregamos nodos, evaluar ESP-NOW.
6. Evaluar reconocimiento y audio directamente en las placas para reducir la dependencia de la PC.

Es una propuesta de secuencia, no un calendario aprobado. Nahuel definirá prioridades, hardware y presupuesto al retomar cada línea. Antes de implementar se preparará un plan específico con entradas, salidas y criterios de prueba.

## Referencias para retomar

- [Visión local implementada](vision-local.md).
- [README y funcionamiento actual](../readme.md).
- [Diseño de la primera versión de cámara](superpowers/plans/2026-11-27-vision-local.md).
- [ESP-WHO: ejemplos de detección y reconocimiento](https://github.com/espressif/esp-who).
- [ESP-DL: inferencia en chips Espressif](https://docs.espressif.com/projects/esp-dl/en/latest/getting_started/readme.html).
- [Bluetooth LE del ESP32-S3](https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/api-guides/ble/overview.html).
- [ESP-NOW](https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/api-reference/network/esp_now.html).

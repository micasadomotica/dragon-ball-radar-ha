# Dragon Ball Radar para Home Assistant

Integración complementaria del firmware [M5Stack StopWatch](https://github.com/micasadomotica/M5Stack-StopWatch).
Versión inicial 0.1.0, en desarrollo. Requiere Home Assistant 2026.11 o posterior
y el firmware con la acción `radar_sync` y el sensor de diagnóstico `Radar API`.

## Qué incluye

- Personas con trackers asociados, descubiertas automáticamente.
- Cinco selectores opcionales de `device_tracker`, sin duplicados entre ranuras.
- Asociación del radar a una persona durante el alta, editable después.
- Los seis controles aparecen en una ficha de configuración enlazada al radar ESPHome.
  HA 2026.8 y posteriores mantienen una ficha por entrada de integración;
  compartir la identidad física no fusiona esas fichas.
- Catálogo actualizado tras cambios, renombrados y reconexiones.
- Pantalla Radar: nombre del portador, selección del objetivo y estado de ubicación.

Un tracker sin GPS sigue siendo seleccionable. La coordenada que publica HA no
garantiza una fecha GPS reciente: esta versión muestra esa limitación y no calcula
distancias ni coloca posiciones en un mapa. El portador representa una asociación
manual; no detecta quién lleva realmente el radar.

## Instalación

El repositorio está preparado para HACS como integración personalizada; su
inclusión en el catálogo público requiere una publicación y revisión posteriores.

1. Instalar el firmware compatible e integrarlo mediante ESPHome en HA.
2. Añadir el repositorio de esta integración en HACS como repositorio personalizado,
   categoría Integración, e instalarlo. Alternativamente copiar
   `custom_components/dragon_ball_radar` al directorio `custom_components` de HA.
3. Reiniciar HA para que descubra el componente instalado.
4. Ajustes → Dispositivos y servicios → Añadir integración → Dragon Ball Radar.
5. Elegir el dispositivo ESPHome y, opcionalmente, su portador.
6. En la ficha de configuración enlazada, configurar Tracker 1 a Tracker 5. «Ninguno» vacía
   una ranura. También se pueden configurar desde las opciones de la integración.

No se necesitan tokens de HA en el firmware ni cambios en `configuration.yaml`.
Cada radar tiene su propia configuración. No configurar todavía un radar que no
tenga el nuevo firmware: el formulario indicará que falta el firmware compatible.

## Pantalla y botones

Desde Inicio: pulsación naranja simple abre Radar; doble rápida abre Dispositivos;
pulsación larga mantiene la alarma. La simple espera 300 ms para distinguir la doble.
En Radar: naranja y azul recorren objetivos; naranja larga o icono de casa vuelve
a Inicio. También se puede elegir desplazando la lista en pantalla.
Despertar la pantalla no abre menús. El objetivo se mantiene por `entity_id` durante
las actualizaciones, incluso cuando cambia el nombre o el orden de la lista.
Al desaparecer el objetivo se selecciona el primero disponible. Tras reiniciar el
firmware se selecciona el primero; la elección no se escribe continuamente en flash.

## Protocolo v1

HA envía JSON en el argumento `payload` de `esphome.<nombre_nodo>_radar_sync`.
El nombre del nodo se obtiene del sensor `Radar API` del dispositivo elegido,
sin depender del nombre visible ni del `entity_id` generado por HA.

Campos: `version`, `owner` (objeto o null), `targets` (lista) y `overflow`.
Cada objetivo contiene `id`, `name`, `located` y, si son válidas, `latitude`,
`longitude`, `accuracy` opcional y `position_time: null`.
No se interpreta `last_updated` como fecha de la posición GPS.

Límites: 32 objetivos totales, cinco ranuras adicionales, nombres de 64 caracteres,
JSON de 16 KiB. La pantalla avisa si el catálogo supera 32 objetivos. Las personas
se ordenan por nombre y los extras se añaden después en orden de ranura.
Los datos se envían como máximo una vez por segundo y se reenvían cada 30 segundos.
Tras 90 segundos sin sincronización, la pantalla muestra pérdida de conexión.
Los datos de ubicación solo viven en memoria y en el transporte ESPHome; esta
integración no los incluye en registros de diagnóstico ni los publica en GitHub.

El protocolo se mantiene separado del transporte para la futura investigación
de Bluetooth y uso fuera de casa. Esta versión necesita conectividad con HA.

## Desarrollo y pruebas

Instalar las dependencias de desarrollo con `pip install pytest probatio`.
`python -m pytest tests` ejecuta 23 pruebas del catálogo, los selectores,
los formularios y la sincronización. Las API de HA se simulan en estas pruebas;
no sustituyen la comprobación con una instancia de HA instalada.
`python -m compileall -q custom_components` verifica la sintaxis de la integración.
Las pruebas con HA y hardware reales se realizan después de instalar ambas partes:
alta, persistencia tras reinicio, renombrados, doble pulsación y reconexión.

Referencias: [config flow](https://developers.home-assistant.io/docs/config_entries_config_flow_handler/),
[select](https://developers.home-assistant.io/docs/core/entity/select/),
[API ESPHome](https://esphome.io/components/api/).

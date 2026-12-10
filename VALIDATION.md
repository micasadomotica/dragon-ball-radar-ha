# Comprobaciones de la primera versión

Fecha: 10 de diciembre de 2026.

## Integración

- 23 pruebas correctas con pytest: catálogo automático, cinco ranuras, referencias
  ausentes, coordenadas inválidas, antigüedad desconocida, duplicados, renombrados,
  selectores, formularios, portador y sincronización tras reconectar.
- Sintaxis Python comprobada con compileall.
- Las pruebas de ejecución simulan las API de Home Assistant. Se contrastaron las
  firmas utilizadas con el código de Home Assistant 2026.11.3, incluido `probatio`.
- No se ha instalado en HA ni probado todavía el ciclo completo de alta, reinicio
  y persistencia en una instancia real.

## Firmware

- Configuración validada con ESPHome 2026.11.2.
- Compilación completa correcta en ESPHome Builder, trabajo `374cc81f2bc8`, código
  de salida 0. Se generaron `firmware.ota.bin`, `firmware.factory.bin` y `firmware.elf`.
- RAM estática indicada por el compilador: 126015 / 341760 bytes (36,9%).
- Flash: 2039863 / 8126464 bytes (25,1%). Esto no mide el consumo dinámico de RAM
  al recibir un catálogo o usar la interfaz.
- Archivo de prueba en Builder: `radar-validation.yaml`, nombre de nodo
  `radar-validation`. La configuración de producción conserva `dragon-ball-radar`.
  No instalar ese binario de prueba en el radar: compilar la configuración de
  producción para conservar su nombre e identidad de integración.
- Se corrigió el acceso al componente `LvRollerType` y se actualizan sus opciones
  mediante su API, conservando las cadenas en memoria mientras se utilizan.
- La compilación local auxiliar se detuvo al completarse la de Builder.
- No se ha enviado ninguna actualización OTA ni reiniciado el dispositivo.

## Antes de publicar o instalar

1. Publicar las ramas/repositorios revisados y configurar la referencia de firmware.
2. Instalar el componente de HA y compilar/instalar el firmware de producción.
3. Comprobar el alta y que los seis controles queden en la ficha ESPHome existente.
4. Probar persistencia tras reiniciar HA, renombrado y eliminación de trackers,
   desconexión/reconexión, lista vacía y pérdida de coordenadas.
5. Probar físicamente pulsación simple, doble, larga y despertar de pantalla;
   confirmar la lectura y selección táctil en la pantalla circular.

La primera versión implementa la selección. El minimapa, la distancia y el uso
fuera de casa siguen pendientes de desarrollo.

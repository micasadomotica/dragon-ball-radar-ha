# Comprobaciones de la primera versión

Fecha: 10 de diciembre de 2026.

## Integración

- 23 pruebas correctas con pytest: catálogo automático, cinco ranuras, referencias
  ausentes, coordenadas inválidas, antigüedad desconocida, duplicados, renombrados,
  selectores, formularios, portador y sincronización tras reconectar.
- Sintaxis Python comprobada con compileall.
- Las pruebas de ejecución simulan las API de Home Assistant. Se contrastaron las
  firmas utilizadas con el código de Home Assistant 2026.11.3, incluido `probatio`.
- Instalada mediante Marketplace como repositorio personalizado en HA 2026.12.1.
  HA reiniciado y alta de la integración completada con el radar de producción.
- Verificados los seis selectores disponibles en la ficha de configuración enlazada
  al dispositivo ESPHome: portador y cinco trackers, inicialmente en «Ninguno».
- Catálogo automático recibido por el firmware: tres personas con tracker;
  la persona sin tracker no se incluye como objetivo.
- Los registros consultados solo muestran el aviso habitual de componente
  personalizado; no aparecen errores de esta integración en esa ventana.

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
- Compilación de producción correcta: trabajo `b24301fe8ab7`, salida 0.
- OTA de producción completada: trabajo `541a1484e365`, salida 0.
  Reconexión del mismo dispositivo y versión de compilación nueva verificadas.
- El sensor Radar API publica el nombre correcto del nodo. Radar catálogo confirma
  la recepción del catálogo y Radar objetivo publica el objetivo seleccionado.
- Apertura remota de Radar comprobada: Radar pantalla devuelve «Radar».
  El usuario confirmó que la lista se ve correctamente en la pantalla física.

## Comprobaciones pendientes

1. Probar persistencia de una selección de portador y trackers tras reiniciar HA,
   renombrado y eliminación de trackers,
   desconexión/reconexión, lista vacía y pérdida de coordenadas.
2. Probar físicamente pulsación simple, doble, larga y despertar de pantalla;
   confirmar la selección táctil en la pantalla circular.

La primera versión implementa la selección. El minimapa, la distancia y el uso
fuera de casa siguen pendientes de desarrollo.

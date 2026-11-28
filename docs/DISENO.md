# Diseño de la web (dueño: `diseno`) · T-008 / T-009

Se diseña en Claude Design y después se pasa a `app/src/ui/` + `app/src/styles.css` (T-009).
Los enlaces son privados de la cuenta de Isaac: para que los abra otro, compartirlos desde su menú Share.

- **Sistema de diseño Rodi Vision** — tokens (color AA, tipografía, espaciado, radios), 14 componentes con
  ficha y reglas de uso, 24 iconos propios, voz de los textos: https://claude.ai/artifact/3cue9fMnYEYUiiv8Sm3qtJ
- **Pantallas de la web (móvil, 390 px)**, enlazadas como prototipo: https://claude.ai/artifact/HN92iDSfGggTr89ZzRrFim

Isaac dio el visto bueno a la dirección visual el 28-11 ("de momento; iremos actualizando el frontend").

## Pantallas
| # | Pantalla | Qué enseña |
|---|---|---|
| 1 | Inici de la recepció | matrícula en su placa, aviso de la moneda, accesos a entrega y a medir un neumático |
| 2 | Captura: flanc i dibuix amb moneda | foto del flanco hecha y leyéndose, guía de la moneda con el **encuadre de cerca** (moneda ¼ de la foto, dedos fuera), las **3 estrías** (hecha / ahora / pendiente, D-023) |
| 3 | Resultat del dibuix | semáforo grande, escala 0–8 mm, 3 estrías en sección, primer aviso en grande, imagen anotada (D-013), «diagnòstic ràpid» |
| 4 | Revisió: resultat per roda | 4 tarjetas (una aún calculando, D-017), motor solo al tocar el icono de información (D-019) |
| 5 | Fitxa de danys | coche con daños numerados, lista con foto, añadir a mano |
| 6 | Informe per al client | frase resumen (acaba en «diagnòstic ràpid: el mecànic ho confirma»), 4 ruedas, recomendación, ficha, QR, idioma del informe |
| — | Configuració | idioma y motor de lectura del flanco (D-019) |

## Decisiones de diseño
- El amarillo significa «ahora toca esto»: un solo elemento amarillo tocable por pantalla; la acción
  principal va en una barra fija abajo (pulgar).
- Semáforo de Rodi con color + palabra + icono; rojo y verde oscurecidos para cumplir AA con texto blanco
  (`#c8281e`, `#197a3e`); naranja `#f26a1b` y amarillo con texto oscuro.
- Fira Sans para todo; Fira Mono solo para lo grabado en el coche (medida, DOT, matrícula, DI/DD/TI/TD).
- Sin emoji: iconos de trazo propios. Lo que está calculando el portátil se ve (rayas / giro), no bloquea.
- D-019: cabecera = logo (vuelve al inicio) · cronómetro con objetivo «/ 3:00» · reiniciar · configuración.
  **Propuesta de `diseno`:** el botón ES/CA sale de la cabecera (no cabe con los dos botones nuevos a
  390 px): el idioma va en Configuració y, además, como selector en el informe, que es donde lo ve el cliente.
- Reiniciar borra datos: pide confirmación antes.

## Puesta al día del 28-11, 18:00 (T-031: D-022, D-023 y «diagnóstico rápido»)
- **D-023, 3 estrías:** el lienzo nunca llegó a pasar a «solo exterior», así que captura, resultado, revisión e
  informe siguen con interior · centre · exterior. Se dice «estria», no «solc». Una estría sin medir = «–» y
  aviso de repetir esa foto (no «revisió del mecànic»).
- **Diagnóstico rápido:** el mensaje va en tres sitios: texto de inicio, bajo el resultado del dibujo y en el
  resumen y el pie del informe. Regla de voz añadida al sistema: nunca «medición exacta» ni «certificado».
- **Fotos de cerca (lección de las primeras fotos reales):** la cámara es la nativa del móvil y no admite una
  silueta encima, así que el encuadre se enseña antes de disparar: en la guía hay dos fotos de ejemplo
  («Així: la moneda, gran» / «Així no: lluny o amb dits») y bajo las 3 estrías, en negrita, «Acosta't: la
  moneda ha d'omplir un quart de la foto». En el flanco: «De prop: la mida ocupa mitja foto».
- **D-022, sin galería:** ningún texto ofrece subir o elegir archivo; la ficha de `CapturaFoto` dice que el
  botón abre siempre la cámara.
- **Pendiente en el código** (archivos de T-037, de `n3data`): llevar a `capturaN3.tsx` el dibujo del encuadre
  de la guía. El SVG está en el sistema de diseño (componente GuiaMoneda).

## Paso al código (hecho el 28-11, commit 0382c59)
- `app/src/ui/tokens.css`: los tokens. `app/src/ui/rv.css`: los componentes `rv-*` (misma hoja que el sistema
  de diseño de Claude Design). `app/src/ui/*.tsx`: Icono, Estado, Semaforo, Escala, Zonas, Cabecera, Pasos,
  Aviso, Procesando, Barra. Guía: `app/src/ui/README.md`.
- Las 7 pantallas de la app usan ya ese marcado (T-022 y T-023). Revisado con capturas reales en modo mock a
  390 px; `npm run build` pasa.
- Pendiente: probar una recepción completa en un móvil real con cámara (T-022).
- Diferencias conscientes con el lienzo: la guía de la moneda conserva los 4 pasos de `i18n.ts` (el lienzo
  propone 3 más cortos) y el QR del informe va a 280 px para que se pueda escanear.

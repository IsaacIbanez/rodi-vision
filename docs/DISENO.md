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
  principal va en una barra fija abajo (pulgar). **Desde T-167 (2026-11-29) es la píldora negra con el círculo
  amarillo**, dentro de una cápsula blanca flotante: ver la sección «Luma / Tarjeta» al final.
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

## Luma / Tarjeta — new visual language (Isaac, 2026-11-29 · T-167, tof → n12)
Isaac's brief verbatim, his three decisions and the reference screens: `docs/diseno_tarjeta/BRIEF.md` and
`docs/diseno_tarjeta/referencia/Tarjeta-{1-Inicio,2-Captura,3-Resultado,4-Informe}.dc.html`. A change of look,
not of product: functions, steps, texts, rules, the four-state traffic light and ca/es stay. This section
**supersedes** the older rules above where they disagree (shadows, yellow button, flat background).

**What changed**
- Background: warm off-white (`--fondo`) with a top colour wash that fades out in the first third (`.rv-lavado`);
  neutral = light brand yellow; on the review step it takes the worst tyre's state (`data-lavado`).
- Cards: white, radius 22 / 28 (`--radio-tarjeta[-lg]`), no border, wide soft shadow (`--sombra-tarjeta[-lg]`);
  small grid tiles use a thin rule (`--filete`) instead of a shadow. *The old "no shadows" rule no longer holds.*
- Main action: black pill 64-72 px, white bold text on the left, yellow circle with a black arrow on the right;
  one per screen; on long screens it floats in a translucent white capsule (`.rv-barra`).
- Secondary actions: 48 px circles (`--circulo`) or icon rows inside one card separated by rules (`.rv-opciones`).
- Camera (`visor.tsx` photos, `grabadora.tsx` 360° video): full-screen image, dark translucent capsules with blur
  (`--capsula-oscura`, `--desenfoque`), 96 px yellow shutter (`.rv-disparador`, stop square while recording),
  3 px white framing border, progress dots.
- State pills 30-34 px: soft background + same-tone dark text, solid for the gravest; always colour + word + icon.

**Screen ↔ reference**
| Reference | Project screen | Notes |
|---|---|---|
| Tarjeta-1 Inicio | home (`paso.k === 'inicio'`) | the reference's "Hoy" grid has no equivalent: not added |
| Tarjeta-2 Captura | `visor.tsx` (in-app viewfinder for sidewall / wear-indicator / retake photos) + `grabadora.tsx` | the viewfinder is the one new function Isaac approved; native camera stays one tap away |
| Tarjeta-3 Resultado | `PasoRevision` | car from above (`<Planta>`) + 4 corner cards (`<Esquina>`, worst one solid) + legend + **one row per tyre below** (size · DOT · confidence · pencil → editor), Isaac's decision 2 |
| Tarjeta-4 Informe | `VistaInforme` + `PasoInforme` (also the shared report page) | ticket card: header (brand, date, worst-state pill, plate, summary) · cut · one row per tyre · cut · data grid + recommendations; print / open link as 68 px share circles |
| derived | capture page, 360° step + 2D/3D damage sheet, settings, exit comparison, quick N3 measure, warnings / processing | same tokens and components; checked at 360 and 412 px |

**Departures from the reference (and why)**
- Four states (ilegal, cambiar, planificar, correcto) with the project's thresholds and words instead of the
  reference's three; existing colour tokens instead of the reference's hex values.
- Photos, not video, on the wheel capture: the shutter takes a photo; only the 360° recorder has a timer + stop.
- No "Hoy" dashboard on the home screen (the project has no such data).
- Report data grid shows plate, date + review time and tyres measured; the reference's extra fields do not exist.
- At ≤ 380 px the header (brand + timer) tightens so the timer stays on one line.

**Checked** (headless Edge, phone viewport, ca): full reception end to end (`scripts/smoke.ps1`, incl. the 3D tab),
`?demo=1` offline, review / report / recorder / derived screens at 360 and 412 px, 0 page or console errors.
**Not yet checked:** the in-app viewfinder on a real phone (needs HTTPS: the tunnel URL), contrast measured on the
translucent capsules over a real camera image.


## RodiDepth (iPhone scan app, `tof-ios/`) — same language in UIKit (D-048, T-200)
The Face ID scan app opened by the `rodidepth://` link uses these tokens too (`tof-ios/Sources/Theme.swift` mirrors
`tokens.css`: ink, ground, sunken surface, yellow accent, the yellow / green / red washes). Screens, as rendered by
the iOS Simulator in CI (`docs/img/rodidepth_*.png`):

| screen | file | what carries the language |
|---|---|---|
| scan, guided | `rodidepth_2_scan_ca.png` (`_es`) | wash, heavy title "Vista 3 de 5", depth view in a card, hint in a dark capsule over it, **one segment per view** (ink = taken, yellow = the one being looked for), figures in mono |
| manual capture | `rodidepth_1_manual_ca.png` | inputs with the 18 pt radius, segmented control on the sunken surface, primary pill (ink, 64 pt, yellow circle with the arrow) |
| sending | `rodidepth_3_uploading_ca.png` | neutral wash, spinner in a white circle |
| sent | `rodidepth_4_done_ca.png` (`_es`) | green wash, "◀ Safari" note in a white pill (iOS gives no way back to the calling app; a `volver=` link parameter turns it into a primary button) |
| could not send | `rodidepth_5_error_ca.png` | red wash, primary "Tornar a enviar", plain pill "Compartir el fitxer" |
| no Face ID camera / no permission | `rodidepth_6_nodepth_ca.png`, `rodidepth_7_denied_ca.png` | notice with the Face ID symbol on ink |

Differences on purpose: the system font with the web's weights (Fira Sans is not bundled), the monospaced system
font for figures, and no app icon or launch artwork yet. Wording follows the web (ca / es, `idioma` in the link).

# Rediseño «Luma / Tarjeta» — brief de Isaac (2026-11-29) y traspaso a n12

Isaac's brief, verbatim (Spanish, as he wrote it), followed by his three decisions and the hand-over state.
Reference screens (HTML with inline styles = exact values): `docs/diseno_tarjeta/referencia/Tarjeta-{1-Inicio,2-Captura,3-Resultado,4-Informe}.dc.html`
(copied from Isaac's private design canvas, page "Ronda 3 · Estilo Luma", row "2 · Tarjeta").

## Brief (verbatim)

Quiero que rediseñes la interfaz de este proyecto (Rodi Vision, la web móvil de recepción de taller) con un lenguaje
visual nuevo que ya está decidido. Es un cambio de aspecto, no de producto: las funciones, los pasos, los textos y las
reglas que hay hoy se quedan; cambia cómo se ven.

Ojo: esas pantallas se dibujaron para un concepto parecido pero no idéntico al proyecto. Copia el lenguaje visual, no
las funciones. Donde la referencia y el proyecto no coincidan, manda el proyecto. Diferencias conocidas:
- La referencia graba vídeo; el proyecto hace fotos. El botón de captura es un disparador, no grabar/detener, y no
  hay cronómetro de grabación salvo que el proyecto ya tenga uno.
- La referencia usa tres estados (Correcto, Vigilar, Sustituir). El proyecto tiene su semáforo de cuatro (ilegal,
  cambiar, planificar, correcto) con sus umbrales. Usa los cuatro del proyecto y sus palabras.
- La referencia está en castellano y con datos de ejemplo. El proyecto conserva sus textos, su catalán por defecto y
  el cambio ES/CA.
- La referencia no tiene la vuelta al coche con daños, la corrección a mano, los estados «procesando», los avisos de
  error ni Configuració. Esas pantallas hay que derivarlas con el mismo lenguaje.

### El lenguaje visual
**Fondo.** Blanco roto cálido, con un lavado suave de color que baja desde arriba y se disuelve en el primer tercio de
la pantalla. En pantallas neutras el lavado es amarillo de marca muy aclarado. En la pantalla de resultado el lavado
toma el color del peor estado (rojo aclarado si hay un neumático ilegal), de modo que el veredicto se nota antes de
leer nada. Es el único degradado del sistema.

**Tarjetas.** Blancas, muy redondeadas (radio 22 en tarjetas pequeñas, 28 en las grandes), sin borde y con una sombra
amplia y muy tenue. Las fichas pequeñas en rejilla llevan filete fino en lugar de sombra.

**Acción principal.** Una píldora negra de 64 a 72 px de alto, con el texto en blanco y negrita alineado a la
izquierda y, a la derecha, un círculo amarillo de marca con una flecha negra. Una sola por pantalla: el amarillo sigue
siendo «ahora toca esto». En resultado, la píldora va dentro de una cápsula flotante blanca translúcida con
desenfoque, pegada abajo.

**Acciones secundarias.** Círculos de 48 px (volver, cerrar, linterna) sobre blanco translúcido, o filas de texto con
icono dentro de una tarjeta separadas por un filete.

**Sobre la cámara.** La imagen ocupa toda la pantalla y los controles flotan en cápsulas oscuras translúcidas con
desenfoque: arriba una barra con cerrar, nombre de la rueda, «Rueda 2 de 4» y cuatro puntos de progreso (hecha:
blanco con check; en curso: amarillo con punto; pendiente: aro vacío); un marco blanco de 3 px con esquinas muy
redondeadas para encuadrar; abajo una tarjeta con el consejo en grande y centrado, el disparador de 96 px (relleno
amarillo, aro blanco) y la linterna.

**Estado.** Siempre color, palabra e icono. Píldoras de 30 a 34 px de alto: fondo suave con texto oscuro del mismo
tono para los estados leves, fondo sólido con texto blanco para el más grave. «Planificar» es el amarillo de marca:
usa su versión suave de fondo con texto en tinta, y nunca sin palabra.

**Resultado.** Coche visto desde arriba en el centro (trazo fino, carrocería blanca, cada neumático relleno con su
color de estado y una marca en el peor) y una tarjeta por neumático en las cuatro esquinas, en la misma posición que
la rueda. Cada tarjeta: nombre, cifra de mm muy grande en peso 900, píldora de estado, y las tres zonas como tres
cápsulas verticales que se llenan desde abajo en escala 0 a 8 mm, cada una con el color de su propio estado, una raya
en 1,6 mm y su valor y rótulo debajo. En los neumáticos del lado derecho el orden de zonas va en espejo (interior,
centro, exterior). La tarjeta del peor neumático es sólida en su color de estado, con texto blanco y sombra del mismo
tono.

**Informe.** Una sola tarjeta blanca con forma de entrada: dos líneas discontinuas con muescas semicirculares en los
bordes la dividen en tres partes. Arriba, marca, número de informe, píldora de estado, titular en lenguaje llano y
una frase. En medio, una fila por neumático con círculo de estado con icono, nombre, palabra de estado y cifra.
Abajo, los datos en rejilla de dos columnas. Debajo de la tarjeta, las acciones de compartir como tres círculos de
68 px con su rótulo (el principal en amarillo, los otros blancos con filete).

**Tipografía.** Fira Sans para todo y Fira Mono para lo que va grabado o impreso en el coche (matrícula, medida, DOT,
siglas), como ya hace el proyecto. Títulos en 900 con interletrado algo cerrado; cifras de mm en 900 y tabulares.

### Qué se conserva
- Los principios: una cosa por pantalla, nunca se espera, siempre hay salida a mano, el estado nunca es solo color,
  la tecnología no se enseña sola.
- La voz y todos los textos tal como están.
- Colores de marca y de semáforo: usa los tokens que ya existen (amarillo, tinta, ilegal, cambiar, planificar,
  correcto y sus -suave) en lugar de los hexadecimales de la referencia.
- Tamaños táctiles: nada tocable por debajo de 44 px; botones y campos, 56 o más. Se usa de pie, con una mano, a
  veces con guantes y a pleno sol.
- Contraste de texto de 4,5:1 como mínimo, también sobre las cápsulas translúcidas: sube su opacidad si hace falta.

### Qué cambia a propósito
- La regla «sin sombras» deja de valer: las tarjetas pasan a llevar sombra tenue.
- Los radios crecen (22 y 28) y los botones pasan a ser píldoras.
- El botón principal deja de ser amarillo entero y pasa a ser la píldora negra con círculo amarillo.
- El fondo plano pasa a llevar el lavado superior.
- Tokens nuevos (lavados, sombras, radios, cápsulas translúcidas) junto a los existentes, con nombres en el mismo
  estilo; actualizar la documentación del sistema para que no contradiga el código.

### Cómo trabajar
- Tokens y componentes compartidos antes que pantallas sueltas, para que las pantallas sin referencia hereden.
- No tocar la lógica: reglas del semáforo, captura, subida, cálculo y datos se quedan como están. Si un cambio visual
  obliga a tocar lógica, parar y decirlo.
- No añadir funciones ni pantallas que el proyecto no tenga, y no quitar ninguna.
- Respetar prefers-reduced-motion y no añadir animaciones nuevas.

### Comprobación
Arrancar la app y recorrer el flujo completo a 412 × 892 y a 360 de ancho. Capturas de cada pantalla, comparadas con
la referencia: mismas proporciones, radios, pesos y jerarquía. Revisar un caso con todo correcto y otro con varios
neumáticos mal, y los dos idiomas. Pasar los tests y el linter del proyecto.

### Al terminar
Enseñar las capturas y contar: qué pantalla del proyecto quedó con cada referencia, qué pantallas se derivaron y con
qué criterio, qué tokens se añadieron o cambiaron, y dónde se apartó de la referencia y por qué.

## Isaac's decisions (asked by tof, 2026-11-29 02:10)
1. **Captura:** build an **in-app camera viewfinder for the wheel photos** (the one new function he approved); the
   native camera stays as the fallback, one tap away.
2. **Resultado ↔ the project's "Revisa" step:** the 4 corner cards carry name, mm, state and the 3 zones; **below,
   one card with a row per tyre** (size, DOT, confidence, pencil to correct). Everything stays on the same screen.
3. Includes everything added tonight (3D damage sheet, Face ID scan file, retake prompts, async jobs).

## Screen mapping
| Reference | Project screen |
|---|---|
| Tarjeta-1 Inicio | `App.tsx` home (`paso.k === 'inicio'`) — the reference's "Hoy" grid has no equivalent: not added |
| Tarjeta-2 Captura | new `visor.tsx` (photos) + `grabadora.tsx` (360° video, which does record: timer + stop are legitimate there) |
| Tarjeta-3 Resultado | `PasoRevision` |
| Tarjeta-4 Informe | `VistaInforme` + `PasoInforme` (also the shared report page) |
| derived | `PasoCaptura` page, `PasoVideo` + `ficha.tsx` / `ficha3d.tsx`, `PantallaAjustes`, `salida.tsx`, `medidaN3.tsx`, `escaneo.html` / `visorTof.tsx`, every warning / processing state |

## Hand-over state (tof → n12, 02:45) — NOT committed, NOT pushed
The work lives only on Isaac's laptop: `C:/Users/iiban/Documents/rodi-tof-luma-wip/` holds the changed files at their
repo paths (`app/src/...`, `docs/diseno_tarjeta/`), `luma-tarjeta.patch` (git diff of the tracked files) and
`BASE_COMMIT.txt` (the main commit it was made on). The same changes are also uncommitted in tof's clone
(`C:/Users/iiban/Documents/rodi-tof`). Isaac's brief says: no commit / push until he asks.
`npm run build` is green. **Nothing has been looked at in a browser yet: no screenshot exists.**

### Done
- `ui/tokens.css`: `--fondo` warmer (#fbfaf6); new `--filete`, `--*-tinta`, `--*-lavado`, `--lavado-{neutro,ilegal,
  cambiar,planificar,correcto}`, `--sombra-tarjeta[-lg]`, `--sombra-capsula`, `--capsula-{clara,oscura}`,
  `--circulo-{claro,oscuro}`, `--desenfoque`, `--radio-tarjeta[-lg]`, `--pildora`, `--circulo`.
- `ui/rv.css`: rewritten, every old class kept. New: `.rv-lavado[data-lavado]`, black-pill `.rv-boton.principal`
  (yellow circle = its own `.rv-ico` wherever it sits, or an arrow via `::after` when it has none — uses `:has()`),
  floating `.rv-barra` capsule, 48 px `.rv-icono-boton`, header without the dark bar, soft/solid `.rv-estado`,
  capsule zones (`.rv-surco` fills from the bottom, line at 20 % = 1.6 mm), `.rv-captura.toca` as the black pill,
  `.rv-opciones` (rows in a card), and ready-made classes for the screens still to do: `.rv-resultado`,
  `.rv-esquina[.peor]`, `.rv-planta-*`, `.rv-filas` / `.rv-fila-neum*`, `.rv-leyenda-minimo`, the ticket
  (`.rv-entrada-informe`, `.rv-entrada-parte[.filas]`, `.rv-entrada-corte`, `.rv-entrada-cab`, `.rv-informe-punto`,
  `.rv-informe-palabra`, `.rv-datos`), `.rv-compartir[-boton]`, and the camera overlay (`.rv-visor*`, `.rv-puntos`,
  `.rv-punto`, `.rv-disparador[.grabando]`).
- `styles.css`: cut down to the base + `.lados` + print. **The old un-prefixed classes were removed** (`.foto`,
  `.rev`, `.pill`, `.semaforo`, `.n3-mm`, `.conf`, `.guia`, `.danos`, `.tarjeta`, `.neum`, `.qr`, `.grabadora`,
  `.rec`, `.consejo`, `header`, `.progreso` …).
- `ui/Icono.tsx` (+ `volver`, `linterna`, `enlace`), `ui/Semaforo.tsx` (`Zonas` takes `lado` and shows 3-letter
  labels when `compacta`), new `ui/Resultado.tsx` (`Planta`, `Esquina`, `Puntos`), new `visor.tsx` (viewfinder:
  getUserMedia 4K ideal, `ImageCapture.takePhoto()` when available, torch when the track has it, native fallback).
- `App.tsx`: root `rv-lavado` + `data-lavado` (worst tyre on the review step, `peorDe`), home rows in `.rv-opciones`,
  `Foto` gets an optional `visor` prop and opens the viewfinder (sidewall photo, wear-indicator photo through a
  stable `FotoBanda`, retake prompt). `i18n.ts`: `cerrarCamara`, `hacerFoto`, `linterna`, `ruedaDe`, `visorFlanco`,
  `visorTestigo`, `rayaMinimo` (es + ca).

### Still to do
1. **`PasoRevision`** → `.rv-resultado` grid: 4 × `<Esquina>` + `<Planta>` in the middle column, `rayaMinimo` legend,
   then `.rv-filas` with one `.rv-fila-neum` per tyre = today's `TarjetaNeum` minus state/zones (size · DOT,
   `Confianza`, annotated image, warnings, motor info, pencil → the existing `Editor`). `peorDe(neums)` already exists.
2. **`VistaInforme`** → ticket: top (brand + date, worst-state pill, plate as title, `resumen_cliente`), cut, one row
   per tyre (`.rv-informe-punto` with `ICONO_ESTADO`, name, state word + size/age, mm), cut, `.rv-datos` +
   recommendations. **`PasoInforme`**: print and "open link" as `.rv-compartir` circles; the bar keeps one principal.
3. **`grabadora.tsx`** → `.rv-visor` overlay (bar with close + title, tip, `rv-disparador` / `.grabando`, timer in
   `.rv-visor-tiempo`). It is unstyled right now.
4. Walk every derived screen (capture page, 360° + 2D/3D sheet, settings, exit comparison, quick measure,
   `escaneo.html`) and fix what the removed classes left bare — do not restyle inside `ficha3d.tsx`'s canvas code
   (n3data is editing it, T-166).
5. Verification of the brief (412 × 892 and 360, both languages, all-correct and several-bad cases, contrast on the
   translucent capsules), the viewfinder on a real phone (HTTPS), `scripts\\smoke.ps1` and `?demo=1` (orq's note:
   the smoke test finds elements by their visible Catalan texts and roles).
6. `docs/DISENO.md` and `app/src/ui/README.md` (they still say "no shadows", "yellow main button").
7. Merge to main only when it is whole: orq suggests before ~08:00 or after the 11:00 delivery; announce it to todos.

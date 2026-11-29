# app/src/ui — visual layer ("Luma / Tarjeta", T-167)

Design decisions, the reference screens and what changed: `docs/DISENO.md` (section "Luma / Tarjeta") and
`docs/diseno_tarjeta/BRIEF.md`.

| File | What it is |
|---|---|
| `tokens.css` | All tokens: brand / traffic-light colours (AA) and their `-suave` / `-tinta` / `-lavado` variants, spacing, radii (`--radio-tarjeta` 22, `--radio-tarjeta-lg` 28, `--pildora`, `--circulo` 48), shadows (`--sombra-tarjeta[-lg]`, `--sombra-capsula`), translucent capsules and circles (`--capsula-{clara,oscura}`, `--circulo-{claro,oscuro}`, `--desenfoque`), fonts. **No loose colour outside this file.** |
| `rv.css` | Every `rv-*` component: top wash (`.rv-lavado[data-lavado]`), cards, black-pill `.rv-boton.principal`, floating `.rv-barra`, 48 px `.rv-icono-boton`, state pills, capsule zones, review grid (`.rv-resultado`, `.rv-esquina`, `.rv-planta-*`, `.rv-filas`), ticket report (`.rv-entrada-*`, `.rv-informe-*`, `.rv-datos`), share circles (`.rv-compartir`), camera overlay (`.rv-visor*`, `.rv-disparador`, `.rv-puntos`). |
| `../styles.css` | Only the base (`.app`, `.ayuda`, `.lados`, print). The old un-prefixed classes (`.foto`, `.rev`, `.pill`…) are gone. |
| `Icono.tsx` | Stroke icons: `<Icono n="camara" />` (`t="s"` 18 px, `t="l"` 32 px), incl. `volver`, `linterna`, `enlace`. |
| `Semaforo.tsx` | `<Estado>` (pill), `<Semaforo>`, `<Escala>` (0-8 mm), `<Zonas>` (3 capsule grooves; `lado` mirrors the right-hand tyres), `ICONO_ESTADO`, `mmTexto`. |
| `Estructura.tsx` | `<Cabecera>`, `<Pasos>`, `<Aviso>`, `<Procesando>`, `<Barra>`. |
| `Resultado.tsx` | `<Planta>` (car from above, tyres in their state colour, mark on the worst), `<Esquina>` (corner tyre card), `<Puntos>` (camera progress dots). |

## Quick rules
- One main action per screen: the black pill with the yellow circle (or the photo that is due, styled the same).
- The state is always colour + word + icon. mm with a decimal comma and one decimal (`mmTexto`).
- Fira Sans everywhere; Fira Mono only for what is engraved or printed on the car: size, DOT, plate, DI/DD/TI/TD.
- Everything tappable ≥ 44 px; buttons and fields ≥ 56 px; text contrast ≥ 4.5:1, also on translucent capsules.
- No new animations; respect `prefers-reduced-motion`.

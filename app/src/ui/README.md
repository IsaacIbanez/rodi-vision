# app/src/ui — capa visual (T-009)

Diseño aprobado en Claude Design: enlaces y decisiones en `docs/DISENO.md`.

| Archivo | Qué es |
|---|---|
| `tokens.css` | Los tokens: colores (AA), espaciado, radios, fuentes. **Ningún color suelto fuera de aquí.** |
| `rv.css` | Los componentes `rv-*` del sistema de diseño (copia de su `bundle.css`). |
| `../styles.css` | Viste las clases que ya usa la app (`.principal`, `.foto`, `.rev`…) sin tocar su marcado. |
| `Icono.tsx` | 24 iconos de trazo: `<Icono n="camara" />` (`t="s"` 18 px, `t="l"` 32 px). Sustituyen a los emoji. |
| `Semaforo.tsx` | `<Estado>` (píldora), `<Semaforo>` (bloque grande), `<Escala>` (0–8 mm), `<Zonas>` (3 surcos). |
| `Estructura.tsx` | `<Cabecera>`, `<Pasos>`, `<Aviso>`, `<Procesando>`, `<Barra>`. |

## Estado
- Hecho solo con CSS (ya se ve): cabecera, pasos, botones, placa de matrícula, fotos por hacer, guía de la
  moneda, tarjetas de revisión, avisos, ficha de daños, informe, ajustes e icono del motor (D-019).
- Pendiente de tocar el marcado (archivos de pantalla, no de esta tarea):

| Dónde | Cambio | Componente |
|---|---|---|
| `reglas.ts` | `COLOR`: ilegal `#c8281e`, cambiar `#f26a1b`, correcto `#197a3e`; `COLOR_TEXTO`: cambiar y planificar `#1f2023` (AA) | — |
| `ficha.tsx` | `COLOR_MARCA`: nuevo `#c8281e`, agravado `#f26a1b` (texto `#1f2023`), ya `#5f6167` | — |
| `App.tsx` cabecera | sustituir `<header>` | `<Cabecera>` |
| `App.tsx` progreso | sustituir `.progreso` (añade «procesando» con rayas, D-017) | `<Pasos>` |
| `App.tsx` `TarjetaNeum`, `medidaN3.tsx` | `.pill` → `<Estado>`; texto «6.2 · 5.9 · 4.1» → `<Zonas compacta>`; `.semaforo` + `.n3-mm` → `<Semaforo>` + `<Escala>` + `<Zonas>` | `Semaforo.tsx` |
| `i18n.ts` y marcado | quitar emoji (📷 🎥 🖨 📱 🚗 📏 ✏️ ⚠ ⏱ ↺ ⚙) y poner `<Icono>` | `Icono.tsx` |
| pantallas | acción principal dentro de `<Barra>` al final de la pantalla | `<Barra>` |

## Reglas rápidas
- Un solo elemento amarillo tocable por pantalla: el botón `principal` o la foto que toca.
- El semáforo lleva siempre color + palabra + icono. mm con coma y un decimal (`mmTexto`).
- Fira Mono solo para lo grabado en el coche: medida, DOT, matrícula, DI/DD/TI/TD.
- Todo lo que se toca mide ≥ 44 px; botones y campos, 56 px.

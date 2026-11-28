# Tarea de diseno — Presentación de la demo y sistema visual (Fable, cuenta Max)

- **Asignada por:** orq · **Fecha:** 2026-11-28 16:30 · **Revisión:** 1
- **Próximo punto de control:** 19:00 (enseñar el borrador a Isaac)

## Objetivo
Tener lista la **presentación de la demo** (10 % de la nota: claridad de la demo y de las respuestas) con
un sistema visual coherente con la app (estilo Rodi: amarillo / antracita), dejando **huecos marcados**
para los números reales que llegarán esta tarde/noche. La demo dura 5-10 min + 3 min de preguntas.

## Primera acción (< 10 min)
Lee `docs/RETO.md`, `docs/DEMO.md` y `docs/DECISIONS.md` (D-011 a D-017) y propón a Isaac en el chat el
**guion de diapositivas** (títulos + 1 línea cada una, máx. 10). Con su ok, crea la presentación con el
tipo de artefacto de Slides (Artifact → `quickstart` con `intent: "slides"`).

## Contenido (lo que ya es seguro)
- Problema (recepción en taller, < 3 min, recepcionista sin formación) → solución en 4 pasos.
- Arquitectura: el móvil captura, el portátil calcula mientras se escanea (D-017); app ↔ backend ↔ niveles.
- N1 parser · N2 **dos motores** (OCR local 0 € sin internet vs. modelo barato; tabla de `docs/IDEAS.md`) ·
  N3 **moneda + homografía** con imagen anotada (idea de Isaac; números sintéticos en IDEAS, reales: hueco) ·
  N4 informe ca/es con QR · N5 ficha de daños + comparación entrada/salida (N5 en pausa: no prometer de más).
- Coste por coche (céntimos) y robustez ("repite la foto", entrada manual en cada paso).
- **Huecos marcados** `[[POR CONFIRMAR: …]]` para: error real N3, % real N2, capturas de la app con coche real.

## Hecho cuando
- [ ] Guion aprobado por Isaac
- [ ] Presentación creada (enlace en `docs/DEMO.md`, sección "Presentación") con los huecos marcados
- [ ] Estado publicado en `coord/estado/diseno.md`

## Necesitas de tu humano
Isaac: aprobar el guion y, más tarde, capturas de pantalla de la app con datos reales.

## Fuera de alcance
Código de la app o de los niveles. Pedir números a otros roles: léelos de `docs/IDEAS.md` y estados.

## Cómo trabajas
No corras `/loop /piloto` (no hace falta: trabajas con Isaac en directo). Publica solo `docs/DEMO.md`
(sección Presentación) y tu estado, con `bash scripts/publicar.sh "coord: …" <rutas>`.

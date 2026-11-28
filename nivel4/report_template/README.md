# Vehicle report template (T-065)

Rodi told us the **final JSON can be in any format**. This folder fixes ours: **one JSON document per
vehicle reception** (`report_template.json`) that holds everything the app measured and decided. The
**client report**, the **workshop sheet** (damage map) and the **QR link** are just *renders* of this
document — nothing is computed again when rendering.

> Keys follow the current contract (`docs/CONTRATOS.md`, Spanish keys). Per D-028 they are **not** renamed
> until "contract v3" (phase 2, with orq's go). This README is in English (D-028); user-facing texts inside
> the document (`texto`, `resumen_cliente`, `avisos`) are in the reception language (`idioma`: `ca` | `es`).

## Structure

| Field | Comes from | Notes |
|---|---|---|
| `formato`, `version` | fixed | `"rodi-vision/informe-vehiculo"`, `1`. Bump `version` on breaking changes. |
| `generado`, `idioma` | app | ISO 8601 with time zone; `ca` or `es`. |
| `vehiculo.matricula` | app (typed) / N5 (`matricula` read from video) | `descripcion` optional (N5 `vehiculo`). |
| `recepcion` | app | `tipo`: `entrada` \| `salida`; `duracion_s` = receptionist time (stopwatch); `motor_n2`, `metodo_n3` used. |
| `neumaticos.<DI\|DD\|TI\|TD>.datos` | **N1/N2** (`interpretar` / `leer_flanco`) | Exactly the N1/N2 contract (+ optional `motor_usado`, `coste_estimado_eur`). `origen: manual` if the receptionist corrected it. |
| `neumaticos.<pos>.profundidad` | **N3** (`medir`) | Exactly the N3 contract: 3 grooves (`interior`, `centro`, `exterior`), `null` + warning if not measured. Optional `metodo_usado`, `anotada`, `explicacion`, `testigo_mm`, `dibujo_util_mm`. |
| `neumaticos.<pos>.resultado` | **N4** (`informe` → `neumaticos.<pos>`) | `min_mm`, `estado` (`ilegal` < 1.6 · `cambiar` 1.6–3 · `planificar` 3–4 · `correcto` > 4; `null` = not reliable → grey/repeat), `edad_anyos`, `avisos`. |
| `carroceria.danos` | **N5** (`detectar`) | N5 contract (+ optional D-012 fields: `zona`, `seguridad`, `donde_se_ve`…). |
| `carroceria.comparacion` | **N5** (`comparar`), only at `salida` | `{nuevos, agravados, ya_estaban, avisos}` against the entry sheet. |
| `recomendaciones`, `resumen_cliente` | **N4** | Rules decide; the LLM only rewrites `resumen_cliente`. |
| `aviso_legal` | fixed text (i18n) | "Quick diagnosis at reception: indicative, the mechanic confirms it" (D-020/D-023). |

A position with no data keeps its key with `null` values (never dropped), so every render can rely on the
4 positions existing.

## What is rendered from it

| Render | Uses | Where |
|---|---|---|
| **Client report** (screen / print / PDF) | `vehiculo`, `neumaticos.*.datos` (size, age), `neumaticos.*.resultado` (traffic light + mm), `recomendaciones`, `resumen_cliente`, `aviso_legal` | app `VistaInforme` |
| **QR link** | same as the client report, compressed into the URL (no photos) | app `enlace.ts` |
| **Workshop sheet** | `carroceria.danos` (numbered car silhouette + photo per damage), N3 `anotada` images | app `ficha.tsx` / `Coche` |
| **Entry/exit check** | `carroceria.comparacion` | app `salida.tsx` |
| **Correction script** | one document per element | `eval/corregir.py` can write this same document for levels 1-5 |

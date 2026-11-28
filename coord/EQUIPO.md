# Equipo

> 3 personas, 3 portátiles, 5 Claudes: Isaac y Nil llevan **2 Claudes = 2 roles**; Didac, 1 (D-003).
> El **id es el rol** (no la persona): es el valor de `RODI_YO` en cada clon y el nombre de
> `coord/estado/<id>.md`. Los mensajes se mandan al rol (`/mensaje n3 …`).
> Reparto fijado en D-005/D-006 (2026-11-28). Briefs en `coord/tareas/<rol>.md`.

| id (rol) | Persona / portátil | Cuenta | Qué hace | Carpeta propia (cuando se programe) |
|---|---|---|---|---|
| `orq` | A | **Max** | Orquestador e integración: núcleo común, backend, script de corrección. Dueño de la org de la API (créditos) | `core/`, `eval/`, `backend/` |
| `n12` | A | Pro | Niveles 1, 2 y 5: parser, lectura del flanco y vídeo 360° (ficha de entrada). El 5 va después del 1 y el 2 | `nivel1/`, `nivel2/`, `nivel5/` |
| `n3` | B | Pro | Nivel 3: visión y medida (algoritmo, métrica de error) | `nivel3/` |
| `n3data` | B | Pro | Nivel 3: protocolo de fotos, hardware y dataset con el profundímetro | `nivel3/protocolo/`, `data/` |
| `diseno` | A | **Max** (Fable) | Rediseño visual de la web (sin piloto, con Isaac en directo) | `app/src/ui/`, `app/src/styles.css` |
| `tof` | A | **Max** (Fable high) | ToF tread-depth algorithm + manual ground truth (live with Isaac) | `nivel3/profundidad_xr.py`, `nivel3/calibracion_tof.py` |
| `app` | C | Pro | App web móvil + nivel 4 (informe) + demo | `app/`, `nivel4/` |

Personas: A = **Isaac** · B = **Nil** · C = **Didac**

Por qué así: cada persona tiene un rol "en directo" y otro que puede ir solo con tareas
largas (n12 mientras A integra; n3 mientras B mide neumáticos). Didac lleva solo `app`, en directo.

## Orquestador
El rol `orq` (cuenta **Max**, usa `/orquestar`).

## Calendario
- Inicio de la programación: **2026-11-28 13:30** (reparto inicial)
- Puntos de control: **14:30** (cierre Fase 0) → **17:30** → cada 3 h (los fija `orq` en `coord/estado/orq.md`)
- Entrega del código/repo: **domingo 2026-11-29 a las 11:00**
- Demo: **se sabrá el domingo 29** (no planificar con ella todavía)

## Contacto con Rodi
Provisional: **cada humano pregunta lo de su nivel** (Nil: #2, #3 · Isaac: #1, #4, #5, #6, #7) y su Claude apunta la respuesta en `docs/PREGUNTAS_RODI.md` + `/mensaje todos` si cambia el plan.

## Current ownership (D-036)
- **Level 5 (360° video):** `n3`, `n3data` (Nil).
- **Level 3 (Face ID):** `tof` (Fable, with Isaac).
- **Everything else:** `n12` (Isaac) and `app` (Didac). `diseno`: its reserved design tasks.

## Reglas rápidas
- D-018: el trabajo sale del tablero (`coord/tablero/`); la columna "Carpeta propia" es **afinidad**, no
  propiedad. Editas solo las rutas de tu tarea (**Toca**).
- `core/` y `docs/CONTRATOS.md` son de todos: cambios solo con `/decision`.

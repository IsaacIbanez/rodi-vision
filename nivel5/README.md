# nivel5/

- **Owners:** `n3` and `n3data` only (D-036; edited through the board task that lists it in **Toca**, D-018).
- **What lives here:** 360° video of the car → located damages (Gemini over the whole video). Not local-first
  yet (D-032, see `docs/LOCAL.md`): offline it answers "anota los daños a mano".
- **Contract:** `nivel5.api.detectar(ruta_video) -> {"danos": [...], "avisos": [...], "matricula"?}`. Public
  names, JSON keys and part names stay in Spanish (D-028 phase 2).

## Post-processing (`nivel5/postproceso.py`, T-108/T-092)
`detectar()` ends with `limpiar(danos)`: canonical part names, merge of duplicates (same part and side ≤ 3 s, 6 s
for `falta_pieza`, or adjacent parts of the same side with the same type; `otro` is never merged; order kept) and a
"deformation or reflection?" Flash-Lite second look at each `abolladura`/`golpe` on its saved frame (cached; kept as
is when there is no key or no frame). **`RODI_N5_SIN_VERIFICAR=1` turns that check off** (0 extra calls).
On Rodi's 5 videos: real-or-plausible detections 66 % → 75 %, strict recall 7/9 unchanged; latency of `/api/n5`
on sergi.mp4 with a cold cache: 45 s with the check, 42 s without (`data/rodi/nivel5/auditoria/README.md`).

## Without the AI service: no key, quota exhausted, no network (T-130)
`detectar()` never raises (so `/api/n5` never answers 500) and always returns the contract JSON plus three root
status fields, so the app can tell **"analysis unavailable"** from **"the car has no damages"**:

| field | values |
|---|---|
| `analisis` | `completo` (every frame batch answered) · `parcial` (some batches or the whole-video pass failed; what was found is kept) · `no_disponible` (nothing was analysed: `danos` is empty but this is NOT "no damages") |
| `motivo` | only when not `completo`: `sin_cuota` (daily free quota used up) · `sin_clave` (no API key / library) · `sin_conexion` (network) · `video_ilegible` · `error` |
| `motor_usado` | `gemini` (or the provider used) · `ninguno` |
| `tiempo_s` | seconds of the whole call |

With no key / no quota the answer comes in about the time of the frame extraction (~3 s on Rodi's videos): since
T-124 `core.llm` fails at once instead of retrying. The first `avisos` line says why, in Spanish, for the
receptionist. **Answers in the LLM cache are read before any key or quota check**, so the videos of the demo cache
bundle (`nivel5/cache_demo`, T-128) answer normally (`completo`) with no key, no quota or no network.

Environment switches:

| variable | default | effect |
|---|---|---|
| `RODI_N5_MODO` | `frames` | `video` = old single whole-video pass for damages |
| `RODI_N5_LOTE` | `6` | sampled frames per model call (changing it invalidates the cache bundle) |
| `RODI_N5_HILOS` | `4` | parallel model calls (free tier: keep the per-minute rate low) |
| `RODI_N5_PLAZO_S` | `90` | the frame pass gives up after this; late batches count as failed (`parcial`) |
| `RODI_N5_SIN_VERIFICAR` | off | `1` = skip the "deformation or reflection?" check of dents/knocks |
| `RODI_N5_MEJORA` | off | `1` = brighten dark/wet frames before sending them (T-112; measured: no recall gain) |
| `RODI_LLM_CACHE` | `1` | `0` = never read/write the LLM cache (never on bulk runs: it spends quota) |

## How to record
One full walk-around at a steady pace (20-60 s, 720p is enough), starting anywhere: Gemini returns the
`recorrido` (which view is seen in each segment), as Rodi's sheets declare it. `lado` comes from the part;
the walk-around only fills the side of `techo`/`otro` and warns if it contradicts the part.

## Closed list of parts (`pieza`)
Always one of these (if nothing fits, `otro`). The words `delanter`/`traser` + `izquierd`/`derech` are in the
name so the app can place the dot on the car silhouette.

| Side | Parts |
|---|---|
| delante | `parachoques_delantero`, `capo`, `parabrisas`, `rejilla`, `faro_delantero_izquierdo`, `faro_delantero_derecho` |
| detras | `parachoques_trasero`, `maletero`, `luna_trasera`, `piloto_trasero_izquierdo`, `piloto_trasero_derecho` |
| izquierda | `aleta_delantera_izquierda`, `aleta_trasera_izquierda`, `puerta_delantera_izquierda`, `puerta_trasera_izquierda`, `llanta_delantera_izquierda`, `llanta_trasera_izquierda`, `cristal_delantero_izquierdo`, `cristal_trasero_izquierdo`, `retrovisor_izquierdo`, `estribo_izquierdo` |
| derecha | `aleta_delantera_derecha`, `aleta_trasera_derecha`, `puerta_delantera_derecha`, `puerta_trasera_derecha`, `llanta_delantera_derecha`, `llanta_trasera_derecha`, `cristal_delantero_derecho`, `cristal_trasero_derecho`, `retrovisor_derecho`, `estribo_derecho` |
| depends on position | `techo`, `otro` |

## Extra fields (outside the contract, optional) — aligned with Rodi's sheets
Root: `matricula` ("1543 LBN"), `vehiculo` ("Renault Clio V (azul)"), `recorrido`
([{"vista": frontal|trasera|lateral_izquierdo|lateral_derecho|techo|detalle, "t_ini", "t_fin"}]).
Per damage:
- `zona`: text as in the sheet ("Paragolpes delantero, esquina izquierda").
- `descripcion`: the sheet's "Desperfecto".
- `seguridad`: alta (≥0.85) · media-alta (≥0.7) · media (≥0.5) · media-baja (≥0.3) · baja.
- `t_ini`, `t_fin` (s) and `donde_se_ve` ("0:10-0:13").
- `vistas`: how many times the model listed it before duplicates were merged.
- `frame`: `frames/<id_video>/<nn>_<tenths>.jpg` (file in `data/cache/nivel5/<id_video>/`, sharpest frame
  within t ± 0.4 s; the backend serves it at `/frames/...`).
Types (D-012): rayon, golpe, abolladura, rotura, llanta_rascada, picotazo, pintura, optica_opaca, falta_pieza, otro.

## Evaluation
`python -m nivel5.evaluar` (own `danos.csv`) or `python -m nivel5.evaluar --dir data/rodi/nivel5` (Rodi's sheets).
- Fair score on Rodi's videos against the audited truth: `py -3 data/rodi/nivel5/auditoria/extras.py` (LLM cache)
  then `py -3 data/rodi/nivel5/auditoria/puntuar.py` (strict / lenient recall, precision, side).
- Own videos: record with `nivel5/protocolo/PROTOCOLO_VIDEO.md`, then `py -3 nivel5/protocolo/puntuar_propio.py`
  (per video, plus the entry/exit tape check).

## Isaac's street car (T-197, 2026-11-29): night, street lamps, many real damages
`data/propio/nivel5/xsara_entrada.mp4` / `xsara_salida.mp4`: two walks round the same silver Xsara, nothing changed
between them. Truth by eye in `data/propio/nivel5/danos.csv` (9 damages per video: rear bumper scrapes ×2, front
bumper scrape + bent plate, clear-coat peel on the front-left and rear-right wings, dent on the front-right wing,
both headlights hazy). Score: `py -3 nivel5/protocolo/puntuar_propio.py`.

| xsara, cheap model | found / truth (entry · exit) | correct / detections | "new" at the exit (must be 0) |
|---|---|---|---|
| before | 5/9 · 0/9 | 3/16 · 0/9 | 8 |
| after causes 1-4 | 8/9 · 7/9 | 8/12 · 6/11 | 1, flagged `sin_confirmar` (0 confirmed) |
| + rim check (5) | **8/9 · 7/9** | **8/10 · 6/10** | **0** |

What was wrong, in the order it was found:
1. **Batch answers as a list.** On these videos the model answers every frame batch as a LIST of objects (one per
   frame, or a list with one object) instead of one object. Read as a bare list of damages, each object became an
   empty damage on part `otro` and the real damages inside were lost (`_partes_lote`).
2. **Left / right.** The model's "front of the car on the left / right of the image" is wrong on close night
   frames, and both videos came out with the sides swapped. The side of a lateral stretch now comes from the
   **walking direction** — optical flow of the car in the middle of the picture, computed while sampling
   (`_muestrear(giro=)`; 76-97 % of the frame pairs agree on the sign on 7 videos) — plus the nearest front or
   rear view, which the model does tell apart: rear → (car slides to the right of the image) → LEFT side → front →
   RIGHT side, the other way round for the other direction (`_lado_por_giro`). A front/rear view between two
   lateral batches splits the stretch (they used to merge within 4 s into one side). When the direction is not
   clear the old vote is used.
3. **A rejected dent took a real scrape with it.** Same part, same seconds: the scrape was merged into the knock,
   and the "deformation or reflection?" check then dropped both. The merged damage remembers the scrape
   (`alternativa`) and becomes it when the dent is rejected.
4. **"Only at the exit" is not "new".** Two passes over the same car never report the same subset. `comparar`
   now looks every candidate up in the entry frames of the **same place** (same side, same fraction of the walk,
   mirrored when the two walks go opposite ways; `tramos.json` next to the sampled frames): seen there → already
   there (`visto_en_entrada`); clearly absent → new; cannot tell → still new, flagged `sin_confirmar` (nothing is
   hidden). A strip of tape painted on a door of the exit video is reported as new. Needs both videos' frames in
   the server's cache and the model; without them `comparar` behaves exactly as before.

5. **Rim scuffs nobody can see.** `llanta_rascada` was the most repeated invention: wheels seen from far, dark
   or blurred (3 on this car at night; 3 of the 4 rim reports on elisenda were "not discernible" in the audit).
   They now get a second look like dents do, with their own question — are the marks on the rim edge clearly
   visible in this frame? (`postproceso.PROMPT_CHECK_RIM`, one cheap call, cached; no key or no frame → kept).
   It rejects those 6 and keeps the only real one (elisenda's front-right rim, a close-up).

Rodi's five videos on the demo cache bundle, old code vs new: strict 9/9, lenient 20/27, sides right 19/20 —
identical; correct detections 20/27 → 20/24 (one duplicate less on jordi — the same missing hubcap reported on
both sides — and the three rims of elisenda). `cache_demo check`: ALL OK on a cache that has the four rim answers;
the bundle in git was exported before them, so a demo server asks them live (with a key) or keeps the rims (without).
Still missed: the dent on the front-right wing (both videos on my runs; found once in a run with another key) and
the rear-right peel in the darker video. Still invented: a door and a sill scrape, a grille "break".
All of this is tuned on two NIGHT videos; the daylight lap of the same car (HUMANOS T34) is scored next.

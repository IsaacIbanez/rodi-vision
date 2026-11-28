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

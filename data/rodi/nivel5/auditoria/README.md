# N5 ground-truth audit (T-103, n3data)

Rodi's sheets list 29 damages, but many are marked "possible" by Rodi itself and are not discernible in the
720p/464p phone videos. This folder grades each one so Level 5 can be measured fairly.

- `verdad.csv` — one row per damage of `../danos_rodi.csv` + `veredicto` (`visible` / `ambiguous` /
  `not_visible`), `como` (`seen` = checked on frames at its timestamps, `sheet` = only from the sheet's own
  confidence) and a note.
- `*_hoja.jpg` — contact sheets: 3 frames (start / middle / end of its time range) per damage. Regenerate with
  `py -3 data/rodi/nivel5/auditoria/hojas.py`.

**Result:** 9 clearly visible · 18 ambiguous · 2 not visible. angel and bea have **no clearly visible damage**
(wet car / dark car under red parking light; the sheets say "may be dirt", "may be the door design").
Suggested scoring: recall on the 9 `visible` (strict), recall on `visible + ambiguous` (lenient), and
detections outside the sheet reviewed by eye before calling them false positives.

## Review of the detections not matched to the sheet (`extras.csv`, `extras_hoja.jpg`)
`extras.py` re-runs `nivel5.api.detectar` (frame mode, commit b2b4893) on the 5 videos **from the LLM cache only**
(0 requests) and lists every detection; the 25 that a strict name+time match does not pair with the sheet were
reviewed by eye on their frame:

| verdict | n | notes |
|---|---|---|
| real (sheet damage under another name/time) | 7 | "parachoques" vs sheet "paragolpes", same damage a few seconds away |
| real, wrong side | 1 | elisenda rear-RIGHT wing reported as rear-left |
| plausible (real, not in the sheet) | 5 | old Mégane: faded door paint, boot/rear-bumper scratches; sergi rear-door marks |
| ambiguous | 6 | rim edges and dark/low-res panels |
| duplicate | 1 | jordi missing hubcap reported as wheel AND front wing |
| **false positive** | **5** | angel ×2 (wet car), elisenda front bumper ×2 and left door (reflections on white paint), jordi roof dent |

So only ~5 of the 25 are true false positives; all come from **reflections / water on glossy paint read as dents
or knocks**.

## Fair score (`puntuar.py`, T-107) — detectar() at commit b2b4893, frame mode, Flash-Lite
| video | strict (visible) | lenient (visible+ambiguous) | real/plausible detections |
|---|---|---|---|
| angel.mp4 | 0/0 | 0/2 | 0/2 |
| bea.mp4 | 0/0 | 0/2 | 0/1 |
| elisenda.mp4 | 3/3 | 5/6 | 4/9 |
| jordi.mp4 | 2/4 | 7/10 | 13/17 |
| sergi.mp4 | 2/2 | 5/7 | 6/6 |
| **total** | **7/9 (78 %)** | **17/27 (63 %)** | **23/35 (66 %)** |

Side right among the found ones: 14/17 (82 %). Re-run after a new `detectar()`: `extras.py` (cache) then `puntuar.py`.

## Precision post-processing (`nivel5/postproceso.py`, T-108) — before / after
`limpiar_todo.py` applies `limpiar()` (canonical names → duplicate merge → Flash-Lite "deformation or reflection?"
check of each dent/knock on its frame, 9 cached calls) to the same detections; `puntuar.py limpio` scores it.

| | strict (visible) | lenient | real/plausible detections | detections |
|---|---|---|---|---|
| before (`deteccion`) | 7/9 (78 %) | 17/27 (63 %) | 23/35 (66 %) | 35 |
| **after (`limpio`)** | **7/9 (78 %)** | **17/27 (63 %)** | **21/28 (75 %)** | 28 |

Dropped: angel ×2 and elisenda left-door dents (reflections/water), bea door dent (ambiguous), 3 duplicates
(jordi hubcap on wheel+wing, sergi repeated rear/door reports). Still wrong: elisenda front-bumper knock and jordi
roof dent (the check says "deformation"). Strict recall unchanged.

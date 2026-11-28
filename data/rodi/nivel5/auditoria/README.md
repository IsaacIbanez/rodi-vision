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

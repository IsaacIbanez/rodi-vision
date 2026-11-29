# ToF dataset — capture protocol and ground truth (role `tof`, T-081)

**Rule: every scan is taken the same way.** If a scan breaks one of the fixed conditions, write it in the note.

## Fixed conditions (never change between scans)
| | |
|---|---|
| Phone | **resting on something** (box / pile of books), never hand-held. Do not touch it while it records. |
| Distance | **iPhone TrueDepth (`tof-ios`): 25-30 cm** (below ~20 cm it returns nothing). Android ToF / web tool: 20 cm. Check with a ruler; the tool shows the centre distance. |
| Angle | camera **perpendicular** to the tread, the tread filling the centre of the image. |
| Orientation | grooves **vertical** on screen (phone in portrait), **outer sidewall on the RIGHT**. |
| Light | indoors or shade. **No direct sun** on the tread (the ToF works in infrared). |
| Tread | brushed clean and dry; same spot that was measured by hand (mark it with chalk). |
| Height | **camera at the height of the wheel centre** (phone standing on a 15-20 cm box). From the floor it sees the tread obliquely from below (R01_DI_td_r1). |
| Amount | `tof-ios`: **20 frames** (60 adds nothing: the noise is a static pattern, not temporal; 17 MB vs 6 MB). `tof-android`: **100 frames**. Web tool (`escaneo.html`): **10 captures**. 3D scanning app: one slow pass, export **PLY point cloud**. |
| Repeats | **3 scans per tyre**, lifting and re-placing the phone between them (`_r1`, `_r2`, `_r3`). |

## Order of a session (≈ 15 min)
1. **Calibration targets** (once per session; matte, light-coloured objects on a table; note = truth in mm):
   | label | target | note |
   |---|---|---|
   | `CAL_flat` | bare table | `flat` |
   | `CAL_step` | a book / box of known thickness lying on the table, edge in the centre | `step 12.5` |
   | `CAL_slot15`, `CAL_slot10`, `CAL_slot8`, `CAL_slot5` | two objects of the SAME thickness (ideally 3-8 mm: notebooks, cardboard piles) with a straight gap of 15 / 10 / 8 / 5 mm between them, gap vertical on screen | `slot 15x6` (width x depth) |
   Measure thickness and gap with a caliper or a ruler (± 0.5 mm) and write what you measured, not what you intended.
   No caliper: **bank cards are 0.76 mm thick** — two piles of 4 cards = a 3.0 mm deep slot (close to a worn groove),
   two piles of 8 = 6.1 mm; a pile of 5 on the table = `step 3.8`.
   Stand (Nil's idea): an upside-down cup / box resting on the tyre holds the phone still at a fixed distance.
2. **Tyres**: label `R03_DI_r1` … (tyre id, wheel, repeat). For each tyre, the manual truth goes in `medidas.csv`.
3. Copy the files here and run the two commands below.

## Manual ground truth → `medidas.csv`
`archivo,zona,mm_real,metodo,notas` — one row per groove (`zona` = interior | centro | exterior) or per calibration
value (`zona` = flat | step | slot | slot_width). `archivo` = file name without `_r1/_r2/_r3` is NOT enough: one row per
file. `metodo`: `gauge` (tread depth gauge, 3 readings, write the median), `caliper`, `ruler`, `estimate` (by eye —
not usable to measure the error, only as a sanity check).

## Evaluate (always the same commands)
```
py -3 nivel3/protocolo/validar_tof.py data/propio/nivel3/tof    # pre-check of the files (n3data)
python -m nivel3.calibracion_tof data/propio/nivel3/tof      # targets: bias / MAE table
python -m nivel3.profundidad_xr  data/propio/nivel3/tof      # tyres: 3 grooves per file vs medidas.csv
```

## What we have
| file | tool | verdict |
|---|---|---|
| `R01_DI.json`, `R02_DI.json` | escaneo.html (WebXR / ARCore, Samsung Internet), hand-held | ARCore's **smoothed** depth, 160×90. Same 2 mm cell varies ~6 mm between captures in the world frame; grooves "found" in 9 of 38 captures at random places. **Not usable for mm.** |

## iPhone TrueDepth: what the first real capture says (2026-11-28, `R01_DI_td_r1`)
- The 3 grooves are located to the mm (-33 / +2 / +38 mm) and the reading repeats across sub-bursts, but the sensor
  reads the groove at ~2/3 of its depth: **3.8 / 3.4 / 3.5 mm read vs 5.5 mm by caliper**. Not a stacking artefact
  (grooves aligned within ±1 mm along 150 mm); temporal noise 0.6 mm, static spatial pattern ~1.5 mm at ~10 mm scale.
- `profundidad_xr.TRUEDEPTH_GAIN` (real / read) corrects it; today it rests on **1 tyre** → results are flagged
  "orientativa" and capped at confidence 0.5. To make it a real calibration we need **tyres with different depths**
  (the other wheels of the car, a worn tyre): caliper truth in `medidas.csv`, then
  `python -m nivel3.profundidad_xr --gain data/propio/nivel3/tof` (prints the gain and the leave-one-tyre-out error).
- Same day, 3 more captures of the same tyre, frontal at 18-19 cm (`R01_DI_td_r2…r4`): read 3.6-4.3 mm. The gain from
  r1 alone (1.54) gave **+0.5 mm bias, MAE 0.5 mm** on them (first out-of-sample check, same tyre). Refit on the 4
  captures: **gain 1.44, MAE 0.29 mm, worst groove +0.7 mm**; repeatability of one groove across captures ±0.3 mm read.
  Still ONE tyre and ONE depth (5.5 mm): nothing here proves the gain holds on a worn tyre.
- Second tyre (`R02_NEW_td_r1`, new, 4 narrow grooves, caliper 4.6 mm): the fixed gain read it at **3.4 mm (-1.2)**:
  narrow grooves are attenuated more (read 2.6 of 4.6 mm, width at half depth 6.5 mm, vs 3.9 of 5.5 at 11 mm).
  Replaced by a width-aware correction, `real = P * (1 + W0 / FWHM)` with `TRUEDEPTH_W0 = 4.7` (1 parameter), and
  per-frame measurement (that capture was taken with the phone moving). **2 tyres, 5 captures, 15 grooves: MAE
  0.27 mm, 13 of 15 within 0.5 mm, worst +1.0 mm; leave-one-tyre-out MAE 0.35 / 0.24 mm.** Still only two tyres and
  no worn one (< 3 mm): flagged "orientativa" until a third tyre confirms it.
- **2026-11-29 00:10 — the 0.27 mm figure above does not survive two more captures.** `R03_C_td_r1` (4.6 mm by
  caliper, wide grooves) reads 4.3 / 4.6 / 4.4 raw → **6.4 / 6.9 / 6.6 corrected (+2.0 mm)**; `R01_DI_td_r5` (5.5 mm, tyre R01
  again, confirmed) reads 4.2 / 3.9 / 4.3 raw → 6.3 / 5.9 / 6.4 (+0.7). The 5.5 mm tyre and the 4.6 mm tyre R03
  have the same groove width (~9.5-11 mm at half depth), the same profile shape (width at 75 % / 25 % of the peak =
  0.51-0.59 in both) and readings in the WRONG order, so no correction built on the profile can give both. All 4 sets,
  code unchanged: errors from -0.6 to +2.3 mm; refit on everything MAE 0.64 mm, leave-one-tyre-out 0.2-1.7 mm.
  Open: is the R03 label from the scanned spot? does the sensor saturate around 4-4.5 mm in a 10 mm groove? → slot
  targets (two card piles, 10 mm gap, 4 / 6 / 8 cards) answer it without depending on tyre labels.
- 00:15: `R04_D_td_r1` renamed `R01_DI_td_r5` (Isaac: it is the first tyre). So 3 tyres: R01 (5.5 mm, 5 captures, reads
  3.5-4.4), R02 (4.6, narrow, reads 2.5-2.7), R03 (4.6, reads 4.3-4.6). R03 is the only one off (+2 mm).
- 00:35: second capture of R03 (`R03_C_td_r2`, 18 cm, nothing else in the frame): reads 4.7 / 5.0 / 4.3 → the deeper
  reading of R03 is repeatable (2 captures: 4.3-5.0) against R01 (5 captures: 3.5-4.4). The sensor ranks R03 ~0.5 mm
  DEEPER than R01; the caliper labels say 0.9 mm shallower (4.6 vs 5.5). With the labels swapped one gain of ~1.18
  would fit both wide-groove tyres within ~0.4 mm — to be settled by measuring both tyres again, one after the other.

## Where the Face ID route stands (2026-11-29 01:07) — read this, the history above is superseded
- **Measurement verified on a ray-cast tyre** (grooves of known depth, tests in `nivel3/test_profundidad_xr.py`): with
  an ideal sensor the reading is the depth (±0.15 mm) at tilt 30°, yaw 20°, roll 15°, 19-23 cm. Hand-held is fine.
- **Correction now comes from the simulated sensor, not from tyre labels** (`TRUEDEPTH_K`): blur 2.25 mm + 1.3 mm
  speckle; wide grooves ×1.04-1.10, narrow ones up to ×1.78 (flagged, confidence 0.4).
- **Real tyres, caliper truth:**

  | tyre | caliper | captures | result | error |
  |---|---|---|---|---|
  | R02 (narrow grooves) | 4.6 | 1 | 4.5-4.7 | -0.1 … +0.1 |
  | R03 (wide) | 4.6 | 2 | 4.7-5.4 | +0.1 … +0.8 (mean +0.4) |
  | R01 (wide) | 5.5 | 5 | 3.6-4.8 | **-0.7 … -1.9 (mean -1.3)** |
- **R01 is open.** A 5.5 mm groove of that width would read ~5.2 through this sensor; R01 reads 3.5-4.4 in every
  capture. Either its label is not the scanned tread (a vernier misread of exactly 1 mm would do it) or its grooves
  have something the sensor does not see (a narrow channel at the bottom). The previous empirical gain was fitted
  to that label and made R03 read 6.4-7.3 mm. Settled only by measuring R01 again or by the card-slot targets.
- The route errs on the safe side by construction (it cannot read deeper than the groove is, apart from +0.4 mm
  of noise bias on wide grooves).

### Update 2026-11-29 01:34 — agreed gain for wide grooves (Isaac)
R01 was captured twice more (7 captures in all, label 5.5 mm confirmed): it always reads 3.3-4.8 (mean 3.95). With
both labels firm the sensor reads the 5.5 mm tyre below the 4.6 mm one, so the wide-groove factor is now the
least-squares gain of those two tyres, **1.18** (a floor on the simulated table; narrow grooves unchanged):

| tyre | caliper | captures | mean error | worst groove |
|---|---|---|---|---|
| R01 (wide) | 5.5 | 7 | -0.86 | -1.5 |
| R03 (wide) | 4.6 | 2 | +0.78 | +1.3 |
| R02 (narrow) | 4.6 | 1 | +0.03 | 0.1 |

Published accuracy stays "about ±1 mm, orientative". Why the two wide-groove tyres read in the wrong order is still
unknown; a real fix needs a cue the depth map does not have (or the card-slot targets to see the sensor's response).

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
| Amount | `tof-ios`: **60 frames**. `tof-android`: **100 frames**. Web tool (`escaneo.html`): **10 captures**. 3D scanning app: one slow pass, export **PLY point cloud**. |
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

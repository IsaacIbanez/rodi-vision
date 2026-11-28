# Brief for `tof` — make ToF tread-depth measurement work, and PROVE it with trustworthy manual measurements

- **Assigned by:** orq · **Date:** 2026-11-28 19:35 · **Revision:** 1
- **Model:** Fable (high effort), Max account, working **live with Isaac** (no `/loop /piloto` unless Isaac asks).
- **Hard deadline:** the ToF phone is available **until 01:00**, back at **07:00**; delivery **11:00** (D-029).
- **Language:** everything you write in the repo is in English (D-028). Talk to Isaac in Spanish.

## Why this matters
Rodi told us that a working depth-sensor (ToF/LiDAR) measurement of the tread is basically what wins (D-027, D-031).
Level 3 = ToF (main) + wear-indicator proportionality (fallback); **no coins** (D-030). Rodi also loves **local**
processing (D-032): everything here runs on the laptop.

## Where we are (read these first)
- `docs/DECISIONS.md` → D-027 … D-033 (the whole ToF story).
- `app/src/escaneo/README.md` → JSON format of the capture tool (`/escaneo.html`, WebXR Depth Sensing / ARCore).
- `nivel3/profundidad_xr.py` (+ test) → `medir_xr(capturas) -> dict` (3-zone contract, see `docs/CONTRATOS.md` → N3).
  Written by `n3` on synthetic ToF-like maps (MAE 0.04-0.16 mm synthetic). **You now own it** (board task T-063).
- Real data (in the repo): `data/propio/nivel3/tof/`
  - `R01_DI.json`: 18 captures at ~30 cm. Depth map 160×90 of the whole scene, uint16 mm (1 mm steps), ~1.3 mm/px;
    tyre ≈ 280 mm in the centre, background up to 1.3 m. Only smooth ±3 mm undulations in the tread; the phone moved
    between captures (per-pixel std 86 mm). No RGB. Current `medir_xr` → no measurement.
  - `R02_DI.json`: 38 captures at ~20 cm, live sensor noise ~1.5 mm, 0.89 mm/px. `medir_xr` → interior 3.9 ·
    centre 3.3 · exterior 7.3 mm, confidence 0.5, "captures do not match" (phone moved). Per-capture residuals show
    4-7 mm dips where grooves should be → **plausible but NOT validated** (no ground truth).
  - Both were captured with **Samsung Internet**, not Chrome (Chrome was requested).
- Important caveat: ARCore's WebXR depth is a **processed/smoothed** depth map, not the raw ToF signal. Whether it
  resolves 2-8 mm grooves at 15-20 cm is exactly what you have to establish, with numbers.

## Goal
1. **Trustworthy ground truth** (with Isaac): a way to know the real depth "for sure" so we can measure the ToF error.
2. **Measured ToF error** on that ground truth (bias, MAE, per groove) — honest, with numbers.
3. **The best possible algorithm** in `nivel3/profundidad_xr.py` given what the data shows.
4. A clear verdict for the demo: "ToF measures grooves to ±X mm" or "ToF only gives a coarse check; mm come from the
   wear indicator", written in `docs/IDEAS.md` (Level 3) and told to orq.

## First action (< 10 min)
Read the two real files and `medir_xr`, then propose to Isaac, in the chat, the **manual ground-truth protocol** you
want for tonight. Ideas to start from (you decide):
- **Calibration targets of known geometry** (no tyre needed): a book of known thickness on a table (step), two books
  with a slot of known width/depth, a box edge… measured with a ruler/caliper → scan them (`CAL01`, `CAL02`, label +
  true size in the note). This gives the ToF error directly.
- **Tyre ground truth**: a depth gauge if available (Rodi's stand has one), or a "manual gauge" (thin rigid stick /
  card inserted vertically in the groove, mark the tread surface, measure with a ruler); several readings per groove.
- **Capture protocol** that makes the data usable: Chrome, 15 cm, phone braced/still, 10 captures of the same spot,
  outer sidewall on the right, label + truth in the note.

## Deliverables
- `nivel3/profundidad_xr.py` improved (tread crop, capture alignment before averaging — ICP or pose — plane/cylinder
  fit of the tread surface, groove detection, robust median, honest confidence and warnings). Same `medir_xr`
  contract; tests green.
- `nivel3/calibracion_tof.py` (or similar): evaluates CAL* files against their known size → bias/MAE table.
- `data/propio/nivel3/tof/medidas.csv`: ground truth per file/groove (`archivo,zona,mm_real,metodo,notas`).
- Numbers + verdict in `docs/IDEAS.md` (Level 3, "ToF validation") and a message to `orq`.

## Board / locks (D-018)
- Take T-063 with `bash scripts/tarea.sh coger T-063` (orq has released it for you; it locks
  `nivel3/profundidad_xr.py` + its test). Create a new task for anything else you need (`tarea.sh nueva`), e.g. the
  calibration script. Do **not** edit `nivel3/api.py`/backend (T-064, `n3`) or the app: ask by message.
- New capture-tool needs (e.g. RGB, a "hold still" indicator, burst mode) → message `app` (owner of `escaneo.html`).

## Needs from your human (Isaac)
Run the calibration scans and the manual ground-truth measurements with the phone friend before 01:00; put the
files on the Desktop (orq copies them to `data/propio/nivel3/tof/`) or in that folder directly.

## Out of scope
Coins (D-030), LiDAR hardware talk (it's ToF, D-031), app UI.

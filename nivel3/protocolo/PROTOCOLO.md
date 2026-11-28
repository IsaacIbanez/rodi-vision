# Level 3 capture protocol (v4 · D-029/D-030/D-031: ToF depth + wear indicator, no coins)

> Owner: `n3data`. The app is a **quick diagnosis at reception** (D-020): it guides and prioritises; the
> mechanic confirms. Level 3 uses **two methods only** (D-030):
> 1. **ToF depth scan** of the tread (main) — the phone's **ToF depth sensor** via WebXR Depth / ARCore in
>    Chrome (D-029). Say "ToF depth sensor", never "LiDAR" (D-031).
> 2. **Wear-indicator proportionality** (fallback and cross-check) — side photo of the TWI, which is 1.6 mm
>    high: `depth ≈ 1.6 × (groove height px / indicator height px)` (D-024/D-025).
> **No coins anywhere** (capture, protocol, demo). Everything runs locally on the laptop (D-032).

## 1. For the mechanic at reception (per tyre, < 45 s)

### 1a. ToF depth scan (main)
1. Clean the tread with your hand (stones, mud).
2. Phone **about a hand span (~15 cm) above the tread**, roughly perpendicular to it.
3. **Portrait**, grooves running **up-down** in the image, **outer sidewall on the RIGHT** (that is how
   `nivel3.profundidad_xr` tells exterior from interior).
4. Hold still while the app takes **5+ captures**; no flash needed.
5. Result: interior · centre · exterior in mm + traffic light (minimum). If a groove cannot be measured it
   comes back `null` with "repeat".

### 1b. Wear-indicator photo (fallback, no ToF or ToF failed)
1. Find a wear indicator: follow the triangle (or "TWI") on the sidewall to the tread.
2. Phone **flush with the rubber**, looking **along the groove**, with the **indicator in the centre** of
   the photo (`nivel3/testigo.py` looks for edges in the central ~15 % strip).
3. In that strip you must see, top to bottom: **tread surface → top of the indicator → groove bottom**.
   **Landscape**, not tilted (edges horizontal).
4. One hand span away, sharp, **no direct flash** (the groove shadow helps: the gap must look darker
   than the indicator face). Nothing in front of the indicator.
5. If the rubber is **flush with the indicator** → **1.6 mm = illegal**, no need to measure further.

### 1c. App screens (`app/src/capturaN3.tsx`)
| # | Screen | Main text | Help |
|---|---|---|---|
| 1 | Tyre | "Escanear con el sensor ToF" (opens the depth scanner) | "medición 3D del dibujo · móvil con sensor de profundidad" |
| 2 | Fallback | "Foto del testigo de desgaste" | "de lado, a ras, testigo en el centro" + 4-step guide with the indicator drawing |
| 3 | Result | "6,2 · 5,9 · 4,1 mm" + traffic light | "Dibujo útil sobre el testigo: X mm" when the TWI photo was used |

- Warnings: show the **first** one big (from `medir()` / `calidad.py`).
- Wording: "quick diagnosis", "indicative", "the mechanic confirms". Never "official measurement".

## 2. Recording the real ToF dataset (tonight, D-029, HUMANOS T20/T21)
Per tyre (`tyre_id` = `T01`, `T02`…; if mounted, add the position: `T01-DI`):
1. **ToF:** 5+ captures as in § 1a with the app's capture tool (`escaneo.html`, "Desar" saves the JSON).
   Save the raw JSON as `data/propio/nivel3/tof/<tyre_id>.json` (do not edit it).
2. **Truth:** a depth gauge reading per groove if available; otherwise the wear-indicator photo (§ 1b)
   as `data/propio/nivel3/tof/<tyre_id>_twi.jpg` and what you see ("flush", "~2 mm above"…).
3. **Note per tyre** in `data/propio/nivel3/tof/notes.csv`:
   `tyre_id,wheel,distance_cm,outer_side,gauge_int,gauge_cen,gauge_ext,twi_photo,notes`.
4. Aim: **≥ 6 tyres**, mixed wear, at least one close to 1.6 mm.

## 3. History
v0-v3 (coin variants, 3-coin photo) are superseded by D-030; the coin code stays in `nivel3/` unused.
The 11 coin photos in `data/propio/nivel3/nil/` were not measurable (coin resting on the tread).

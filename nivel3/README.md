# nivel3/

- **Dueño:** `n3`
- **Qué va aquí:** Medida de la profundidad del dibujo (interior, centro, exterior) y arnés de error.
- **Contrato:** nivel3.api.medir(rutas_imagenes, posicion) -> dict.
- Para tocar esta carpeta sin ser el dueño: `/mensaje n3` antes.

## Uso
- Métodos (`RODI_N3_METODO` o `medir(..., metodo=)`): `base`, `moneda` (A), `rasante` (B), `llm` (D),
  `combo` (media ponderada por confianza; elige con `RODI_N3_COMBO=moneda,rasante,llm`; avisa si discrepan > 1,5 mm).
- `py -m nivel3.evaluar --todos` → MAE global / por zona / por variante.
- `py -m nivel3.evaluar --todos --calibrar` → MAE en bruto + calibrado honesto (LOO por neumático)
  y guarda `nivel3/calibracion.json` (mm' = a·mm + b por método), que `medir()` aplica solo.
- Tests: `py -m pytest nivel3 -q`.


## Face ID scan: error budget (T-182, 2026-11-29)
Where the error of the TrueDepth measurement comes from, with numbers from the ten scans in
`data/propio/nivel3/tof/` (iPhone 14, raw depth 640×480, 17-24 cm, hand-held single bursts; three tyres with a
caliper value in `medidas.csv`). Present pipeline (`medir_archivo`, gain `TRUEDEPTH_K_MIN` 1.18):

| tyre | caliper | scans | mean of the scans | spread of the scan means (sd) | error |
|---|---|---|---|---|---|
| R01 | 5.5 (uncertain, see 5) | 7 | 4.65 | 0.12 (range 4.47-4.87) | −0.85 |
| R02 | 4.6 | 1 | 4.70 | — | +0.10 |
| R03 | 4.6 | 2 | 5.38 | (5.30, 5.47) | +0.78 |

So: **the same tyre repeats to about 0.1-0.15 mm, and the error is a bias that changes from tyre to tyre**
(−0.85 … +0.78; mean |bias| 0.58 mm, worst scan −1.03 on the one taken from below at 24 cm, which the capture
gate now refuses). More scans of the same tyre do not help; a single global gain cannot fix a bias that changes sign.

The terms, largest first:
1. **Floor mixed with the walls — depends on the groove width (±0.8 mm between tyres).** One depth pixel is
   0.48 mm at 20 cm (fx = 420 px), but depth comes from the projected dot pattern, about one dot per 1-1.5 mm
   (estimate from the dot count, not measured), and the map is interpolated between dots. An 8 mm groove gets about
   6 independent samples across, a 4 mm groove 3, a sipe none: the floor is read rounded and shallow, more so the
   narrower the groove. That is what the gain (1.18 or more) undoes, with ONE value for every groove: 0.1 of gain
   is 0.5 mm at 5 mm. Fix (server): gain from the measured width and wall slope of each groove, fitted
   leave-one-tyre-out; needs per-groove caliper truth (HUMANOS T31 b). Capture side: nothing more to record — the
   depth is already raw (filtering off, largest Float32 format, no crop).
2. **Speckle of one view (0.3 mm per groove).** The frames of a still phone share the same dot positions, so they
   do not average out; a new placement does. 5 views give 0.3/√5 = 0.13 mm — the guided scan (D-044). Measured on
   R01: sd 0.12 mm between seven separate scans. Capture side: views tagged per frame, 6 frames per view.
3. **View angle and occlusion (up to 0.3 mm).** A tread tilted θ reads the depth times cos θ (15° = −3.4 %,
   0.17 mm at 5 mm) and one wall hides 6 mm × tan θ of floor (1.6 mm at 15°). The projector and the infrared
   camera sit side by side along the top edge of the phone, so a groove ACROSS that edge is partly in shadow and
   one ALONG it is not: hold the phone so its top edge runs along the grooves. Gate: tilt of 20° or less; views
   within 12° of the first. Capture side: tilt and gravity saved per view, both limits in the link.
4. **Depth noise per pixel (below 0.05 mm on the result).** Temporal sd of a pixel in a hand-held burst:
   0.3-1.3 mm (median per scan), `accuracy: absolute`, `filtered: false`. A groove floor uses hundreds of pixels
   in 4 or more frames: not the limit. 10-26 % of the map has no depth (edges, deep shadow).
5. **Ground truth.** R01: the sensor sees a flat floor at 4.0 mm raw (4.65 with the gain), the caliper says 5.5.
   Either the sensor does not reach the floor of that groove or the caliper rod went into a slit. Until T31(b)
   answers, no correction is fitted that only R01 justifies. Caliper on a flat floor: ±0.1 mm.
6. **Estimator (0.1-0.3 mm, not re-measured today).** Floor = 75th percentile of the floor bins, ribs = 25th
   percentile left and right of the groove (a local reference, so the crown of the tread cancels across it).
   Open: the curvature ALONG the groove inside the band that is averaged, and wear-indicator bars inside the
   window (1.6 mm shallower; `--twi` finds them, not used yet).

What the number can claim today: **repeatable to ±0.2 mm; within 1 mm of the caliper on the three tyres measured
(0.6 mm on average)**. The reported `incertidumbre_mm` (0.8-0.9) contained the caliper value in 6 of 10 scans: it
behaves as one standard deviation, not as a bound. Target of T-182 (mean 0.5, worst 1.0, repeat 0.2): the repeat
is reached, the worst is borderline, the mean needs term 1, which needs per-groove truth on more than three tyres.

Capture-side list handed to the install-candidate build (T-200, `rodidepth/3`): every gate, count and timeout in
the link; raw depth as before; per view: tilt, distance, gravity and one colour frame (to locate grooves and
wear-indicator bars later); the link values used (`config`); hardware id. Everything else is server-side.

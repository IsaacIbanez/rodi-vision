# tof

- **Actualizado:** 2026-11-29 00:03
- **Latido:** 2026-11-29 00:03 · rol tof · clon rodi-tof · sesión interactiva con Isaac (sin piloto en bucle)
- **Ahora:** T-063 / T-081. iPhone TrueDepth route, **4 labelled sets, 7 captures, 21 grooves** — the 0.3 mm claim of
  23:32 does NOT hold. With the code as it is (width-aware correction, W0 4.7, unchanged): R01 (5.5 mm) MAE 0.3, R02
  (4.6, narrow grooves) within 0.3, R04 (5.5) +0.3…+0.9, **R03 (4.6) +1.8…+2.3 mm**. Root cause: the sensor reads the
  5.5 mm tyre at 3.9-4.3 mm and the 4.6 mm tyre R03 at 4.3-4.6 mm with the same groove width and profile shape → no
  correction on (peak, width, shape) can output both. Refit on everything: MAE 0.64 mm, leave-one-tyre-out 0.2-1.7 mm.
  Verdict so far: grooves located to the mm, depth good to about ±1 mm across tyres, not ±0.5. Code not changed.
- **Siguiente:** settle it with known geometry: calibration slots (card piles, 10 mm gap, 3.0 / 4.6 / 6.1 mm deep) and
  a re-measure of tyre R03 at the scanned spot. Pending from the mailbox: T-127 (N3 answer when the indicator is not
  found and the LLM guesses) and n12's F04 report (9.9 mm through the wear-indicator path).
- **Bloqueado por:** Isaac: slot targets + re-measure of R03.
- **Necesito de alguien:** nothing from other Claudes. n3: `medir_archivo(path)` is the entry point for /api/n3
  (.json / .json.gz / .json.zz / .ply); for TrueDepth files the answer carries `calibracion` (raw reading, factor), `estrias` (every groove) and the "orientativa" warning.
- **Ofrezco / ya está listo:** `nivel3.profundidad_xr.medir_archivo` (same N3 contract), `truedepth_gain(folder)`,
  `medir_nube` (PLY/OBJ/XYZ), `nivel3/calibracion_tof.py`, protocol in `data/propio/nivel3/tof/README.md`,
  `tof-android/tofcap.apk`, `tof-ios/` (artifact `RodiDepth-ipa`, installed on Isaac's iPhone).

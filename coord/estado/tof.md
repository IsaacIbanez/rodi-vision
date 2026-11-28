# tof

- **Actualizado:** 2026-11-28 23:59
- **Ahora:** T-063 / T-081 / T-090. iPhone TrueDepth route measured on **4 captures of the same tyre** (DI, caliper
  5.5 mm; `R01_DI_td_r1…r4`, 18-24 cm, oblique + frontal): 3 grooves found every time, sensor reads 3.4-4.3 mm (~2/3 of
  the depth), `TRUEDEPTH_GAIN = 1.44` → **MAE 0.30 mm, worst groove +0.7 mm, 12 grooves**. Out-of-sample check: the gain
  from r1 alone (1.54) gave +0.5 mm bias on r2-r4. **Still one tyre, one depth** → output flagged "orientativa",
  confidence capped at 0.5, raw reading kept in `calibracion.lectura_mm`.
- **Siguiente:** tyres with OTHER depths (other wheels of the car / a worn one, caliper on the 3 grooves) → gain with
  leave-one-tyre-out error (`python -m nivel3.profundidad_xr --gain data/propio/nivel3/tof`) → verdict in docs/IDEAS.md.
- **Bloqueado por:** Isaac: captures + caliper truth of tyres with other depths.
- **Necesito de alguien:** nothing from other Claudes. n3: `medir_archivo(path)` is the entry point for /api/n3
  (.json / .json.gz / .json.zz / .ply); for TrueDepth files the answer carries `calibracion` and the "orientativa" warning.
- **Ofrezco / ya está listo:** `nivel3.profundidad_xr.medir_archivo` (same N3 contract), `truedepth_gain(folder)`,
  `medir_nube` (PLY/OBJ/XYZ), `nivel3/calibracion_tof.py`, protocol in `data/propio/nivel3/tof/README.md`,
  `tof-android/tofcap.apk`, `tof-ios/` (artifact `RodiDepth-ipa`, installed on Isaac's iPhone).

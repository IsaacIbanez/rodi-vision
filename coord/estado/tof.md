# tof

- **Actualizado:** 2026-11-29 04:42
- **Latido:** 2026-11-29 04:42 · piloto activo · rol tof · clon rodi-tof · equipo MSI
- **Ahora:** T-187 (prio 1, D-044, Isaac): guided multi-view Face ID scan — first version published end to end.
  RodiDepth (CI run 46220963026, compiles, NOT yet tried on a phone): takes a 10-frame burst by itself for every
  view that is well placed (17-23 cm, frontal), steady and new (tread tilt from the depth map, 4 deg apart), beep +
  haptic per view, ends at 5 views or 6 s without a new one; single burst kept as switch / `&modo=simple` /
  fallback. Server: `medir_truedepth` measures the views tagged `vista` one by one, matches grooves across views,
  averages the views that agree; answer adds `vistas`, `vistas_dispersion_mm`. No backend/main.py change needed.
  50 N3 tests + backend scan tests green. T-182 stays open for the bias (needs ground truth).
- **Siguiente:** Isaac's guided scans (HUMANOS T33) -> tune the thresholds (4 deg, steadiness, 5 views), before/after
  numbers per tyre (one burst vs guided scan vs 3 scans), report to orq.
- **Bloqueado por:** T-187 numbers and T-182 bias both wait for Isaac's captures (HUMANOS T33, T31); nothing else.
- **Necesito de alguien:** Isaac — HUMANOS T33 (install the IPA, 3 guided scans on R01 and R03 + 1 single burst
  each), T31 b/d (caliper on the flat floor, wear-indicator captures). Whoever runs a demo backend: pull + restart.
  `app` — button sub-text for the guided scan (message 04:41).
- **Ofrezco / ya está listo:** `nivel3.profundidad_xr.medir_archivo` (same N3 contract; + `calibracion.incertidumbre_mm`,
  `vistas`, `vistas_dispersion_mm`), `combinar_medidas` (several scans), `--scans` repeatability report, `--twi`
  wear-indicator gain (experimental), `truedepth_gain(folder)`, `medir_nube` (PLY/OBJ/XYZ),
  `nivel3/calibracion_tof.py`, protocol in `data/propio/nivel3/tof/README.md`, `tof-android/tofcap.apk`,
  `tof-ios/` (artifact `RodiDepth-ipa`, README explains the guided scan).

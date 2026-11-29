# tof

- **Actualizado:** 2026-11-29 03:30
- **Latido:** 2026-11-29 03:30 · piloto activo · rol tof · clon rodi-tof · equipo MSI
- **Ahora:** T-182 (prio 1, Isaac): perfect the Face ID / TrueDepth measuring technique — baseline error per tyre
  first, then lower error and spread (multi-frame fusion, block-plane fit, groove detection, calibration), with
  before/after numbers. T-063 and T-081 closed (numbers in docs/IDEAS.md, caliper truth in medidas.csv; 93 N3 tests green).
- **Siguiente:** before/after table in docs/IDEAS.md + message to orq; then T-040 / T-055 / T-098 if time allows.
- **Bloqueado por:** nothing.
- **Necesito de alguien:** nothing from other Claudes. n3: `medir_archivo(path)` is the entry point for /api/n3
  (.json / .json.gz / .json.zz / .ply); for TrueDepth files the answer carries `calibracion` (raw reading, factor), `estrias` (every groove) and the "orientativa" warning.
- **Ofrezco / ya está listo:** `nivel3.profundidad_xr.medir_archivo` (same N3 contract), `truedepth_gain(folder)`,
  `medir_nube` (PLY/OBJ/XYZ), `nivel3/calibracion_tof.py`, protocol in `data/propio/nivel3/tof/README.md`,
  `tof-android/tofcap.apk`, `tof-ios/` (artifact `RodiDepth-ipa`, installed on Isaac's iPhone).

# tof

- **Actualizado:** 2026-11-29 01:07
- **Latido:** 2026-11-29 01:07 · rol tof · clon rodi-tof · sesión interactiva con Isaac (sin piloto en bucle)
- **Ahora:** T-063 / T-081. Face ID route reworked: measurement verified on a ray-cast tyre (exact in any hand-held
  pose), correction now derived from the SIMULATED sensor (`TRUEDEPTH_K`, no tyre label involved): wide grooves
  ×1.04-1.10, narrow up to ×1.78. Real tyres vs caliper: **R02 4.6 → 4.5-4.7; R03 4.6 → 4.7-5.4 (2 captures);
  R01 5.5 → 3.6-4.8 (5 captures, −1.3 mm mean: OPEN, label or groove shape)**. Values of every Face ID answer drop
  ~30 % on wide-groove tyres vs yesterday's code (R01_DI_td_r1: 4.4 / 3.6 / 3.9 instead of 5.9 / 4.9 / 5.2).
  `calibracion` = {sensor, modelo, neumaticos, ancho_mm, factor, lectura_mm} (`w0_mm` gone). 92 N3 tests green.
- **Siguiente:** R01 re-measured by Isaac or card-slot targets → final verdict to todos.
- **Bloqueado por:** Isaac: which label holds (R01 5.5 vs R03 4.6), ideally both tyres measured again in one go.
- **Necesito de alguien:** nothing from other Claudes. n3: `medir_archivo(path)` is the entry point for /api/n3
  (.json / .json.gz / .json.zz / .ply); for TrueDepth files the answer carries `calibracion` (raw reading, factor), `estrias` (every groove) and the "orientativa" warning.
- **Ofrezco / ya está listo:** `nivel3.profundidad_xr.medir_archivo` (same N3 contract), `truedepth_gain(folder)`,
  `medir_nube` (PLY/OBJ/XYZ), `nivel3/calibracion_tof.py`, protocol in `data/propio/nivel3/tof/README.md`,
  `tof-android/tofcap.apk`, `tof-ios/` (artifact `RodiDepth-ipa`, installed on Isaac's iPhone).

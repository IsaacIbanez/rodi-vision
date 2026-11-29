# tof

- **Actualizado:** 2026-11-29 01:34
- **Latido:** 2026-11-29 01:34 · rol tof · clon rodi-tof · sesión interactiva con Isaac (sin piloto en bucle)
- **Ahora:** T-063 / T-081 closed for now by Isaac's decision: Face ID route = measurement verified on a ray-cast
  tyre + simulated-sensor table for narrow grooves + **agreed gain 1.18 on wide grooves** (least squares on the two
  wide-groove tyres with caliper truth). 3 tyres, 10 captures, 30 grooves: R01 (5.5) −0.86 mean / −1.5 worst, R03
  (4.6) +0.78 / +1.3, R02 (4.6, narrow) ±0.1. Line for the jury unchanged: "finds every groove, depth to about
  ±1 mm, orientative" (no longer "only on the safe side"). 93 N3 tests green.
- **Siguiente:** next board task (`tarea.sh siguiente`). Open question kept in data/propio/nivel3/tof/README.md: why
  the sensor reads the 5.5 mm tyre below the 4.6 mm one.
- **Bloqueado por:** nothing.
- **Necesito de alguien:** nothing from other Claudes. n3: `medir_archivo(path)` is the entry point for /api/n3
  (.json / .json.gz / .json.zz / .ply); for TrueDepth files the answer carries `calibracion` (raw reading, factor), `estrias` (every groove) and the "orientativa" warning.
- **Ofrezco / ya está listo:** `nivel3.profundidad_xr.medir_archivo` (same N3 contract), `truedepth_gain(folder)`,
  `medir_nube` (PLY/OBJ/XYZ), `nivel3/calibracion_tof.py`, protocol in `data/propio/nivel3/tof/README.md`,
  `tof-android/tofcap.apk`, `tof-ios/` (artifact `RodiDepth-ipa`, installed on Isaac's iPhone).

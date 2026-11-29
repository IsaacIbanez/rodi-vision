# tof

- **Actualizado:** 2026-11-29 04:12
- **Latido:** 2026-11-29 04:12 · piloto activo · rol tof · clon rodi-tof · equipo MSI
- **Ahora:** T-182 (prio 1, Isaac): first block published (cd2d81a + docs/IDEAS.md last entry). Bias unchanged and not
  algorithmic (R01 -0.85, R03 +0.78, R02 +0.10 mm): the sensor sees R01's groove floor flat at ~4.0 mm where the
  caliper says 5.5. Spread: one groove sd 0.24-0.36 mm per scan (static speckle of one view) -> 0.12-0.18 with the
  mean of 3 scans (`combinar_medidas`). Answer now carries repeatability / uncertainty / distance / view angle and
  capture warnings; 99 N3 tests green.
- **Siguiente:** when HUMANOS T31 arrives: validate the 60-frame sweep, settle the R01/R03 truth, retune the gain and
  the confidence. Meanwhile: T-098 / T-055 (English, level 3) or whatever `tarea.sh siguiente` gives.
- **Bloqueado por:** T-182's bias part waits for ground truth (HUMANOS T31); nothing else.
- **Necesito de alguien:** Isaac — HUMANOS T31 (sweep capture, R01/R03 caliper on the flat floor + close-up photo,
  card slots). Backend owner, only if Isaac wants the 3-scan flow in the demo: combine successive scans of one wheel
  in /api/escaneo with `nivel3.profundidad_xr.combinar_medidas` (list of /api/n3 answers -> one answer).
- **Ofrezco / ya está listo:** `nivel3.profundidad_xr.medir_archivo` (same N3 contract), `truedepth_gain(folder)`,
  `medir_nube` (PLY/OBJ/XYZ), `combinar_medidas` (several scans), `--scans` repeatability report, `nivel3/calibracion_tof.py`, protocol in `data/propio/nivel3/tof/README.md`,
  `tof-android/tofcap.apk`, `tof-ios/` (artifact `RodiDepth-ipa`, installed on Isaac's iPhone).

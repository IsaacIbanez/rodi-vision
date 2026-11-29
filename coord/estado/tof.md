# tof

- **Actualizado:** 2026-11-29 05:13
- **Latido:** 2026-11-29 05:13 · piloto activo · rol tof · clon rodi-tof · equipo MSI
- **Ahora:** two tasks taken on Isaac's order (orq 04:22 / 04:37). **T-185** (Level 2 DOT, n12 is out until 05:50):
  DOT-only second pass published — sidewall unwrapped at full resolution, 5 enlarged tiles in ONE extra call to
  the cheap model when the date is not settled; `dot_motivo` (`no_encontrado` / `dudoso`) + `pase_dot` in the answer.
  14 real whole-wheel photos, default engine: DOT 6/10 -> 8/10, fields 65/80 (81 %) -> 67/80 (84 %), offline
  unchanged (65 %); 78 nivel2 tests + backend green; table in docs/ROBUSTEZ.md. **T-187** (guided multi-view Face ID
  scan, D-044): published end to end (RodiDepth CI run 46220963026 + `medir_truedepth` by views), NOT yet tried on
  a phone. T-182 parked (bias needs ground truth, HUMANOS T31).
- **Siguiente:** T-187: Isaac's guided scans (HUMANOS T33) -> tune thresholds, before/after numbers. T-185: second
  cause (photos 07 / 09 where no size is read) only if orq wants it before n12 is back.
- **Bloqueado por:** T-187 numbers wait for Isaac's scans (T33); nothing else.
- **Necesito de alguien:** Isaac — HUMANOS T33 (install the IPA, 3 guided scans on R01 and R03 + 1 single burst
  each), T31 b/d. Whoever runs a demo backend: pull + restart (Face ID by views + DOT pass).
- **Ofrezco / ya está listo:** Level 2: `leer_flanco` DOT pass (`RODI_N2_DOT=0` to switch off). Level 3 Face ID:
  `nivel3.profundidad_xr.medir_archivo` (same contract; + `calibracion.incertidumbre_mm`, `vistas`,
  `vistas_dispersion_mm`), `combinar_medidas`, `--scans`, `--twi` (experimental), `truedepth_gain(folder)`,
  `medir_nube`, `tof-ios/` (artifact `RodiDepth-ipa`, README explains the guided scan), `tof-android/tofcap.apk`.

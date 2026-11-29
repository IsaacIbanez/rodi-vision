# tof

- **Actualizado:** 2026-11-29 06:07
- **Latido:** 2026-11-29 06:07 · piloto activo · rol tof · clon rodi-tof · equipo MSI
- **Ahora:** **T-185 done** (Level 2, taken from n12 on Isaac's order): two second passes on full-resolution tiles
  when the cloud model is in use — DOT date on the unwrapped sidewall, size / load+speed on pieces of the whole
  photo (no wheel detection). 14 real whole-wheel photos, default engine: 65/80 (81 %) -> **77/80 (96 %)**, size
  14/14, DOT 6/10 -> 8/10, offline unchanged (52/80, 65 %); 81 nivel2 + 24 backend tests green; tables in
  docs/ROBUSTEZ.md. **T-187** (guided multi-view Face ID scan, D-044): published end to end (RodiDepth CI run
  46220963026 + `medir_truedepth` by views), NOT yet tried on a phone. T-182 parked (bias needs ground truth).
- **Siguiente:** T-187: Isaac's guided scans (HUMANOS T33) -> tune thresholds, before/after numbers.
- **Bloqueado por:** T-187 numbers wait for Isaac's scans (T33); nothing else.
- **Necesito de alguien:** Isaac — HUMANOS T33 (install the IPA, 3 guided scans on R01 and R03 + 1 single burst
  each), T31 b/d. Whoever runs a demo backend: pull + restart (DOT / size passes + Face ID by views) and one
  `python -m nivel2.evaluar --motor auto` to confirm the 96 % before it is quoted.
- **Ofrezco / ya está listo:** Level 2: `leer_flanco` second passes (`RODI_N2_DOT=0` to switch off; keys `pase_dot`,
  `pase_teselas`, `dot_motivo`). Level 3 Face ID: `nivel3.profundidad_xr.medir_archivo` (same contract; +
  `calibracion.incertidumbre_mm`, `vistas`, `vistas_dispersion_mm`), `combinar_medidas`, `--scans`, `--twi`
  (experimental), `truedepth_gain(folder)`, `medir_nube`, `tof-ios/` (artifact `RodiDepth-ipa`, README explains the
  guided scan), `tof-android/tofcap.apk`.

# tof

- **Actualizado:** 2026-11-29 04:27
- **Latido:** 2026-11-29 04:27 · piloto activo · rol tof · clon rodi-tof · equipo MSI
- **Ahora:** T-182 (prio 1, Isaac), second block published: (1) the N3 result screen shows the scan's uncertainty
  (± mm); (2) RodiDepth guides the capture by distance (waits for 17-23 cm with an audio tick, CI build
  46219508906, not yet tried on a phone — HUMANOS T32); (3) warnings quote the same 17-23 cm; (4) experimental
  `python -m nivel3.profundidad_xr --twi <folder>`: the wear-indicator row as a built-in 1.6 mm reference
  (per-tyre gain without caliper), ready for the T31d captures. Bias unchanged and not algorithmic (R01 -0.85,
  R03 +0.78, R02 +0.10 mm); spread one groove sd 0.24-0.36 mm per scan, 0.12-0.18 with 3 scans (`combinar_medidas`).
  Tried and dropped (IDEAS): frame fusion, side-view correction, local rib reference, blind wear-indicator search.
- **Siguiente:** when HUMANOS T31 arrives: sweep capture (a), caliper on the flat floor (b), wear-indicator captures
  (d) -> settle the R01/R03 truth, retune the gain floor and the confidence, tell orq.
- **Bloqueado por:** T-182's bias part waits for ground truth (HUMANOS T31); nothing else.
- **Necesito de alguien:** Isaac — HUMANOS T31 (captures + caliper) and optionally T32 (new IPA). `app` — button
  sub-text with the capture distance (message 04:21). Backend owner, only if Isaac wants the 3-scan flow in the
  demo: combine successive scans of one wheel in /api/escaneo with `nivel3.profundidad_xr.combinar_medidas`.
- **Ofrezco / ya está listo:** `nivel3.profundidad_xr.medir_archivo` (same N3 contract, + `calibracion.incertidumbre_mm`),
  `truedepth_gain(folder)`, `medir_nube` (PLY/OBJ/XYZ), `combinar_medidas` (several scans), `--scans` repeatability
  report, `--twi` wear-indicator gain, `nivel3/calibracion_tof.py`, protocol in `data/propio/nivel3/tof/README.md`,
  `tof-android/tofcap.apk`, `tof-ios/` (artifact `RodiDepth-ipa`).

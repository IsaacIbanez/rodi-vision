# tof

- **Actualizado:** 2026-11-29 00:46
- **Latido:** 2026-11-29 00:46 · rol tof · clon rodi-tof · sesión interactiva con Isaac (sin piloto en bucle)
- **Ahora:** T-063 / T-081. Face ID route: the MEASUREMENT is verified against a ray-cast tyre with grooves of known
  depth (new tests): with an ideal sensor the reading is exact (±0.15 mm) at tilt 30°, yaw 20°, roll 15°, off-centre,
  19-23 cm — hand-held is fine; through a 2.5 mm blur + 1.3 mm speckle a 9.5 mm wide groove still reads within
  0.5 mm (it does not drop to 2/3). Real tyres: R03 (caliper 4.6) reads 4.3-5.0 in 2 captures = what the simulation
  predicts; R01 (caliper 5.5) reads 3.5-4.4 in 5 captures = NOT explainable by blur. The correction in the code
  (P·(1 + 4.7/FWHM), ×1.47 on wide grooves) was fitted to R01's label and makes R03 read +2 mm. **Not changed yet**:
  which tyre label is right decides it (Isaac). Verdict published to todos stays "±1 mm, orientative".
- **Siguiente:** Isaac decides / re-measures R01 and R03 side by side → then either keep the correction or replace it
  by the blur-only one (≈ ×1.05 on wide grooves, large only on narrow ones).
- **Bloqueado por:** Isaac: which label holds (R01 5.5 vs R03 4.6), ideally both tyres measured again in one go.
- **Necesito de alguien:** nothing from other Claudes. n3: `medir_archivo(path)` is the entry point for /api/n3
  (.json / .json.gz / .json.zz / .ply); for TrueDepth files the answer carries `calibracion` (raw reading, factor), `estrias` (every groove) and the "orientativa" warning.
- **Ofrezco / ya está listo:** `nivel3.profundidad_xr.medir_archivo` (same N3 contract), `truedepth_gain(folder)`,
  `medir_nube` (PLY/OBJ/XYZ), `nivel3/calibracion_tof.py`, protocol in `data/propio/nivel3/tof/README.md`,
  `tof-android/tofcap.apk`, `tof-ios/` (artifact `RodiDepth-ipa`, installed on Isaac's iPhone).

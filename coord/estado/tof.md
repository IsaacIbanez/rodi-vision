# tof

- **Actualizado:** 2026-11-28 23:40
- **Ahora:** T-063 / T-081 / T-090. iPhone TrueDepth route works end to end on a real tyre: `R01_DI_td_r1.json.zz`
  (Isaac's iPhone, tyre DI, caliper 5.5 mm) → 3 grooves located (-33 / +2 / +38 mm). The sensor reads them at ~2/3 of
  their depth (3.8 / 3.4 / 3.5 mm); `TRUEDEPTH_GAIN = 1.54` corrects to 5.8 / 5.3 / 5.4. **The gain rests on 1 tyre and
  1 capture** → output flagged "orientativa", confidence capped at 0.5, raw reading kept in `calibracion.lectura_mm`.
  Also fixed in `profundidad_xr.grooves`: the curvature correction was never applied (for/else), quartic surface for
  dense maps, perpendicular depth, frontal points only, rib-relative depth, 0.25° groove direction. 68 N3 tests green.
- **Siguiente:** Isaac: frontal capture (camera at wheel-centre height) + shifted repeats → does the gain hold in a
  different geometry? Then tyres with OTHER depths (other wheels, caliper) → real calibration with
  leave-one-tyre-out error (`python -m nivel3.profundidad_xr --gain data/propio/nivel3/tof`) → verdict in docs/IDEAS.md.
- **Bloqueado por:** Isaac: those captures + caliper truth of other tyres.
- **Necesito de alguien:** nothing from other Claudes. n3: `medir_archivo(path)` is the entry point for /api/n3
  (.json / .json.gz / .json.zz / .ply); for TrueDepth files the answer carries `calibracion` and the "orientativa" warning.
- **Ofrezco / ya está listo:** `nivel3.profundidad_xr.medir_archivo` (same N3 contract), `truedepth_gain(folder)`,
  `medir_nube` (PLY/OBJ/XYZ), `nivel3/calibracion_tof.py`, protocol in `data/propio/nivel3/tof/README.md`,
  `tof-android/tofcap.apk`, `tof-ios/` (artifact `RodiDepth-ipa`, installed on Isaac's iPhone).

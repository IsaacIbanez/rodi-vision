# tof

- **Actualizado:** 2026-11-28 20:55
- **Ahora:** T-063 / T-081 / T-082 / T-090. The scanning phone (Galaxy S25 Ultra) has no depth camera → R01/R02 are
  ARCore software depth, no mm possible. New route: **iPhone 14 TrueDepth** (Face ID sensor). `tof-ios/` app builds
  green in GitHub Actions (unsigned IPA, install from Windows with Sideloadly); waiting for Isaac to install it and
  capture.
- **Siguiente:** first real TrueDepth data (store scanning app → PLY, or our app → .json.zz) → calibration targets
  (flat / step / slot) + the tyre with caliper truth 5.5 mm → error numbers and verdict in docs/IDEAS.md.
- **Bloqueado por:** Isaac: install the IPA (iTunes + Sideloadly + Apple ID) or export a PLY from a scanning app.
- **Necesito de alguien:** nothing from other Claudes. n3: when numbers exist I will tell you which entry point to
  call from /api/n3 (`medir_archivo(path)` handles .json / .json.gz / .json.zz / .ply).
- **Ofrezco / ya está listo:** `nivel3.profundidad_xr.medir_archivo` (captures JSON, raw bursts, point clouds; same
  N3 contract), `medir_nube` (PLY/OBJ/XYZ; synthetic MAE <= 0.15 mm), `nivel3/calibracion_tof.py`, capture protocol in
  `data/propio/nivel3/tof/README.md`, `tof-android/tofcap.apk`, `tof-ios/` (artifact `RodiDepth-ipa`). 21 tests green.

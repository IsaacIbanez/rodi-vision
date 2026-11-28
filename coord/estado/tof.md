# tof

- **Actualizado:** 2026-11-28 22:55
- **Ahora:** T-063 / T-081 / T-082 / T-090. `tof-ios` (RodiDepth) is **installed on Isaac's iPhone** (Sideloadly, free
  Apple ID) and the first raw TrueDepth burst reads end to end: 60 frames 640×480, unfiltered, `accuracy: absolute`,
  89 % valid, centre 238 mm. First numbers (test scene, NOT a calibration target): temporal noise 0.5-0.6 mm/px, depth
  step 0.2-0.5 mm, but a **static spatial pattern of ~2 mm RMS** (blobs of 5-10 mm) that does not average out over
  frames with the phone still. Unconfirmed until the flat-target capture.
- **Siguiente:** Isaac captures flat target (note `flat`), the same flat with the phone shifted ~1 cm between bursts
  (does the pattern decorrelate?), then the tyre with caliper truth 5.5 mm → error numbers and verdict in docs/IDEAS.md.
  Also: guard `medir_archivo` against non-tyre scenes (it returned 1.6/1.4 mm "grooves" on the test scene).
- **Bloqueado por:** Isaac: the calibration + tyre captures with the iPhone.
- **Necesito de alguien:** nothing from other Claudes. n3: when numbers exist I will tell you which entry point to
  call from /api/n3 (`medir_archivo(path)` handles .json / .json.gz / .json.zz / .ply).
- **Ofrezco / ya está listo:** `nivel3.profundidad_xr.medir_archivo` (captures JSON, raw bursts, point clouds; same
  N3 contract), `medir_nube` (PLY/OBJ/XYZ; synthetic MAE <= 0.15 mm), `nivel3/calibracion_tof.py`, capture protocol in
  `data/propio/nivel3/tof/README.md`, `tof-android/tofcap.apk`, `tof-ios/` (artifact `RodiDepth-ipa`). 21 tests green.

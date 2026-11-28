# tof

- **Actualizado:** 2026-11-28 20:10
- **Ahora:** T-063 / T-081 / T-082. Finding: the scanning phone is a Galaxy S25 Ultra = **no ToF camera**; R01/R02 are
  ARCore depth-from-motion (smoothed 160x90) and cannot give mm (same cell ±6 mm between captures). Built a native
  probe/capture APK (`tof-android/tofcap.apk`, Camera2 DEPTH16) to confirm on the device and to capture raw depth on
  any phone that does have ToF.
- **Siguiente:** Isaac runs the APK on the phone (does any camera expose DEPTH16?). Then either calibrate a real depth
  sensor (targets: flat / step / slot) or write the verdict "depth scan = live 3D view; mm from the wear indicator".
- **Bloqueado por:** a phone with a real depth sensor (Galaxy S20+/S20 Ultra/Note10+, or an iPhone with Face ID →
  TrueDepth point cloud). Asked Isaac and orq.
- **Necesito de alguien:** Isaac: run the APK, find a depth-sensor phone, caliper/gauge truth of the grooves.
- **Ofrezco / ya está listo:** `nivel3/calibracion_tof.py` (bias/MAE vs known targets), raw-burst fusion + `depth16` /
  `.json.gz` input in `nivel3/profundidad_xr.py` (same `medir_xr` contract, 17 tests green), capture protocol in
  `data/propio/nivel3/tof/README.md`, `tof-android/` (build without Gradle: `build.sh`).

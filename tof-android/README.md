# tof-android — raw ToF capture (role `tof`, D-034)

WebXR/ARCore only gives a **smoothed** 160×90 depth map (useless for mm, see `docs/IDEAS.md` → Level 3, "ToF
validation"). This one-screen app reads the phone's **ToF camera directly** (Camera2, `ImageFormat.DEPTH16`, no ARCore)
and saves N consecutive raw frames.

## Use
1. Open **Rodi ToF capture**, allow the camera. The log at the bottom lists every camera and its depth formats
   (if it says *NO camera exposes DEPTH16*, this phone/firmware has no usable ToF → stop here and tell `tof`).
2. Aim at the target: the preview colours ±25 mm around the centre distance (dark red = no/low-confidence depth).
3. Type the **file label** (`CAL01`, `R03_DI`…) and the **note** (`flat`, `step 12.5`, `slot 8x5`, or free text).
4. Rest the phone on something (it must not move), press **CAPTURE** and wait for `SAVED Downloads/<label>_tof_<time>.json.gz`.
5. Copy the files to `data/propio/nivel3/tof/` on the laptop.

## File format (gzipped JSON, same shape as the escaneo.html files)
```jsonc
{ "dispositivo": "samsung SM-… Android 13 tofcap/1",
  "etiqueta": { "neumatico": "CAL01", "rueda": "-", "nota": "step 12.5", "fecha": "ISO" },
  "camara": { "id", "facing", "sensor_orientation", "intrinsics": [fx, fy, cx, cy, s],   // px of pre_correction_array
              "distortion": [5], "pre_correction_array": [l, t, r, b], "active_array", "pixel_array",
              "physical_size_mm", "focal_lengths_mm", "pose_translation", "pose_rotation" },
  "capturas": [ { "mapa": { "t": ms, "ancho": 320, "alto": 240, "raw_to_m": 0.001, "formato": "depth16",
                            "datos_b64": "<uint16 LE per pixel>" } } ] }
```
`depth16` sample: bits 0-12 = range in mm, bits 13-15 = confidence (0 = 100 %, 1 = 0 %, 2…7 = 1/7…6/7).

## Build (no Gradle, no Android Studio)
Needs a JDK 11+ and an Android SDK with `platforms;android-34` and `build-tools;34.0.0`:
```
JAVA_HOME=<jdk> ANDROID_SDK=<sdk> bash tof-android/build.sh     # → tof-android/build/tofcap.apk (debug-signed)
```
`build/` and `debug.keystore` are not committed.

# tof

- **Actualizado:** 2026-11-28 23:32
- **Latido:** 2026-11-28 23:32 · rol tof · clon rodi-tof · sesión interactiva con Isaac (sin piloto en bucle)
- **Ahora:** T-063 / T-081 / T-090. iPhone TrueDepth route measured on **2 tyres with caliper truth** (R01 DI 5.5 mm,
  4 captures; R02 new 4.6 mm narrow grooves, 1 capture taken with the phone moving): **15 grooves, MAE 0.27 mm, 13/15
  within 0.5 mm, worst +1.0; leave-one-tyre-out MAE 0.35 / 0.24 mm**. The sensor reads grooves at 55-70 % of their
  depth, more attenuated the narrower they are → 1-parameter width-aware correction (`TRUEDEPTH_W0 = 4.7`), frames
  measured one by one (robust to a moving phone), 4+ grooves supported (`estrias` lists all). ~5 s per capture.
  Output still flagged "orientativa" (2 tyres, none worn), confidence capped at 0.5.
- **Siguiente:** a third tyre, ideally WORN (< 3 mm), to confirm the correction → verdict in docs/IDEAS.md.
- **Bloqueado por:** Isaac: captures + caliper truth of tyres with other depths.
- **Necesito de alguien:** nothing from other Claudes. n3: `medir_archivo(path)` is the entry point for /api/n3
  (.json / .json.gz / .json.zz / .ply); for TrueDepth files the answer carries `calibracion` (raw reading, factor), `estrias` (every groove) and the "orientativa" warning.
- **Ofrezco / ya está listo:** `nivel3.profundidad_xr.medir_archivo` (same N3 contract), `truedepth_gain(folder)`,
  `medir_nube` (PLY/OBJ/XYZ), `nivel3/calibracion_tof.py`, protocol in `data/propio/nivel3/tof/README.md`,
  `tof-android/tofcap.apk`, `tof-ios/` (artifact `RodiDepth-ipa`, installed on Isaac's iPhone).

# tof

- **Actualizado:** 2026-11-29 07:04
- **Latido:** 2026-11-29 07:04 · piloto activo · rol tof · clon rodi-tof · equipo MSI
- **Ahora:** **T-197** (Level 5 on Isaac's street car, prio 1, exempt from the freeze): truth by eye in
  data/propio/nivel5/danos.csv (9 damages per video) and four causes fixed in nivel5/api.py + postproceso.py —
  batch answers given as a list, left/right from the walking direction (optical flow), a rejected dent no longer
  drops the scrape merged into it, and exit-only damages are looked up in the entry frames of the same place before
  they are called new. xsara: found 5/9 + 0/9 -> 8/9 + 7/9, correct detections 3/16 + 0/9 -> 8/12 + 6/11, "new"
  between two videos of the same car 8 -> 1 (flagged sin_confirmar); a painted tape is still new. Rodi's five on
  the demo bundle: strict 9/9, lenient 20/27, sides 19/20, unchanged. 76 nivel5 + 24 backend tests green. Details:
  nivel5/README.md (last section). **T-187** (guided multi-view Face ID scan): published, RodiDepth build
  46227962424, NOT yet tried on a phone. T-185 done. T-182 parked (bias needs ground truth).
- **Siguiente:** T-197: rim-edge scuffs (main invention, also on Rodi's undamaged cars with an empty cache) and
  the front-right wing dent the model never reports. T-187 when Isaac's scans arrive (HUMANOS T33).
- **Bloqueado por:** nothing for T-197; T-187 numbers wait for Isaac's scans.
- **Necesito de alguien:** Isaac — HUMANOS T33 (guided scans + caliper per groove). Demo servers: pull + restart
  (Level 5 comparison + Level 2 passes), keep the Level 5 demo cache bundle installed.
- **Ofrezco / ya está listo:** Level 5: `detectar` (sides by walking direction), `comparar` (verified new damages:
  `sin_confirmar`, `visto_en_entrada`), `nivel5/protocolo/puntuar_propio.py`. Level 2: `leer_flanco` second passes
  (`RODI_N2_DOT=0` off). Level 3 Face ID: `medir_archivo` (+ `vistas`, `incertidumbre_mm`), `combinar_medidas`,
  `--scans`, `--twi`, `tof-ios/` (artifact `RodiDepth-ipa`).

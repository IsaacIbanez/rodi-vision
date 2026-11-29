# tof

- **Actualizado:** 2026-11-29 07:22
- **Latido:** 2026-11-29 07:22 · piloto activo · rol tof · clon rodi-tof · equipo MSI
- **Ahora:** **T-197** (Level 5 on Isaac's street car, prio 1; the live demo will be on this car in DAYLIGHT):
  five general causes fixed in nivel5/api.py + postproceso.py — batch answers given as a list, left/right from the
  walking direction (optical flow), a rejected dent no longer drops the scrape merged into it, exit-only damages
  are looked up in the entry frames of the same place before they are called new, and (07:20) rim scuffs get their
  own second look (dropped unless clearly visible). xsara night pair: found 5/9 + 0/9 -> 8/9 + 7/9, correct
  detections 3/16 + 0/9 -> 8/10 + 6/10, false "new" 8 -> 0; a painted tape is still new. Rodi's five on the demo
  bundle: strict 9/9 and lenient 20/27 unchanged, correct detections 20/27 -> 20/24. 77 nivel5 tests green.
  Details: nivel5/README.md (last section). **T-187** (guided multi-view Face ID scan): published, RodiDepth build
  46227962424, NOT yet tried on a phone. T-185 done. T-182 parked (bias needs ground truth).
- **Siguiente:** T-197: score the DAYLIGHT lap as soon as it lands (HUMANOS T34: found/9, false detections, false
  "new" day lap 1 vs lap 2); meanwhile the two misses (front-right wing dent, rear-right peel in the darker video)
  and whether a stronger model sees them. T-187 when Isaac's scans arrive (HUMANOS T33). T-198 (model options
  study) last.
- **Bloqueado por:** nothing for T-197; T-187 numbers wait for Isaac's scans.
- **Necesito de alguien:** Isaac — HUMANOS T33 (guided scans + caliper per groove). Demo servers: pull + restart
  (Level 5 comparison + Level 2 passes), keep the Level 5 demo cache bundle installed.
- **Ofrezco / ya está listo:** Level 5: `detectar` (sides by walking direction), `comparar` (verified new damages:
  `sin_confirmar`, `visto_en_entrada`), `nivel5/protocolo/puntuar_propio.py`. Level 2: `leer_flanco` second passes
  (`RODI_N2_DOT=0` off). Level 3 Face ID: `medir_archivo` (+ `vistas`, `incertidumbre_mm`), `combinar_medidas`,
  `--scans`, `--twi`, `tof-ios/` (artifact `RodiDepth-ipa`).

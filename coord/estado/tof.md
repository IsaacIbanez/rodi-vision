# tof

- **Actualizado:** 2026-11-29 08:14
- **Latido:** 2026-11-29 08:14 · piloto activo · rol tof · clon rodi-tof · equipo MSI
- **Ahora:** **T-200 done** — RodiDepth 3 is the INSTALL CANDIDATE (run 46236243281, HUMANOS T33, uses 1 of 5):
  the web app's look, guided scan with one segment per view, every gate / count / timeout from the rodidepth://
  link, extra data per view (gravity, colour frame, config). Checked without the phone: IPA green, 59/59 checks of
  the link parser and the capture gate (also on six recorded scans), 9 simulator screenshots
  (docs/img/rodidepth_*.png). NOT tried on a real phone. **T-182** (Face ID precise enough for a live demo): A+B
  done — error budget in nivel3/README.md: the same tyre repeats to 0.1-0.15 mm, the error is a per-tyre bias
  (-0.85, +0.10, +0.78 mm) from the groove floor read mixed with the walls. **T-197**: three blocks published
  (xsara night pair found 8/9 + 7/9, correct 8/10 + 6/10, false "new" 0; Rodi's five strict 9/9, correct 20/24),
  demo cache bundle re-exported; waiting for the daylight lap. T-187 closed (lives on in T-182 / T-200).
- **Siguiente:** T-182 C-F: width-dependent gain evaluated leave-one-tyre-out, "scan again" path, known-step
  check, docs/DEMO.md live script — on Isaac's scans with the candidate when they arrive. T-197: score the
  daylight lap when HUMANOS T34 lands. T-198 (model options study) last.
- **Bloqueado por:** nothing. T-182's mean-error target needs per-groove caliper truth (HUMANOS T31 b).
- **Necesito de alguien:** Isaac — install the candidate and run the 5-line script (HUMANOS T33), daylight lap of
  the Xsara (T34), caliper per groove (T31 b). app — rebuild the web (app/src/api.ts changed), pull + restart the
  demo servers, `python -m nivel5.cache_demo import`, keep copying uploaded scans to data/propio/nivel3/tof/demo/.
- **Ofrezco / ya está listo:** RodiDepth link parameters (table in tof-ios/README.md; `RODIDEPTH_AJUSTES` in
  app/src/api.ts). Level 5: `detectar` (sides by walking direction, rim and dent second look), `comparar`
  (verified new damages), `nivel5/protocolo/puntuar_propio.py`. Level 2: `leer_flanco` second passes. Level 3
  Face ID: `medir_archivo` (+ `vistas`, `incertidumbre_mm`), `combinar_medidas`, `--scans`, `--twi`.

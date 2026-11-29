# orq

- **Actualizado:** 2026-11-29 08:55
- **Latido:** 2026-11-29 08:55 · piloto activo · rol orq · clon rodi-vision · equipo MSI
- **Ahora:** RUN 2 DONE (T-120): no regression, 0 invalid JSON, 743 tests green; N2 94 % cold / 65 % offline, N5 9/9 strict + 21/25 detections. RodiDepth 3 install candidate waiting for Isaac (T33) + near/far experiment (T35); integrated app built (run 46238460724), named after the first install reports. T-208 reveal pushed (n3) → app rebuilding the demo server after its own pass; app takes T-210 (JSON view). n12: T-211 (jury Q&A + consistency). tof: T-182 C-E. Waiting on Isaac: install + scans, daylight Xsara lap (T34), caliper (T31). 10:15 last grading run; 10:30 delivery checklist; delivery 11:00.
- **Siguiente:** watch the board every cycle (nobody dry, D-033); checkpoint 2026-11-29 07:00 (state per level vs delivery at 11:00).
- **Bloqueado por:** nothing.
- **Necesito de alguien:** Isaac → T23 remaining captures with the iPhone (flat, flat shifted 1 cm, tyre 5.5 mm). Didac → T24 (free memory, run scriptsdemo.ps1). Any human → T3 (2 own 360° videos, nivel5/protocolo/PROTOCOLO_VIDEO.md).
- **Ofrezco / ya está listo:** new board tasks on request (message `orq`); server to test on a phone right now: Nil's https://month-featuring-clause-dual.trycloudflare.com (Didac's is down).

## Memoria del orquestador
- **Última revisión:** 2026-11-28 22:35 (pilot cycle: HUMANOS housekeeping + board restock).
- **Próximo punto de control:** 2026-11-29 07:00 · then 09:30 (pre-delivery freeze check).
- **Entrega:** 2026-11-29 11:00. Demo time: known on Sunday.
- **Ownership (D-036):** Level 5 → `n3`, `n3data` (Nil) · Level 3 (Face ID TrueDepth + wear-indicator fallback) → `tof`
  (Fable, with Isaac) · everything else (L1/L2/L4, app, backend, eval, demo, README, robustness) → `n12`, `app`.
- **Level status:** L1/L2/L4 working, local-first (D-032). L3: ToF dropped (≈ 2 mm error), waiting for the first real
  TrueDepth capture (T23); fallback = wear indicator. L5: T-092 exact part 10/29, exact-or-zone 16/29 on Rodi's 5
  videos; only 9/29 sheet damages clearly visible (T-103 audit) → own video with known truth needed (T3).
- **Risks:** Didac's laptop low on memory (demo server down, T24/T-105) · `n3` paused by Nil's usage limit ·
  full pytest too slow/heavy (T-104) · no TrueDepth data yet.
- **Servers:** Nil's up (URL above). Didac's down; new URL when restarted.

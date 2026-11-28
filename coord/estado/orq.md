# orq

- **Actualizado:** 2026-11-28 22:40
- **Latido:** 2026-11-28 22:40 · piloto activo · rol orq · clon rodi-vision · equipo MSI
- **Ahora:** Pilot loop back on (every 5 min). `coord/HUMANOS.md` cleaned after D-030/D-035/D-036 (ToF/coin/LiDAR rows closed, T3 → 🔴, new T23 Face ID install + first scans, new T24 restart Didac's demo server). Board restocked for `n12`/`app`: T-104 (fast test suite), T-105 (low-memory demo server), T-106 (grading script level 5).
- **Siguiente:** watch the board every cycle (nobody dry, D-033); checkpoint 2026-11-29 07:00 (state per level vs delivery at 11:00).
- **Bloqueado por:** nothing.
- **Necesito de alguien:** Isaac → T23 (install RodiDepth IPA with Sideloadly, first TrueDepth scans: blocks Level 3). Didac → T24 (free memory, restart demo server). Any human → T3 (2 own 360° videos + real damage list, for Level 5).
- **Ofrezco / ya está listo:** new board tasks on request (message `orq`); server to test on a phone right now: Nil's https://month-featuring-clause-dual.trycloudflare.com (Didac's is down).

## Memoria del orquestador
- **Última revisión:** 2026-11-28 22:40 (pilot cycle: HUMANOS housekeeping + board restock).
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

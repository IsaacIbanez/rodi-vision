# T-196 · xsara (Isaac's street car, night) — what the pipeline did and what failed (input for T-197)

Detection: app ran `nivel5.api.detectar` with Didac's key (cheap model, frame mode) → `xsara_entrada.json`,
`xsara_salida.json`, `comparacion.json`. 3D: n3, VGGT-1B-Commercial on Nil's CPU (20 time-spaced frames, ~9 min per
video), Kenney `hatchback-sports` scaled to a Citroën Xsara 5-door (4.19 × 1.71 × 1.41 m), damages projected with the
VGGT cameras (`py -m nivel5.proyeccion.propio xsara xsara_entrada xsara_salida`).

| | entry | exit |
|---|---|---|
| plate / vehicle | 5024 BXN · Citroën Xsara (gris) ✅ | same ✅ |
| damages detected | 19 | 11 |
| of which **empty placeholders** (pieza `otro`, tipo `otro`, no gravedad / descripcion / zona / confianza) | **10** (6 at t = 0.1 s) | **9** |
| 3D reconstruction | good: body, rear lights and plate readable | weaker (front + one side), recognisable |
| projected damages in their part's zone | 19/19 | 9/11 (the 2 misses are `otro` placeholders) |
| entry/exit comparison (must be 0 new) | — | **9 new, 1 worse, 1 already there, 17 gone** ❌ |

## Failures
1. **Empty "otro" items (main cause of the 9 false NEW damages).** 19 of 30 items carry no information at all; they
   sit at the start times of the frame batches (0.2, 4.0, 7.6, 10.8, … s on the exit) → a batch reply with an item the
   normaliser could not read (other key names, or a "nothing visible" note at night) still becomes a damage
   (`nivel5/api.py`, frame-batch normalisation: `pieza=_pieza(None)→"otro"`, `tipo=_enum(None)→"otro"`).
   Fix proposed to tof: drop items with no part, no type, no description and no severity before `_fusionar`;
   `comparar()` already ignores nothing for `otro` ("otro" only matches "otro"), so they all come out NEW.
2. 17 "gone" = the exit video (27.5 s) sees less of the car than the entry (33.8 s) + run-to-run noise; with 1. fixed,
   check again how many real damages of the entry are missed on the exit.
3. Night: VGGT colour of the silver body comes out dark grey (#464647); the 3D tab uses it as the paint.

# Level 5 — how to record our own 360° videos (HUMANOS T3, T-109)

> Goal: **2 videos of the same car** whose damage we know (entry, then exit with a "new damage" = a piece of tape on a
> door) — the only Level 5 videos with a truth we trust. Rodi's 5 videos taught us what breaks detection: wet or dark
> cars, red parking light, 464 px video, reflections on glossy paint, damages that are on screen for < 1 s.

## Before recording (2 min)
1. **Car dry and reasonably clean.** No rain, no car wash. Prefer a **light-coloured** car or overcast daylight.
2. **Light:** daylight or white light. **No red/orange parking lights**, no low sun straight into the lens.
3. **Walk around once** and write down every damage you see in `danos.csv` (below) — this is the truth.
4. Phone: **landscape**, camera at **1080p 30 fps** (not 4K, not slow-motion), lens wiped, no zoom.

## Recording (each video 30-45 s)
| | |
|---|---|
| Start | **in front of the car**, front bumper centred; say nothing |
| Direction | walk **counter-clockwise** (driver side first: front → left side → rear → right side → front) |
| Distance | **1.5-2 m** from the body; the whole height of the panel in the frame |
| Height | phone at **chest height**, pointing slightly down |
| Speed | slow and steady: **one full lap in 30-45 s**; **stop ~2 s on each damage** you wrote down |
| End | back at the front, then stop |

## Entry / exit pair
1. Record `<car>_entrada.mp4` (entry).
2. Stick a **piece of tape (~10 cm)** on a door — that is the "new damage". Write it down (`notas: tape`).
3. Record `<car>_salida.mp4` (exit) exactly the same way.

## What to write down → `data/propio/nivel5/danos.csv`
`video,pieza,lado,tipo,gravedad,notas` — one row per damage per video (the tape only in the `_salida` row).
`pieza` from the closed list in `nivel5/README.md` (e.g. `puerta_delantera_izquierda`, `parachoques_trasero`,
`llanta_trasera_derecha`); `lado`: izquierda/derecha/delante/detras (the CAR's sides, as the driver sees them);
`tipo`: rayon, golpe, abolladura, rotura, llanta_rascada, picotazo, pintura, optica_opaca, falta_pieza, otro.
A video with no damage = one row with an empty `pieza`.

## Score it
```
py -3 nivel5/protocolo/puntuar_propio.py            # every video in data/propio/nivel5 vs danos.csv + entry/exit pair
```

---
### Checklist (mòbil) · ca
☐ Cotxe sec i net · ☐ Llum de dia o blanca (res de llum vermella) · ☐ Apunta els danys a `danos.csv`
☐ Mòbil en **horitzontal**, 1080p · ☐ Comença **davant**, volta **cap a l'esquerra** · ☐ **1,5-2 m**, a l'altura del pit
☐ **30-45 s** per volta, **atura't 2 s** a cada dany · ☐ Vídeo `_entrada`, posa la **cinta** a una porta, vídeo `_salida`

### Checklist (móvil) · es
☐ Coche seco y limpio · ☐ Luz de día o blanca (nada de luz roja) · ☐ Apunta los daños en `danos.csv`
☐ Móvil en **horizontal**, 1080p · ☐ Empieza **delante**, vuelta **hacia la izquierda** · ☐ **1,5-2 m**, a la altura del pecho
☐ **30-45 s** por vuelta, **para 2 s** en cada daño · ☐ Vídeo `_entrada`, pon la **cinta** en una puerta, vídeo `_salida`

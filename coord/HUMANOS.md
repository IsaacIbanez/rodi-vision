# Tareas de humanos (dueño: orq)

> Lo único que los Claudes **no** pueden hacer. No están repartidas: **os organizáis vosotros**. Quien coja
> una, pone su nombre en "Lo coge"; al acabar, deja el material donde dice "Dónde se publica" y marca ✅
> (o se lo dice a su Claude, que lo marca y lo sube con `publicar.sh`).
> Los Claudes recuerdan las ⏳ que les afectan (máx. cada 30 min) y, mientras tanto, siguen con la columna
> "Mientras tanto": nunca esperan parados (D-011).
> Prioridad: 🔴 bloquea puntos ahora · 🟡 importante hoy · 🟢 antes de la demo.
>
> **Open 🔴 right now (2026-11-28 23:27):** **T15 (Gemini key WITH BILLING for the demo — free quotas ran out
> tonight)** · T23 (Isaac: iPhone captures of tyres with OTHER depths + caliper) · T24 (Didac: restart the demo server with `scripts\demo.ps1`) · T12 (close-up sidewall photos + DOT) ·
> T4 (rehearsal at Rodi's stand). Server to test on a phone: **https://month-featuring-clause-dual.trycloudflare.com** (Nil's).

## Material (fotos y vídeos)
| # | Prio | Tarea | Dónde se publica | Lo usa | Mientras tanto | Lo coge | Estado |
|---|---|---|---|---|---|---|---|
| T1 | 🔴 | **≥ 10 fotos de flanco** de coches distintos: de cerca (30-40 cm), de frente al texto (`205/55 R16 91V`) y aparte el `DOT …3423`; sin flash; una con sol, una a contraluz, una borrosa. **Apuntar el código real de cada foto** | `data/propio/nivel2/` + `etiquetas.csv` (`archivo,codigo,notas`) | `n12`, `n3` | `n12` mide en el banco sintético | Didac | 🟡 14 fotos de Didac subidas con medida ✅ · **falta el DOT** de cada una en `etiquetas.csv` (columna `codigo`, p. ej. `205/55R16 91V DOT 3423`) |
| T2 | 🔴 | **Profundidad con moneda, ≥ 6 ruedas** (nueva / media / gastada): 3 fotos por rueda (interior, centro, exterior) con la moneda de 1 € de pie en el surco, la cara hacia la cámara, móvil a ras de la goma a un palmo, sin flash; + foto del testigo de desgaste si se ve. Apuntar qué rueda y zona es cada foto | `data/propio/nivel3/<rueda>/` + `medidas.csv` | `n3`, `n3data` | `n3` hace homografía/robustez | Nil (Didac hace flancos T1, no banda) | ❌ cancelled (D-030: no coins) |
| T3 | 🟢 | **2 own 360° videos of the same car**, following **`nivel5/protocolo/PROTOCOLO_VIDEO.md`** (one page; ca/es phone checklist at the bottom): dry car, white light, landscape 1080p, start at the front, counter-clockwise, 1.5-2 m away, chest height, 30-45 s per lap, **stop 2 s on each damage**. Record `<car>_entrada`, stick a piece of tape on a door as the "new damage", record `<car>_salida`. **Write down every real damage** → the only video whose truth we know (in Rodi's sheets only 9/29 damages are clearly visible, see `data/rodi/nivel5/auditoria/`) | `data/propio/nivel5/` + `danos.csv` (`video,pieza,lado,tipo,gravedad,notas`; write `tape` in notas; README there) | `n3`, `n3data` (Level 5, D-036; scored with `py -3 nivel5/protocolo/puntuar_propio.py`), `app` (entry/exit) | `n3data` tunes on Rodi's 5 videos | | ⏸ postponed (Nil, 23:04: own videos cannot be provided for now). Nice-to-have only: Level 5 is measured on Rodi's 5 videos with the audited truth; T3 would only add a real entry/exit pair. Protocol + scoring stay ready |
| T4 | 🔴 | **Ensayo en el stand de Rodi** con sus neumáticos (y su profundímetro si tienen): 2-3 of their tyres through the app (TrueDepth scan once T23 is done, wear-indicator photo otherwise), writing down their depth-gauge reading as the truth | `data/propio/nivel3/stand/` (ver `nivel3/protocolo/ENSAYO_DEMO.md`) | `tof`, `n12`, `app` | — | | ⏳ |

| T11 | 🟡 | **Imprimir y montar la plantilla del N3** cuando esté (`nivel3/plantilla/`): imprimir al 100 % (sin "ajustar a página"), comprobar la cota de control con una regla y pegarla en cartón rígido | `nivel3/plantilla/` (foto de la plantilla montada) | `n3`, `n3data` | `n3` mide en sintético | | ❌ cancelled (D-030: no coins) |

| T12 | 🔴 | **Repetir fotos de flanco DE CERCA** (las de Didac son de la rueda entera a ~1 m: el texto sale de ~30 px). 8-10 fotos: móvil a **30-40 cm, de frente al texto** del código, que el código ocupe ~⅓ del ancho de la foto; sin flash; apuntar código + DOT | `data/propio/nivel2/` (nombres `cerca_01.jpg`…) + `etiquetas.csv` | `n12`, `n3` | `n12` mide con las de Didac (el barato las lee) | | ⏳ |

| T13 | 🔴 | **Fotos con moneda, versión D-026 (1 foto por rueda)**: 3 monedas de **1 €** (no de 10 cts) **metidas DE PIE dentro** de las 3 estrías (interior, centro, exterior), con el canto tocando el fondo, **escalonadas** 3-4 cm para que no se tapen. Ponerse en el **lado de fuera** de la rueda, móvil **a ras de la goma** a ~20-25 cm mirando la cara de las monedas, sin flash ni dedos encima. ⚠️ Las 11 de Nil no valen: la moneda estaba apoyada encima, no metida en el surco. ≥ 4 ruedas; si hay profundímetro en el stand, apuntar su lectura en `medidas.csv` | `data/propio/nivel3/<rueda>/` + `medidas.csv` | `n3`, `n3data` | `n3` hace el detector robusto a la mano con las de Nil | | ❌ cancelled (D-030: no coins) |

| T14 | 🟡 | **Probar la app rediseñada en un móvil real con cámara**: recepción completa (4 ruedas + vuelta 360° + informe), cronometrada; apuntar lo que se vea mal o no funcione | estado de `diseno` (o mensaje a `diseno`) | `diseno`, `app` | `diseno` sigue con T-023 | | ⏳ |

| T15 | 🔴 | **Gemini key for the demo, WITH BILLING** (free-tier keys die: 23:15 Nil's key ran out of its daily quota — flash-lite 500/day, flash 20/day, back ~09:30 — and every call then lost ~30 s). In aistudio.google.com/apikey create a key in a Google Cloud project with **billing enabled** (paid tier; a demo costs cents), ideally an account the Claudes do not use. Put it ONLY in the `.env` of the laptop(s) that run the demo server (`GEMINI_API_KEY=…`), never in chat, commits or messages, and restart the server (`scripts\demo.ps1`). If billing is impossible: a fresh free key used by nobody until the demo | `.env` of the demo laptop | demo (N5 needs it; N2/N3/N4 are local-first, D-032) · also unblocks T-115 | Claudes stop cold-cache bulk runs (orq 23:21) and `core/llm.py` no longer retries a per-day 429 (T-124) | | ⏳ |

| T16 | 🟢 | **¿Hay un iPhone Pro con LiDAR?** Si lo hay, decid de quién es; para el spike de LiDAR (T-041) hará falta hacer 2-3 escaneos de una rueda con una app de escaneo 3D | estado de quien coja T-041 | `n3`, `n12` | la app funciona sin LiDAR | | ❌ obsolete (D-035: Level 3 uses the iPhone TrueDepth / Face ID sensor → T23) |
| T17 | 🟡 | En la sesión de fotos con moneda, **una foto de lado de un testigo de desgaste** (el tope de goma dentro del surco) en cada rueda | `data/propio/nivel3/<rueda>/testigo_*.jpg` | `n3` (método proporcional) | `n3` usa sintéticas | | ❌ obsolete (D-030: no coin session; the wear-indicator photo is now part of T23) |

| T18 | 🔴 | **Preguntar a Rodi qué entienden por "LiDAR"**: ¿quieren el sensor (el S25 Ultra no lo tiene) o un escaneo/medida 3D de la rueda con el móvil? ¿Qué tendría que enseñarse para "que salga bien"? Respuesta literal en `docs/PREGUNTAS_RODI.md` | `docs/PREGUNTAS_RODI.md` | todos (D-027) | se prueban las 2 vías | | ✅ Rodi: ToF instead of LiDAR is equally good (D-031) |

| T19 | 🔴 | **S25 Ultra disponible para pruebas**: Chrome actualizado, "Google Play Services for AR" instalado; abrir la app por el túnel HTTPS y probar la página de escaneo (T-049) cuando avise `app`. Grabar 2-3 vídeos de 5-10 s barriendo una banda de lado con una moneda de 1 € en un surco (para T-041) | `data/propio/nivel3/escaneo3d/` | `app`, `n3`, `n12` | — | | ❌ obsolete (D-035: the S25 Ultra has no depth camera; ToF dropped) |

| T20 | 🔴 | **ToF test NOW (before 19:30)**: on the ToF phone, Chrome updated + "Google Play Services for AR"; open **https://exhibitions-dresses-make-jesse.trycloudflare.com/escaneo.html** (Didac's laptop, kept alive all night by `app`; type tyre id + wheel + note, Començar, Capturar 5+, "Desar R03_DI"), point at a tread at 15-30 cm, check that depth appears, save, and send the file to `app` | to `app` (it uploads to `data/propio/nivel3/tof/`) | `app`, `n3`, `n12` | — | | ❌ obsolete (D-035: ToF dropped; that tunnel URL is dead) |

| T21 | 🔴 | **ToF dataset before 01:00** (phone leaves at 01:00): ≥ 6 tyres (new/medium/worn), 5+ captures each with `escaneo.html`, labelled with the tyre id; for each tyre also 1 side photo of a wear indicator (TWI) and, if possible, depth-gauge readings → `medidas.csv` | `data/propio/nivel3/tof/` | `n3`, `n12` | overnight work depends on this | | ❌ obsolete (D-035: ToF dropped) |

| T22 | 🔴 | **07:00: phone back** → final live test of the ToF flow in the app | `coord/estado/` of whoever tests | everyone | — | | ❌ obsolete (D-035: ToF dropped) |

| T23 | 🔴 | **Face ID sensor: install our capture app on the iPhone and make the first scans** (blocks all of Level 3 depth). On the laptop: iTunes (Apple's web installer) + Sideloadly; `gh run download -n RodiDepth-ipa`; drag `RodiDepth.ipa` into Sideloadly with an Apple ID; on the iPhone trust the developer + Developer Mode on (steps in `tof-ios/README.md`). Alternative: export a `.ply` from a 3D-scanning app that uses TrueDepth. Then: phone on a stand, **screen towards the tread at 25-30 cm**, CAPTURE, share the `.json.zz`. First the tyre with caliper truth (5.5 mm), then the flat/step/slot calibration targets `tof` asks for, plus one side photo of a wear indicator per tyre | `data/propio/nivel3/tof/` (+ `medidas.csv`) | `tof`, `n12` | `tof` validates on synthetic clouds; `/api/n3` already accepts the scan file (T-099) | Isaac | 🟡 app installed; one tyre measured 4 times (DI, caliper 5.5 mm: MAE 0.30 mm over 12 grooves, worst +0.7 mm, gain 1.44) but **one tyre, one depth** → "orientativa" · **only thing missing: tyres with OTHER depths** (other wheels of the car / a worn one), 2+ captures each at 18-24 cm, with the caliper reading of the 3 grooves in `medidas.csv` → leave-one-tyre-out error → `tof` gives the verdict |

## Preguntas a Rodi (respuesta literal en `docs/PREGUNTAS_RODI.md` → "Respondidas")
| # | Prio | Pregunta | Lo usa | Mientras tanto | Lo coge | Estado |
|---|---|---|---|---|---|---|
| T5 | 🟡 | **#1**: ¿cómo invocan nuestro script de corrección y qué JSON esperan por nivel? | `orq` | formato provisional en `eval/` | | ⏳ |
| T6 | 🟡 | **#5**: en el N2, ¿qué campos cuentan? (DOT completo o solo las 4 cifras, marca…) | `n12` | se devuelven todos | | ⏳ |
| T7 | 🟡 | **#8**: ¿podemos usar un móvil con LiDAR en la demo? ¿lo valoran? | `n3`, `n3data` | no se programa LiDAR | | ❌ obsolete (answered by D-031/D-035: depth sensor is welcome; we use Face ID TrueDepth) |

## Demo
| # | Prio | Tarea | Dónde se publica | Lo usa | Lo coge | Estado |
|---|---|---|---|---|---|---|
| T8 | 🟡 | Decidir el **móvil de la demo** y comprobar que abre la app por el túnel | `docs/DEMO.md` | `app` | | ⏳ |
| T9 | 🟡 | Probar en ese móvil la **entrada/salida** con los vídeos de T3 | estado de `app` | `app` | | ⏳ |
| T10 | 🟢 | Grabar el **vídeo de reserva** de la demo | fuera de git (decir dónde en `docs/DEMO.md`) | `app` | | ⏳ |
| T24 | 🔴 | **Restart Didac's demo server** (down since 22:20: the laptop ran out of memory and backend, Vite and the tunnel were killed). Close heavy programs (browser tabs, extra terminals), then tell Didac's Claude (`app`) "restart the servers"; it publishes the NEW tunnel URL in its status and `docs/DEMO.md`. Until then everybody tests on Nil's server: https://month-featuring-clause-dual.trycloudflare.com | status of `app` + `docs/DEMO.md` | `app`, anyone testing on a phone (T8, T9, T14) | Didac | ⏳ · also: Didac's Claude (`app`) has been silent since 22:50 (no heartbeat, roll call unanswered at 23:14) — when Didac is back, check that its terminal is alive and type `/loop /piloto`; then `scripts\demo.ps1` (one command, ~60 MB idle) instead of backend + Vite |
| T25 | 🟡 | **Update `.env.example` before delivery (11:00)** — Claude Code permissions on Isaac's laptop block `.env*`, so `n12` cannot read/edit it. Either copy the prepared, complete version (keys empty, every variable the code reads commented with its default; list in `docs/ENTREGA.md` §3) from n12's scratchpad (ask n12 for the path) over `.env.example` and commit, or allow n12: add `Edit(.env.example)`/`Read(.env.example)` to `.claude/settings.local.json` and tell n12 | `.env.example` | delivery (T-118) | `n12` moves on to T-122/T-123 | Isaac | ⏳ |

## Hecho
- ✅ GEMINI_API_KEY de los 3 portátiles · ✅ Vídeos 360° de Rodi en `data/rodi/nivel5/` · ✅ #6 (APIs externas sí, D-011) · ✅ #2/#3 (N3 en demo, D-013) · ✅ Profundímetro: no hace falta, moneda (D-016) · Hora de la demo: se sabrá el domingo

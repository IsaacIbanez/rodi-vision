# Tareas de humanos (dueño: orq)

> Lo único que los Claudes **no** pueden hacer. No están repartidas: **os organizáis vosotros**. Quien coja
> una, pone su nombre en "Lo coge"; al acabar, deja el material donde dice "Dónde se publica" y marca ✅
> (o se lo dice a su Claude, que lo marca y lo sube con `publicar.sh`).
> Los Claudes recuerdan las ⏳ que les afectan (máx. cada 30 min) y, mientras tanto, siguen con la columna
> "Mientras tanto": nunca esperan parados (D-011).
> Prioridad: 🔴 bloquea puntos ahora · 🟡 importante hoy · 🟢 antes de la demo.

## Material (fotos y vídeos)
| # | Prio | Tarea | Dónde se publica | Lo usa | Mientras tanto | Lo coge | Estado |
|---|---|---|---|---|---|---|---|
| T1 | 🔴 | **≥ 10 fotos de flanco** de coches distintos: de cerca (30-40 cm), de frente al texto (`205/55 R16 91V`) y aparte el `DOT …3423`; sin flash; una con sol, una a contraluz, una borrosa. **Apuntar el código real de cada foto** | `data/propio/nivel2/` + `etiquetas.csv` (`archivo,codigo,notas`) | `n12`, `n3` | `n12` mide en el banco sintético | Didac | 🟡 14 fotos de Didac subidas con medida ✅ · **falta el DOT** de cada una en `etiquetas.csv` (columna `codigo`, p. ej. `205/55R16 91V DOT 3423`) |
| T2 | 🔴 | **Profundidad con moneda, ≥ 6 ruedas** (nueva / media / gastada): 3 fotos por rueda (interior, centro, exterior) con la moneda de 1 € de pie en el surco, la cara hacia la cámara, móvil a ras de la goma a un palmo, sin flash; + foto del testigo de desgaste si se ve. Apuntar qué rueda y zona es cada foto | `data/propio/nivel3/<rueda>/` + `medidas.csv` | `n3`, `n3data` | `n3` hace homografía/robustez | Nil (Didac hace flancos T1, no banda) | ❌ cancelled (D-030: no coins) |
| T3 | 🟡 | **2 vídeos 360° del mismo coche** (~30 s, vuelta completa, móvil a la altura del pecho). Entre uno y otro, un trozo de cinta adhesiva en una puerta como "daño nuevo". Apuntar los daños reales (pieza, lado) | `data/propio/nivel5/` + `danos.csv` | `app` (entrada/salida) | `app` usa los vídeos de Rodi | | ⏳ |
| T4 | 🔴 | **Ensayo en el stand de Rodi** con sus neumáticos (y su profundímetro si tienen): T2 con 2-3 de sus ruedas, usando la app | `data/propio/nivel3/stand/` (ver `nivel3/protocolo/ENSAYO_DEMO.md`) | `n3`, `n3data`, `app` | — | | ⏳ |

| T11 | 🟡 | **Imprimir y montar la plantilla del N3** cuando esté (`nivel3/plantilla/`): imprimir al 100 % (sin "ajustar a página"), comprobar la cota de control con una regla y pegarla en cartón rígido | `nivel3/plantilla/` (foto de la plantilla montada) | `n3`, `n3data` | `n3` mide en sintético | | ❌ cancelled (D-030: no coins) |

| T12 | 🔴 | **Repetir fotos de flanco DE CERCA** (las de Didac son de la rueda entera a ~1 m: el texto sale de ~30 px). 8-10 fotos: móvil a **30-40 cm, de frente al texto** del código, que el código ocupe ~⅓ del ancho de la foto; sin flash; apuntar código + DOT | `data/propio/nivel2/` (nombres `cerca_01.jpg`…) + `etiquetas.csv` | `n12`, `n3` | `n12` mide con las de Didac (el barato las lee) | | ⏳ |

| T13 | 🔴 | **Fotos con moneda, versión D-026 (1 foto por rueda)**: 3 monedas de **1 €** (no de 10 cts) **metidas DE PIE dentro** de las 3 estrías (interior, centro, exterior), con el canto tocando el fondo, **escalonadas** 3-4 cm para que no se tapen. Ponerse en el **lado de fuera** de la rueda, móvil **a ras de la goma** a ~20-25 cm mirando la cara de las monedas, sin flash ni dedos encima. ⚠️ Las 11 de Nil no valen: la moneda estaba apoyada encima, no metida en el surco. ≥ 4 ruedas; si hay profundímetro en el stand, apuntar su lectura en `medidas.csv` | `data/propio/nivel3/<rueda>/` + `medidas.csv` | `n3`, `n3data` | `n3` hace el detector robusto a la mano con las de Nil | | ❌ cancelled (D-030: no coins) |

| T14 | 🟡 | **Probar la app rediseñada en un móvil real con cámara**: recepción completa (4 ruedas + vuelta 360° + informe), cronometrada; apuntar lo que se vea mal o no funcione | estado de `diseno` (o mensaje a `diseno`) | `diseno`, `app` | `diseno` sigue con T-023 | | ⏳ |

| T15 | 🟡 | **Clave de Gemini solo para la demo**: con una cuenta de Google que no usen los Claudes, sacar una key en aistudio.google.com/apikey y ponerla en el `.env` del portátil de la demo (backend). No pegarla en ningún clon de los Claudes | `.env` del portátil de la demo | demo (D-021) | — | | ⏳ |

| T16 | 🟢 | **¿Hay un iPhone Pro con LiDAR?** Si lo hay, decid de quién es; para el spike de LiDAR (T-041) hará falta hacer 2-3 escaneos de una rueda con una app de escaneo 3D | estado de quien coja T-041 | `n3`, `n12` | la app funciona sin LiDAR | | ⏳ |
| T17 | 🟡 | En la sesión de fotos con moneda, **una foto de lado de un testigo de desgaste** (el tope de goma dentro del surco) en cada rueda | `data/propio/nivel3/<rueda>/testigo_*.jpg` | `n3` (método proporcional) | `n3` usa sintéticas | | ⏳ |

| T18 | 🔴 | **Preguntar a Rodi qué entienden por "LiDAR"**: ¿quieren el sensor (el S25 Ultra no lo tiene) o un escaneo/medida 3D de la rueda con el móvil? ¿Qué tendría que enseñarse para "que salga bien"? Respuesta literal en `docs/PREGUNTAS_RODI.md` | `docs/PREGUNTAS_RODI.md` | todos (D-027) | se prueban las 2 vías | | ✅ Rodi: ToF instead of LiDAR is equally good (D-031) |

| T19 | 🔴 | **S25 Ultra disponible para pruebas**: Chrome actualizado, "Google Play Services for AR" instalado; abrir la app por el túnel HTTPS y probar la página de escaneo (T-049) cuando avise `app`. Grabar 2-3 vídeos de 5-10 s barriendo una banda de lado con una moneda de 1 € en un surco (para T-041) | `data/propio/nivel3/escaneo3d/` | `app`, `n3`, `n12` | — | | ⏳ |

| T20 | 🔴 | **ToF test NOW (before 19:30)**: on the ToF phone, Chrome updated + "Google Play Services for AR"; open **https://exhibitions-dresses-make-jesse.trycloudflare.com/escaneo.html** (Didac's laptop, kept alive all night by `app`; type tyre id + wheel + note, Començar, Capturar 5+, "Desar R03_DI"), point at a tread at 15-30 cm, check that depth appears, save, and send the file to `app` | to `app` (it uploads to `data/propio/nivel3/tof/`) | `app`, `n3`, `n12` | — | | ⏳ |

| T21 | 🔴 | **ToF dataset before 01:00** (phone leaves at 01:00): ≥ 6 tyres (new/medium/worn), 5+ captures each with `escaneo.html`, labelled with the tyre id; for each tyre also 1 side photo of a wear indicator (TWI) and, if possible, depth-gauge readings → `medidas.csv` | `data/propio/nivel3/tof/` | `n3`, `n12` | overnight work depends on this | | ⏳ |

| T22 | 🔴 | **07:00: phone back** → final live test of the ToF flow in the app | `coord/estado/` of whoever tests | everyone | — | | ⏳ |

## Preguntas a Rodi (respuesta literal en `docs/PREGUNTAS_RODI.md` → "Respondidas")
| # | Prio | Pregunta | Lo usa | Mientras tanto | Lo coge | Estado |
|---|---|---|---|---|---|---|
| T5 | 🟡 | **#1**: ¿cómo invocan nuestro script de corrección y qué JSON esperan por nivel? | `orq` | formato provisional en `eval/` | | ⏳ |
| T6 | 🟡 | **#5**: en el N2, ¿qué campos cuentan? (DOT completo o solo las 4 cifras, marca…) | `n12` | se devuelven todos | | ⏳ |
| T7 | 🟡 | **#8**: ¿podemos usar un móvil con LiDAR en la demo? ¿lo valoran? | `n3`, `n3data` | no se programa LiDAR | | ⏳ |

## Demo
| # | Prio | Tarea | Dónde se publica | Lo usa | Lo coge | Estado |
|---|---|---|---|---|---|---|
| T8 | 🟡 | Decidir el **móvil de la demo** y comprobar que abre la app por el túnel | `docs/DEMO.md` | `app` | | ⏳ |
| T9 | 🟡 | Probar en ese móvil la **entrada/salida** con los vídeos de T3 | estado de `app` | `app` | | ⏳ |
| T10 | 🟢 | Grabar el **vídeo de reserva** de la demo | fuera de git (decir dónde en `docs/DEMO.md`) | `app` | | ⏳ |

## Hecho
- ✅ GEMINI_API_KEY de los 3 portátiles · ✅ Vídeos 360° de Rodi en `data/rodi/nivel5/` · ✅ #6 (APIs externas sí, D-011) · ✅ #2/#3 (N3 en demo, D-013) · ✅ Profundímetro: no hace falta, moneda (D-016) · Hora de la demo: se sabrá el domingo

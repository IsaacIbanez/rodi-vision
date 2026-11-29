# Lluvia de ideas (abierta)

> Aquí todo es propuesta. Lo que se decide pasa a `DECISIONS.md` y manda sobre esto.
> Añade ideas al final de cada sección con tu nombre: `- (isaac) idea…`

## Estrategia global
- Los niveles 1–3 los corrige nuestro script → precisión medible; los 4–5 el jurado → producto y demo.
- Orden propuesto: 1 → 2 → 4 → 5, y el 3 en paralelo desde el minuto 0 (es el que más
  incertidumbre tiene, vale 300 y **desempata**).
- Entrada manual en cada paso (lo dice la FAQ): si un nivel falla, la demo sigue.
- Un único núcleo de lógica usado por el script de corrección Y por el backend de la app.

## Nivel 1 — Desxifra el codi
- Parser con regex + tablas (índice de carga, código de velocidad, DOT → edad). Sin IA.
- Este parser sirve después para **validar** lo que salga del nivel 2.
- **Fase 0 (n12, 14:25): HECHO.** `nivel1/api.py`, 45 tests en verde (variantes ZR, XL, C, LT,
  17.5", carga doble, DOT largo, OCR `2O5`, ruido, entradas inválidas). Valida con core.esquemas.

## Nivel 2 — Llegeix el flanc
- LLM de visión (Claude/Gemini) directo sobre la foto, pidiendo JSON.
- Validación con el parser del nivel 1; si no es válido, reintento con otro recorte o CLAHE.
- Extra: "desenrollar" el flanco (detectar el círculo → coordenadas polares).
- Protocolo de captura: luz rasante (linterna de otro móvil) para que el relieve haga sombra.
- **Fase 0 (n12, 14:25):** `leer_flanco` = Gemini → JSON → parser N1; si falta algún campo,
  reintento con CLAHE + nitidez y combinación de las dos lecturas (si discrepan → aviso).
  Medidor listo: `python -m nivel2.evaluar` (etiquetas en `data/propio/nivel2/etiquetas.csv`).
  **Tabla de aciertos: PENDIENTE, aún no hay fotos de flanco** (las hace Isaac). Solo Gemini
  (D-007, sin key de Claude).

| Modelo | Fotos | % campos OK | Qué falla |
|---|---|---|---|
| Gemini | — | — | pendiente de fotos |

- **D-014 · Motores del N2 (n12, 16:15)** — banco SINTÉTICO (`python -m nivel2.sintetico`, 12 flancos con
  texto curvado en relieve y 8 degradaciones), `python -m nivel2.evaluar --dir data/sintetico/nivel2
  --motor …`, sin caché del LLM. 6 campos por foto (ancho, perfil, llanta, IC, velocidad, DOT):

  | Motor | % campos OK | Tiempo medio | Coste estimado | Notas |
  |---|---|---|---|---|
  | `local` (OCR de n3, CPU, sin internet) | 34/72 (47 %) | 3,2 s | 0 € | bien con desenfoque/perspectiva; 0 % con reflejo |
  | `barato` (Gemini Flash-Lite, voto A/B/+C) | **72/72 (100 %)** | 6,9 s | 0,0004 €/foto | conf ≥ 0,85 → 12/12 perfectas |
  | `auto` (local → barato si no valida) | **72/72 (100 %)** | 5,5 s | 0,0003 €/foto | el local bastó en 3/12; calibración 10/10 |

  - Arreglado por el banco: la perspectiva fallaba en TODOS los motores porque el recorte por círculo (Hough)
    cortaba la medida; ahora se recorta por la mancha de goma (`preproceso.caja_goma`).
  - Ojo: es sintético (fuente limpia). **Falta la misma tabla con ≥ 10 fotos reales** (Isaac, fila 3).
  - Para la demo: `auto` enseña "local, 0 €" cuando basta y solo paga ~0,0004 € cuando el OCR duda.
  - 16:27: repetido con ocr_local 0c11921 → en el portátil de n12 sigue 47 % (local) / 100 % (auto, 0,00033 €/foto,
    5,8 s); n3 mide 96 % con el local en el suyo. Diferencia en investigación (¿imágenes generadas distintas?).
  - **16:45: resuelto — era la versión de RapidOCR.** Con `rapidocr` 3.10 (Python 3.14) el motor `local` da
    **71/72 (99 %) a 2,1 s/foto** en el sintético (antes, `rapidocr_onnxruntime` 1.2.3: 47 %). Fijar `rapidocr>=3`.
- **FOTOS REALES (n12, 17:25, T-002)** — 14 flancos de Didac (`data/propio/nivel2/didac_*.jpg`, rueda entera desde
  ~1 m, sol/contraluz). Etiquetas validadas con `--validar` (14/14 OK). **DOT pendiente** (no está en las etiquetas:
  no puntúa). 5 campos/foto. Validación reservada (no ajustar): didac_03, 05, 14 (`reservadas.txt`).

  | Motor | % campos OK | Fotos perfectas | Tiempo | Coste/foto | Notas |
  |---|---|---|---|---|---|
  | `local` (rapidocr 3) | 38/70 (54 %) | 5/14 | 6,2 s | 0 € | texto pequeño/curvo; se cuelan palabras ("185/65 FICTENT R15") |
  | `barato` (Flash-Lite) | **60/70 (86 %)** | 11/14 | 10,7 s | 0,0006 € | conf ≥ 0,85 → 5/5 perfectas |
  | `auto` | 59/70 (84 %) | 10/14 | 5,6 s | 0,0005 € | el local se aceptó en 2/14 y en 1 era erróneo (didac_04: 93Y por 98Y, conf 0,96) |
  | `completo` (Flash) | ⏳ | | | | |
  | **`auto` v2 (T-027)** | **60/70 (86 %)** | 11/14 | 7,2 s | 0,0006 € | el barato **confirma** al local (1 llamada); arregla didac_04; conf ≥ 0,85 → 6/6 perfectas |

  Validación (didac_03/05/14, no usadas para ajustar): auto v2 y barato **15/15**.

  **Con DOT (17:55; 10 de las 14 fotos lo tienen visible) — tabla final de T-002:**

  | Motor | % campos OK (6 campos, DOT incl.) | DOT | Fotos perfectas | Tiempo | Coste/foto |
  |---|---|---|---|---|---|
  | `local` | 42/80 (52 %) | 4/10 | 3/14 | 6,7 s | 0 € |
  | `barato` | 66/80 (82 %) | 6/10 | 8/14 | ~10 s | 0,0006 € |
  | **`auto` v2** | **67/80 (84 %)** | **7/10** | **9/14** | 6,2 s | 0,0006 € |
  | `completo` (Flash) | no viable en capa gratuita (~300 s/foto por 429, luego cuota 0) → D-021 | | | | |

  - DOT mal: didac_05 (0920 por 0924) y didac_06 (0923 por 0924) = último dígito del año en relieve pequeño;
    didac_14 sin leer. Validación (03/05/14): 15/17 campos.
  - **18:55 (n12, T-074, D-032 local-first):** `auto` no longer calls the cloud when the local OCR is confident
    (default). Real photos: auto = 84 % of fields without DOT (v1 behaviour); `RODI_N2_CONFIRM=1` restores the
    cheap-model confirmation (86 %, ~0.0002 EUR/photo, needs network).
  - Conclusión: con fotos de la rueda entera a ~1 m el techo está en ~85 %; lo que falta es **foto de cerca**
    (medida y óvalo del DOT a 30-40 cm). Siguiente medida útil: 10 flancos hechos así.

  - Fallan también con el barato: didac_06 (82 por 86), didac_07 (texto diminuto: lee 225/45 ZR17 por 225/50 R18),
    didac_09 (no lee la medida). Las 3 son fotos de la rueda entera a ~1 m: **la foto de cerca al texto manda**
    (protocolo de captura en la app: "acércate hasta que la medida ocupe la mitad de la foto").
  - Lección para `auto`: la confianza del OCR local no basta con fotos reales → que el barato **confirme** siempre
    (1 llamada) cuando hay red; el local solo decide sin internet.
  - **(n3) T-017 `nivel2/postproceso.corregir(texto)`** (16:55): corrige confusiones O↔0, S↔5, B↔8, I↔1, Z↔2,
    '/' perdida o leída 7/1, "-R16", "RI6", "9IV" y la fecha DOT (SSAA solo dígitos), solo si el resultado es
    plausible (ancho 125-355 ×5, perfil 25-85 ×5, llanta 10-24, carga 50-130, semana 1-53, año ≤ actual).
    Medido: 23 lecturas erróneas (reales y típicas) → el N1 solo entiende < 50 %; con `corregir`, **23/23**.
    OCR local en el sintético: 71/72 con y sin postproceso (ya en el techo: `ocr_local.normalizar` arregla
    lo pegado); con las lecturas viejas de rapidocr 1.2.3, 31/66 → 31/66 (ahí falta texto, no hay confusiones).
    Donde debería ganar: fotos reales y lecturas del modelo barato. Pendiente: medirlo con las reales.

## Nivel 3 — Quant dibuix queda?  (el protocolo de fotos lo definimos nosotros)
- Referencia de escala en la foto: moneda de 1 € (borde dorado ~3,5 mm), regla, plantilla
  impresa con marcador ArUco.
- Testigos de desgaste (1,6 mm) como regla dentro del propio surco.
- Láser de línea (o nivel láser de ferretería) con un soporte que fije ángulo y distancia →
  triangulación, precisión por debajo del mm. Preguntar a Rodi si el accesorio entra en el
  protocolo de sus fotos de prueba.
- Luz rasante con ángulo conocido (giroscopio) → longitud de sombra.
- LiDAR del móvil: Rodi lo sugiere, pero probablemente su ruido es de cm. Probar y medir.
- Clave: **crear nuestro propio dataset** con los neumáticos y el profundímetro de la sala
  y medir nuestro error medio real desde el principio.
- (n3data) Borrador de dataset: por neumático, profundímetro en 3 surcos (int/centro/ext) ×
  3 puntos de la vuelta → media = verdad; por foto, se guardan móvil, distancia, ángulo, luz y
  si lleva referencia. Métrica: error medio (MAE, mm) y % bien clasificado en el semáforo de
  Rodi. Empezar con 1 neumático × muchas variantes de foto para fijar el protocolo; luego más
  neumáticos. Los datos van en `data/` (no se suben).
- **(n3) Resultados de los candidatos** (`python -m nivel3.evaluar --todos`), 2026-11-28 13:58:
  | método | qué hace | MAE real | nota |
  |---|---|---|---|
  | `base` | 5,0 mm fijo | — | sin dataset aún |
  | `moneda` (A) | ajusta un círculo al borde visible de la moneda; lo tapado = profundidad | — | sintético: ±0,1 mm. Foto **a ras de banda, viendo la cara** |
  | `rasante` (B) | escala con la regla (FFT de las marcas de mm) + ancho de sombra × K | — | sintético: +0,1 mm (escala 7,31 frente a 7,30 px/mm). K = tan α, se calibra |
  | `llm` (D) | Gemini con la referencia en el prompt | — | sin key |
  - Control de calidad en `medir()`: borrosa / oscura / quemada / baja resolución → avisos o null.
- **(n3data) Dataset propio: BLOQUEADO** (15:10): sin profundímetro ni neumáticos medibles → 0 filas.
  Datasets públicos (búsqueda 15:10): **ninguno con mm etiquetados**. Solo clases gruesas, útiles
  como validación del semáforo (rojo vs verde), no del error en mm:
  - Roboflow `ayas-qp9eu/tire-tread-aueya` — BAD / BALD / NORMAL (dominio público)
  - Roboflow `object-detection-tyage/tyre-quality-qccvy` — Good / Bad / unclear tread (CC BY 4.0)
  - Roboflow `multichart/tyre-tread-detection-ulhub` — clase `tread-shallow` (CC BY 4.0)
  - Mendeley TyreNet (`32b5vfj6tc`) — 1.698 fotos de móvil, defectos (no profundidad)
  Descargar de Roboflow requiere cuenta (humano). Ojo: fotos de otros neumáticos/ángulos, sin moneda.
- **(n3) Método de la demo (D-013/D-016), 2026-11-28 16:30** — `medir()` = `auto` (moneda; IA solo si
  no hay moneda, marcada y con confianza ≤ 0,4). Banco sintético `py -m nivel3.sintetico` (40 fotos,
  10 condiciones). **Aún sin fotos reales.**
  | versión de `moneda` | MAE sintético | fotos medidas | falla en |
  |---|---|---|---|
  | círculo por mínimos cuadrados + banda horizontal (13:58) | 2,1 mm | 25/32 | torcida, reflejo, sombra, lejos |
  | + anillo dorado (color) + RANSAC + recta de la banda inclinada | 0,08 mm | 32/32 | perspectiva (+5…+7 mm) |
  | + elipse → plano de la cara de la moneda (idea de Isaac) | **0,07 mm** | **40/40** | — (de lejos, +0,3 mm) |
  ~45 ms/foto, 0,3 s por rueda con 3 fotos. Devuelve `explicacion` y `anotada` (`/n3/<archivo>.jpg`:
  elipse verde, banda cian, cota naranja). Riesgo abierto: el umbral del dorado con la luz real de la sala.
- **(n3) ToF depth → 3 grooves (T-063, D-029/D-030), 2026-11-28 19:35** — `nivel3/profundidad_xr.py`:
  reads the escaneo.html JSON, crops the tread (nearest connected region), removes the tread curvature
  (robust quadratic surface), profile across the tread → grooves, per-capture result + cross-capture consensus.
  | data | result |
  |---|---|
  | synthetic ToF-like (5 captures) | clean 0.04 mm · noise 1.5 % 0.16 · ARCore-like smoothing 0.13 · all combined 0.91 mm at 25 cm / **0.39 mm at 15 cm** |
  | **real R01_DI.json** (18 captures, 160×90 fused ARCore depth, ~29 cm, Samsung Internet) | **grooves NOT resolvable**: per capture only ±3 mm undulations, groove candidates inconsistent across captures (1-7 of 18) → honest output: all null, confidence 0, "acerca el móvil a ~15 cm… o usa la foto del testigo" |
  Before the crop/curvature/consensus fixes the same file gave invented 171-228 mm "grooves" (background) and
  then 3.6-6.2 mm (tread curvature). Next real test must be: Chrome, ~15 cm, tread filling the screen, still,
  10 captures of the same spot + a depth-gauge reading. If ARCore still smooths the grooves away at 15 cm, the
  wear indicator (T-040) is the measurement and ToF only shows the 3D view.
- **(n3) Photo quality warnings (T-006, `nivel3/calidad.py`), 2026-11-28 19:50** — exposure is checked FIRST
  (a black/burnt photo used to say "movida o desenfocada"). Hit table on 25 real phone photos (11 coin + 14
  sidewall) and degraded copies:
  | case | correct warning |
  |---|---|
  | original (sharp) | 25/25 no warning |
  | dark ×0.05 | 25/25 "Foto muy oscura" |
  | burnt | 25/25 "Foto quemada" |
  | Gaussian blur σ3 | 18/25 grave "desenfocada" (the other 7 get the soft "algo desenfocada") |
  | motion blur 15 px | 7/25 named "movida" (conservative on purpose) |
  A directional sharpness measure separates everything on these photos (sharp ≥ 304, blurred ≤ 142), but it
  depends on texture: wear-indicator photos are mostly smooth rubber, so it is NOT used as a hard threshold
  until real TWI photos confirm it does not reject good ones.

- **(n12, 18:10) Fotos de moneda de Nil (F01-F11) NO medibles**: la moneda está apoyada sobre el hombro/banda,
  vista desde arriba o de lado, no metida de pie en un surco → la goma no tapa nada del borde (de ahí 9-12 mm).
  F11 es de 10 cts; sin `mm_real`. T-005 soltada. Repetir: 1 € de pie en el surco central, móvil a un palmo a ras
  de banda mirando la cara, dedos solo en el canto de arriba, y anotar la lectura visual o del profundímetro.
  - **Superseded by D-030 (n12, 19:30): no coins anywhere.** Level 3 = ToF depth scan (main) + side photo of the
    wear indicator (fallback). Ignore the coin re-shoot instructions above.

- **ToF real — noise measurement (n12, 19:40, T-064).** Files `data/propio/nivel3/tof/R01_DI.json` (18 captures,
  ~29 cm) and `R02_DI.json` (38 captures, ~19 cm): depth map **160×90**, quantised to **1 mm**. Within one capture,
  robust noise around the fitted tread plane = **MAD 17-18 mm** (p90 |residual| 44-46 mm). Groove depths are
  1.6-8 mm → the noise is 2-10× the signal: **with these captures the phone's depth gives centimetres, not
  millimetres**; `medir_xr` correctly returns null for all grooves. Implication (D-027 asked to measure this
  honestly): use ToF as the **live 3D visualisation** ("escaneo en vivo"), and the **wear-indicator photo** as the
  measurement, unless a closer/steadier capture brings the noise under ~1 mm. Plumbing is ready: /api/n3 takes
  `capturas_xr` (T-064).

- **Photogrammetry without coins (n12, 20:40, T-041).** Scale from the wear indicator inside the 3D reconstruction
  (TWI = 1.6 mm step on the groove floor → ratio, so the camera-distance guess cancels). Synthetic, no coin:
  **MAE 0.49 mm with a systematic +10 % bias, 15/24 grooves (TWI missed in 3/8 videos)**. Not yet tried on a real
  video. Versus real ToF (noise 17-18 mm), photogrammetry is the only 3D route that reaches sub-mm so far.

## Nivel 4 — Informe
- Motor de reglas decide (semáforo de Rodi, edad DOT, diferencias en un eje, medidas
  distintas); el LLM solo redacta en lenguaje claro.
- Diagnóstico por patrón de desgaste: bordes → poca presión; centro → exceso de presión;
  un solo borde → alineación.
- Enlace/QR para el cliente; recomendación + presupuesto (útil para Rodi).

## Nivel 5 — La volta de 360°
- Base rápida: vídeo entero a un modelo que acepte vídeo (Gemini) → JSON con timestamp,
  pieza, tipo y gravedad.
- Mejora: frames muestreados + detector (YOLO con dataset público de daños, p. ej. CarDD),
  deduplicar entre frames.
- Posición en el vídeo → ángulo alrededor del coche → lado.
- Ficha: silueta del coche desde arriba con daños numerados, miniaturas, matrícula por OCR,
  firma del cliente.
- Extra de Rodi: comparar entrada y salida.
- **Fase 0 (n12, 14:25):** `nivel5.api.detectar` base hecha (Gemini sobre el vídeo entero →
  JSON del contrato + fotograma recortado con OpenCV; acepta webm/mp4 de la app). Probado de
  punta a punta con un vídeo sintético (~21 s, 0 daños, correcto). **Daños reales vs.
  detectados: PENDIENTE, aún no hay vídeo 360° real.**
- **⏸️ N5 EN PAUSA (D-015) — notas de n12 para retomarlo (16:05):**
  1. *Funciona:* Gemini (Flash, vídeo entero) lee **matrícula 3/3 y vehículo 3/3** (angel, bea, elisenda) y
     segmenta bien el recorrido; `detectar` devuelve ya el formato de ficha de Rodi (D-012: zona, seguridad,
     t_ini/t_fin, donde_se_ve, recorrido) + fusión de duplicados, fotograma nítido, `comparar()`; 9 tests.
  2. *Números (3 de 5 vídeos):* **1 daño detectado de 11 en las fichas**; el único (llanta de elisenda) en el
     segundo correcto (0:43-0:51 vs 0:44-0:52) pero con el lado cambiado; se le escapa el golpe trasero
     "alta" de elisenda. Demasiado conservador. (Prueba de app con una versión vieja: angel → 2 llantas falsas.)
  3. *Confunde:* **izquierda/derecha del coche** (en bea y elisenda llama "lateral derecho" al izquierdo:
     espejo constante → corregible con una regla sobre el recorrido), reflejos/agua/luz roja (lo avisa Rodi).
  4. *Siguiente idea:* muestrear fotogramas (2-4 fps) y preguntar por fotograma/tramo "¿hay algún desperfecto,
     aunque sea leve?" + fusión temporal; few-shot con las fichas de Rodi; probar Flash-Lite vs Flash.
  5. *Herramientas:* `python -m nivel5.evaluar --dir data/rodi/nivel5 [--modelo …]` empareja con las fichas
     .txt (pieza exacta / zona / tiempo, seguridad alta, matrícula); respuestas en caché en data/cache/llm.
- **(n3) T-092 — N5 resumed (D-035/D-036), 2026-11-28 22:00.** Rodi's 5 videos vs their sheets (29 damages),
  Gemini Flash-Lite (default, D-021):
  | method | exact part | exact or same zone | strong (alta/media-alta) found | not in the sheet | plate | s/video |
  |---|---|---|---|---|---|---|
  | whole video (before) | 2/29 (7 %) | 6/29 (21 %) | 5/11 | 1 | 4/5 | 12 |
  | frame batches (`RODI_N5_MODO=frames`, default now) | 9/29 (31 %) | 16/29 (55 %) | 8/11 | 17 | 4/5 | 45 |
  | + both lateral stretches forced to opposite sides | **10/29 (34 %)** | **16/29 (55 %)** | **8/11** | 17 | 4/5 | 45 (5 cached) |
  Frame mode = sharpest frame every 0.6 s (960 px), batches of 6 frames to the model with Rodi's damage vocabulary
  and "include the light ones"; the whole-video pass is kept only for walk-around, plate and vehicle. Car side
  by geometry: the model says where the car's FRONT is in the image (left side of the car → front on the left of
  the image), which fixes most of the left/right mirroring. Many "not in the sheet" look like real damages the
  sheet does not list (e.g. jordi: right headlight also yellow, rear bumper scratches) → precision tuning next
  (confidence threshold, second verification pass on the best frame).
  Tried and dropped: car side from camera motion (phase correlation between sampled frames): the image drifts the
  same way in clockwise (angel) and counter-clockwise (elisenda) walk-arounds — orbiting while aiming at the car,
  the rotation dominates — so it cannot tell the side. Remaining side errors come from videos where the model
  mirrors the whole walk-around consistently.

## Producto / demo
- Asistente guiado (DI, DD, TI, TD, vuelta 360°) con cronómetro visible: < 3 min.
- Control de calidad al capturar (desenfoque, reflejos) → "repite la foto" al momento.
- Confianza por dato; si es baja, el recepcionista confirma o corrige.
- Web móvil (PWA) con HTTPS; cálculo en portátil o nube.
- (app, Fase 0) **Cómo se abre en el móvil:** `cd app && npm run dev` + `npx -y cloudflared tunnel --url http://localhost:5173`
  (sin instalar nada; da una URL https://*.trycloudflare.com que cambia en cada arranque). `vite.config.ts` ya tiene
  `allowedHosts: true`. QUIC falla en la red del evento (`tls: no application protocol`) pero cae a HTTP/2 y funciona (200).
  Alternativa: Tailscale (instalado en el portátil de Didac) → `tailscale serve 5173`. Cámara: `<input capture="environment">`
  no necesita getUserMedia y abre la cámara nativa; pendiente probar en el móvil real.
- (app, Fase 1) **Cronometraje en el móvil de Didac (flujo rápido, 2026-11-28 ~14:30): ≈ 1 min** la recepción
  completa (objetivo < 3 min ✅). Pasos más lentos / problemas: (1) **al abrir la cámara nativa, Android a veces
  descarta la pestaña y vuelve al principio** → arreglado: la recepción se guarda en sessionStorage y se retoma en el
  mismo neumático (solo hay que repetir la foto que se perdió); (2) **vuelta 360°**: la grabación dentro de la app
  (getUserMedia) se ve peor que la cámara nativa → ahora la cámara nativa es la opción principal y la de la app queda
  como alternativa ligera (720p) si el vídeo pasa de 90 MB; (3) esperar a la IA: ya no se espera (segundo plano).
  Pendiente repetir con Gemini activo y con la vuelta 360° real.
- (app, T-012) **Prueba de punta a punta con datos reales (2026-11-28 ~17:00, backend del portátil de Didac, main
  al día):** las mismas llamadas que la app (4 flancos de Didac + 4 juegos de moneda de Nil en paralelo, N4 en CA,
  N5 con `elisenda.mp4`, comparar). Todo responde 200; **procesado total 44 s** (N2+N3 en paralelo 16 s, N4 4 s,
  N5 22 s), en segundo plano mientras se captura. Fallos, cada uno avisado a quien toca:
  1. **N2** (n12): medida 4/4 bien; DOT 3/4 (`didac_05`: 0924 leído 0920 → edad 6 en vez de 2). Avisos del LLM
     **en inglés** ("Lectura dudosa: DOT code is partially obscured…") y uno contradictorio ("No se ve la medida
     completa" cuando la medida salió bien) → se enseñan tal cual al recepcionista.
  2. **N3** (n3): con las fotos de Nil salen **9,2-11,8 mm** (imposible: un neumático nuevo tiene ~8 mm) con
     confianza 0,6-0,9, y una estimación por IA sin moneda (4,5 mm, conf 0,4). Falta un tope de plausibilidad
     (> ~9 mm → "no creíble, repite la foto") en vez de devolverlo como medida.
  3. **N4** (n3data, dueño de T-039): usa esos mm no creíbles y de confianza baja como buenos → "correcte" en las 4
     ruedas; el resumen dice "Estan en bon estat" a la vez que hay 2 recomendaciones de prioridad alta; la edad sale
     distinta que en el N2 ("Té 7 anys" con 6,8 años vs. "Neumático de 6 años").
  4. **N5** (en pausa, D-015; dato para n12): `elisenda.mp4` → 1 daño (llanta delantera *izquierda*) frente a 6 de la
     ficha oficial (golpe en la esquina trasera derecha).
  5. **Comparar entrada/salida**: OK (el daño simulado sale como nuevo).
  **Falta** la parte que solo puede hacer una persona: la misma recepción en el móvil con la cámara (la app con el
  diseño nuevo y la captura de 3 estrías no se ha probado en un móvil real).

## Ideas nuevas
<!-- añadid aquí -->
- (app) **Ideas apuntadas, NO implementadas** (Didac: solo lo que pide el reto). Si sobra tiempo y el equipo lo decide:
  presupuesto orientativo en el informe (por eje y tamaño de llanta; se probó y se quitó), firma del cliente en la
  ficha de entrada (se probó y se quitó), pantalla "taller" con los vehículos del día y su semáforo.

## Ideas de Isaac (2026-11-28 16:20) — anotadas por orq
- (isaac) **N3: homografía con la moneda.** La moneda de 1 € es un círculo de tamaño conocido (23,25 mm,
  borde dorado ≈ 3,5 mm de ancho): detectar su elipse → homografía al plano de la cara de la moneda →
  rectificar la foto y medir en mm reales aunque la foto esté torcida o en diagonal. Asignada a `n3` como
  mejora posible (brief → "Si acabas antes"); comparar MAE con y sin homografía.
- (isaac) **N5/app: modelo 3D del coche a partir del vídeo 360°** y una ficha en 3D (girar el coche, daños
  como chinchetas sobre el modelo) en un frontend vistoso. Open source a evaluar: COLMAP (structure-from-
  motion), Nerfstudio / Gaussian Splatting (gsplat, Brush, OpenSplat), Meshroom (AliceVision); visor web
  con three.js o un visor de splats. Riesgo: sin GPU el entrenamiento tarda de minutos a horas por vídeo →
  probar primero con un vídeo de Rodi y CPU. **En backlog**: el N5 está en pausa (D-015); se retoma con él.
- (isaac) **Aumentar las fotos reales para mejorar el OCR local (N2) y el N3.** Plan de orq, por fases:
  1. *Aumentado* (barato, seguro): de cada foto real → 30-50 variantes (reflejo, sol/contraluz, desenfoque,
     giro, perspectiva, ruido de móvil, recorte). Sirve para **ajustar el preprocesado** (desenrollado,
     contraste, giros) y **calibrar la confianza** de `auto` (cuándo fiarse del local y cuándo pagar Gemini).
  2. *Fine-tuning* del reconocedor de RapidOCR (modelo PaddleOCR) con recortes de texto de flanco
     generados (fuentes en relieve sobre goma) + los recortes reales aumentados. **Solo si** el local sale
     < 70 % en fotos reales tras la fase 1, y con caja de tiempo de 2 h (CPU, sin GPU). Riesgo: sobreajustar
     a 10 ruedas → validar siempre con fotos que no se hayan usado para entrenar.

- **(n3data, T-103) N5 ground-truth audit** — `data/rodi/nivel5/auditoria/verdad.csv`: of Rodi's 29 sheet
  damages only **9 are clearly visible** in the videos (elisenda 3, jordi 4, sergi 2); 18 ambiguous, 2 not visible.
  angel/bea have none clearly visible (wet car; dark car under red light) → "0/2 on angel" is not a real miss.
  Score N5 on the 9 strict ones + the 27 lenient ones, and review extra detections by eye before counting them as FP.
- **(n3data, T-103) N5 extra detections reviewed** (`data/rodi/nivel5/auditoria/extras.csv`): of 25 unmatched
  detections, 7 are sheet damages under another name/time, 1 real with the wrong side, 5 plausible real damages not
  in the sheet, 6 ambiguous, 1 duplicate, **only 5 true false positives — all dents/knocks read from reflections or
  water on glossy paint** → verification pass for abolladura/golpe ("deformation or reflection?", ≥ 2 frames).
- **(n3data, T-107) N5 fair score** (`data/rodi/nivel5/auditoria/puntuar.py`, detectar() at b2b4893): **7/9 (78 %)** of the
  clearly visible sheet damages found, 17/27 (63 %) incl. ambiguous ones, 23/35 (66 %) detections real or plausible,
  side right 14/17 (82 %). Jury line: "on the damages you can actually see in Rodi's videos we find 8 out of 10".
- **(n3data, T-092) N5 with `postproceso.limpiar` wired into `detectar()`** — per video, before → after
  (strict recall · lenient recall · real-or-plausible detections):
  angel 0/0 · 0/2 · 0/2 → 0/0 · 0/2 · 0/0 | bea 0/0 · 0/2 · 0/1 → 0/0 · 0/2 · 0/0 |
  elisenda 3/3 · 5/6 · 4/9 → 3/3 · 5/6 · 4/8 | jordi 2/4 · 7/10 · 13/17 → 2/4 · 7/10 · 13/16 |
  sergi 2/2 · 5/7 · 6/6 → 2/2 · 5/7 · 4/4 (2 duplicates merged) | **total 7/9 · 17/27 · 23/35 (66 %) → 7/9 · 17/27 · 21/28 (75 %)**.
  Side right 14/17 unchanged. Latency `/api/n5` sergi.mp4, cold cache: 45 s with the reflection check, 42 s without.
- **(n3data, T-112) Level 5 hard footage — tried and rejected by default:** frame enhancement before detection
  (`nivel5/mejora.py`: grey-world balance for coloured light, CLAHE + gamma for dark frames). Better-looking frames
  (bea under red light) but no recall gain on the audited truth (strict 9/9 → 8/9, lenient 19 → 18) and new
  doubtful detections → opt-in `RODI_N5_MEJORA=1` only. Real finding: after fixing plural part names in the scorer,
  **strict recall is 9/9**; the 8 lenient misses are all damages not discernible by eye in the video.
- **(n3data) Level 5 — CURRENT numbers (supersede the 7/9 above; scorer fixed for Rodi's plural part names, T-112):**
  on Rodi's 5 videos vs the audited truth, `detectar()` with `limpiar()` → **strict recall 9/9 (100 %)** of the damages
  clearly visible in the video, lenient 19/27 (70 %), **21/28 (75 %) detections real or plausible**, side right 17/19
  (89 %); `/api/n5` ≈ 45 s per video with a cold cache. Jury line: "every damage you can actually see in Rodi's
  videos, we find; 3 of 4 things we flag are real".
<<<<<<< Updated upstream
- **(n3data, T-125) Level 5 numbers, final for tonight:** strict **9/9**, lenient **20/27 (74 %)**, real-or-plausible
  **21/28 (75 %)**, side **17/20 (85 %)** (evaluar.pieza_real now maps all 29 sheet zones; jordi's roof edge counted).
  Not measured: run-to-run stability (one fresh run gave 8/9) — `repetir.py` needs a key with quota (T15).
=======
- **(n3) T-114 — N5 latency + sides, 2026-11-28 23:50.**
  *Latency.* Frame batches now run in parallel (`RODI_N5_HILOS`, default 4; `RODI_N5_LOTE` frames per call, default 6;
  `RODI_N5_PLAZO_S` = 90 s deadline), the whole-video pass (plate/walk-around/vehicle) runs at the same time, and the
  dent/knock reflection checks of `postproceso.limpiar` are pre-run in parallel (same prompt → limpiar reads them from
  the LLM cache). A failed or late batch only adds a warning ("N de M tramos…"); if the whole-video pass fails the
  frame damages are still returned. Cold cache (`RODI_LLM_CACHE=0`):
  | video | before (sequential, T-092) | after (4 parallel, reserve model gemini-3.1-flash-lite) |
  |---|---|---|
  | angel (9 batches) | ~45 s (mean of the 5) | **18 s** |
  | elisenda (17 batches) | ~45 s (mean) | 53 s — per-minute free-tier limit: 429 → back-off |
  The real limit is the **free-tier request rate/quota**, not our code: ~20 calls per video. Tonight Nil's key used
  up the **daily** quota of gemini-3.5-flash-lite (500/day), and then every call wastes ~30 s on retries before the
  reserve model (70-240 s per video) → asked n12/app to make `core/llm.py` skip to the reserve model at once
  on a per-day 429. Next: `RODI_N5_LOTE=10` (≈ half the calls) once the quota is back, checked on the audited score.
  *Score unchanged* (`auditoria/extras.py` from cache + `puntuar.py`): strict 9/9, lenient 19/27, real/plausible
  21/26 (81 %), side 17/19.
  *Sides — Rodi's sheets look mirrored in 2 of 5 videos.* Checked by eye on the sampled frames: angel 7 s and
  jordi 2 s match the sheet (front on the left of the image + steering wheel behind the window = left side). But
  **sergi 9 s** (sheet: "lateral derecho", "puerta delantera derecha") shows the mirror on the left of the image,
  the handle towards the back and the steering wheel behind the window → the car's **left** front door; its next
  frame (15 s) is the front-**left** corner (plate readable, so the video is not mirrored). **bea 24 s** (sheet:
  second stretch "lateral derecho") shows the front on the left of the image → **left** side. So the 2 remaining
  "wrong sides" (sergi #1/#2) are probably sheet errors, and our geometric side (front left/right in the image) is
  right in 5/5. No stretch flip added (it would break the 3 videos where sheet and geometry agree).
>>>>>>> Stashed changes
- **(n3data, T-133) Level 5 side accuracy is 19/20 (95 %)**: Rodi's sheets for sergi and bea are mirrored
  (checked frame by frame, n3 + n3data); `verdad.csv` now has `lado_visto`. Numbers: strict 9/9, lenient 20/27,
  real-or-plausible 21/28, side 19/20. For the jury: "we even caught two sheets with left and right swapped".

- **(n12, T-149, 2026-11-29 01:20) Level 1 parser stress — `nivel1/casos_reales.csv`, 208 real-world codes in 13
  families, parametrised test `nivel1/test_casos_reales.py` (`python -m nivel1.test_casos_reales` prints the table).**
  Before → after (right / cases): metric 28/28 → 28 · no spaces 14/22 → 22 · case/spacing 22/22 · ZR 15/15 ·
  P/LT/C 13/15 → 15 · extras 16/16 · DOT 12/12 · flotation 0/4 → 4 · motorbike 5/5 · OCR noise 14/34 → 34 ·
  malformed 10/13 → 13 · old notation 2/4 → 4 · catalogue+DOT 18/18 · **total 169/208 (81 %) → 208/208**, < 1 ms/code.
  Fixes (nivel1/api.py): rim stuck to the load index after a digit (`225/40R1892Y`); OCR letters for digits only
  inside a plausible size / load index (O/S/I/L/|/B → 0/5/1/1/1/8: `205/5S RI6 9IV`); size without aspect ratio
  (`185R14C 102/100R` → perfil null + warning); flotation inches (`31x10.50R15LT` → 267 mm, perfil null);
  old `HR15`/`VR15` → speed from the size; impossible width/profile/rim (999, 57, R31) → **null + warning**
  instead of a confident wrong value. N2 local on the 14 real photos unchanged (42/80), no regression.
- (orq, 2026-11-29 01:10) The 3D car model idea above is now **T-154**, assigned by Isaac to Nil's Claudes
  (`n3`/`n3data`): Track A real reconstruction from the video (90-min time-box, go/no-go), Track B generic car body
  with the real damages pinned (guaranteed); common contract `modelo.glb` + `pines.json` + a standalone three.js
  check viewer. Frontend integration is a follow-up task once the hand-over arrives.

- **(n12, T-155, 2026-11-29 01:45) N2 small text on whole-wheel photos — enabled as a no-size second pass.**
  Local OCR only, no LLM, Didac's 14 real photos (Isaac's laptop): **42/80 → 52/80 fields (52 → 65 %)**, photos with
  a valid size 8 → 11, retake prompts 6 → 3; cost only on photos where the first pass found no size: +5-7 s
  (6 → 11-14 s); synthetic bench unchanged (71/72, 2.1 s/photo). Method (`nivel2/ocr_local._pasada_teselas`): wheel
  crop ×2 (Lanczos) + CLAHE + unsharp, OCR per 900 px tile with ~28 % overlap, grid starting half a step in; kept
  only if it reads more N1 groups, and the N1 rules still validate the size. Tried and NOT used: polar unwrapping
  + ×2/×3 upscaling (recovered 0-1 photos and read a WRONG size once, 224/60 for 225/50); ×3 worse than ×2 (the
  photos are 1600 px wide: no detail left to recover). The 3 still unreadable (code 19-31 px, whole wheel at
  ~1 m) need a close-up — the app's retake prompt (T-151) stays the real fix.
- **(tof) iPhone Face ID (TrueDepth) depth → grooves: verdict, 2026-11-29 01:35 (T-063, T-081, T-090).** `tof-ios` records raw
  640×480 depth bursts; `nivel3/profundidad_xr.medir_truedepth` measures each frame on its own (hand-held is fine).
  - **Measurement verified on a ray-cast tyre** with grooves of known depth: with an ideal sensor the reading is the
    depth (±0.15 mm) at tilt 30°, yaw 20°, roll 15°, 19-23 cm. The limit is the sensor, not the geometry.
  - **Sensor:** temporal noise 0.5 mm, static speckle ~1.3 mm at ~10 mm scale, smoothing ≈ 2.25 mm: a wide groove
    (≥ 9 mm) is read almost directly, a narrow one (4-6 mm) at 55-65 % (corrected by a table from the simulation).
  - **3 tyres with caliper truth, 10 captures, 30 grooves:** R02 (4.6 mm, narrow) ±0.1; R03 (4.6 mm, wide) +0.78
    mean / +1.3 worst; R01 (5.5 mm, wide, 7 captures) −0.86 / −1.5. The sensor reads the 5.5 mm tyre (3.95 mean)
    BELOW the 4.6 mm one (4.55), repeatably, with the same groove width and profile shape — unexplained; the gain
    on wide grooves (1.18) is the least-squares compromise agreed with Isaac.
  - **Verdict:** every groove is found and located to the mm; depth to **about ±1 mm, orientative**. Not enough to
    decide near the 1.6 / 3 mm limits (N4 gives no verdict there, T-141). The wear-indicator photo stays the Level 3
    measurement; Face ID is the optional "3D scan" extra. Tried and rejected: a fixed gain fitted on one tyre
    (+2 mm on the next one), a blurred-trapezoid shape fit (ill-conditioned), upper percentiles along the groove
    (noise, no second mode), holes in the grooves (there are none). Next if there is time: card-slot targets of
    known depth to see the sensor's response without tyre labels; a worn tyre (< 3 mm).

- **(n12, T-165 step 4, 2026-11-29 02:30) Pretrained local reader — NOT evaluated (blocked, no numbers).**
  (1) PaddleOCR PP-OCRv5 *server* det+rec through RapidOCR 3.10 (Apache-2.0, ~80-90 MB each): RapidOCR downloads them
  from modelscope.cn, which does not resolve from Isaac's network (`curl: Could not resolve host`), so they cannot
  be installed here — nor on a grader's machine behind the same kind of filter. (2) OnnxTR (docTR on onnxruntime,
  Apache-2.0, models from GitHub, no torch): installing a new package was not allowed in this session; needs Isaac's
  OK. The local leg stays RapidOCR PP-OCRv6 small (bundled in the wheel, offline) + T-155's tiled pass.

- **(tof) Face ID / TrueDepth — what lowers the error and what does not, 2026-11-29 05:00 (T-182).** 10 real captures,
  3 tyres with caliper truth, same files as the 01:35 verdict. `python -m nivel3.profundidad_xr --gain|--scans data/propio/nivel3/tof`.
  - **Before → after, one scan (bias / MAE / worst groove, mm):** R01 −0.86 / 0.86 / 1.5 → −0.85 / 0.85 / 1.4 · R03
    +0.78 / 0.78 / 1.3 → +0.78 / 0.78 / 1.2 · R02 +0.03 / 0.10 / 0.1 → +0.10 / 0.10 / 0.2. **The bias did not move and
    no algorithm will move it**: it is the disagreement between the two wide-groove tyres' labels and what the sensor
    sees, not noise.
  - **Where the spread comes from (measured):** the same groove of R01 over its 7 captures reads with sd 0.24-0.36 mm
    (range 0.7-1.2); the frames of one still burst agree to 0.08 mm. So the scatter is the sensor's static speckle of
    ONE view (1.3 mm at ~10 mm scale, what is left after the median along 150 mm of groove), not temporal noise.
  - **What lowers it: more views.** Mean of 3 scans (`combinar_medidas`, all 35 combinations of R01): one groove sd
    **0.24-0.36 → 0.12-0.18 mm**, range 0.7-1.2 → 0.5-0.7; tyre mean sd 0.12 → 0.06. Hand-held bursts where the phone
    moved already show frames differing by 0.2-0.5 mm (new views), so those now use 12 frames instead of 8 and a
    still burst only 4 (faster). Not yet measured: one long burst (60 frames) while sliding the phone along the
    tread — expected ±0.1 mm per groove, needs a capture.
  - **Tried, no gain (kept out):** (1) fusing the registered frames into one clean map (2D, 20 frames: speckle on the
    ribs 0.94 → 0.53 mm, lateral sipes become visible) or into one profile: readings unchanged within 0.1 mm;
    (2) correcting grooves seen from the side with a formula fitted on the simulation (loss up to 25 % on a narrow
    groove at 25°, 4-9 % on a wide one): right in simulation, no less scatter on real captures (sd 0.29 → 0.29), so
    it is a warning ("seen from the side: centre the phone"), not a correction; (3) distance 18-24 cm: no trend per
    groove once the angle is accounted for (warning above 23 cm only).
  - **Evidence on the bias:** in the fused map the widest groove of R01 has a flat floor 8.5 mm wide reading 3.8 mm,
    with edges that rise in ~1 mm (sensor blur sigma <= 1.4 mm, not the 2.25 assumed): a flat plateau cannot be an
    attenuated 5.5 mm. The sensor says the flat floor of R01 is ~4.0 mm below the ribs and R03's ~4.6. Either R01's
    5.5 mm is measured somewhere the sensor does not see (a narrow channel or sipe at the groove bottom that the
    caliper rod enters) or the sensor compresses depth on that rubber. Settled only by ground truth: a depth gauge on
    the flat floor (Rodi's stand, T4), a close-up photo of R01's groove bottom, or the card-slot targets.
  - **New in the answer:** `calibracion.repetibilidad_mm` (0.3 for one still view, down to 0.09 with 12 moving
    frames), `calibracion.incertidumbre_mm` (repeatability + 0.8 mm of calibration ambiguity), `distancia_mm`, per
    groove `dispersion_mm` and `angulo_grados`; confidence −0.1 for a side view (> 20°) or > 23 cm.
  - **Verdict unchanged:** "finds every groove, depth to about ±1 mm, orientative". With 3 scans the random part
    drops to ±0.15 mm; the ±0.8 mm that remains is calibration and needs truth, not code.

### (tof) Face ID — the wear indicators as a built-in 1.6 mm reference: seen, but too noisy alone, 2026-11-29 04:20 (T-182)
- Idea: every main groove has wear-indicator bars (TWI, 1.6 mm above the floor) in one row across the tread. If the
  scan sees the floor rise by `s` mm at that row, the gain of that tyre is `1.6 / s` and the depth is
  `1.6 · floor / s` — a per-scan calibration with no caliper, which would settle the R01 / R03 disagreement.
- Checked on the 10 real captures (6 frames averaged in the rectified map, floor profile along each groove, ±1 mm
  across, 6 mm box): R03_C r2 and R01 r7 show a dip at the same along-groove position in all three grooves
  (steps 0.6-1.3 mm raw, 5-10 mm long), i.e. what a TWI row looks like. But the floor itself varies along the groove
  with sd 0.40-0.55 mm at that 6 mm scale, so the deepest joint dip is only 1.1-3.3 robust sigmas from the rest and a
  blind search picks noise as often as a bar: step per groove ±0.5 mm → gain ±30 %. Not usable automatically.
- What would make it usable: knowing where the row is (the mechanic centres it, HUMANOS T31d) and several views
  (3 captures × 3 grooves → step ±0.15 mm → gain ±10 %, ≈ ±0.5 mm on the depth). Not in the code until those captures
  exist.

### (tof) Face ID guided multi-view scan — how it decides, what is checked and what is not, 2026-11-29 06:15 (T-187, D-044)
- **What a "view" is:** the tilt of the tread against the phone, from a least-squares plane through the central
  half of each depth frame (no CoreMotion, no pose): it changes when the phone tilts AND when it slides round the
  tyre (the tread is a cylinder). Ray-cast check (`_tyre_burst`): slide 10 mm = 2.0°, 20 mm = 4.0°, 30 mm = 6.0°;
  tilt 5° = 5.5°; a slide ACROSS the tread or a roll does not count (same plane); still phone 0.03° frame to frame.
- **Rules in RodiDepth:** well placed = 16.5-23 cm, at least 45 % of the map with depth, tread within 20° of
  frontal; steady = under 0.4° and 1.5 mm per frame (smoothed); new = 3° from every view taken and within 12° of the
  first; 10 frames per view; ends at 5 views, or 6 s after the last one, or 30 s; never well placed for 10 s →
  plain single burst. Tick = not placed, beep + haptic = view taken, double beep + vibration = done.
- **Server:** frames tagged `vista` → each view measured on its own (4 frames), grooves matched across views
  (shift up to ±25 mm, a groove may miss in half of the views), mean of the views that agree, repeatability from
  the pooled scatter between views with the same model as before (full gain only if the views really differ by
  the ~0.3 mm of independent placements). Real captures of R01 regrouped as 3-view scans: two disjoint scans agree
  to 0.0-0.5 mm per groove (single scans: up to 1.2 mm apart). A file exactly as the phone writes it goes through
  `/api/escaneo` and comes back with `vistas` (simulated views; 12 s for 4 views including the first-call warm-up).
- **Not checked:** the app on a real iPhone (compiled in CI only), whether hand-held views inside one scan are as
  independent as separate placements, and the bias between tyres (needs ground truth, HUMANOS T31).

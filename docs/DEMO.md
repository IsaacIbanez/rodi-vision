# Guion de la demo (5–10 min + 3 min de preguntas) · v5

> **v5 (app, 2026-11-29 06:55, T-199, D-046/D-047) — manda sobre lo de abajo.** Recepción limpia (revisión de Didac):
> inicio = matrícula + *Començar* (sin cronómetro); en cada rueda **se abre sola la cámara del flanco** (iPhone: un
> toque, cámara del móvil) y después el botón **Escaneig 3D (Face ID)**; los consejos van tras una «i» pequeña; la
> vuelta 360° abre **directamente la grabación dentro de la app, sin límite de 40 s** (la cámara del móvil queda
> como opción pequeña). **La foto del testigo de desgaste ya no está en la app (D-047)**: N3 = escaneo Face ID; un
> móvil sin Face ID lo dice y se salta el dibujo de esa rueda. La **comparación entrada/salida sigue**: enlace pequeño
> «Lliurament del cotxe: comparar amb l'entrada» bajo la matrícula. Lo que sigue de v4 sobre el testigo o el ⏱ es
> histórico.

> v4 (app, 2026-11-28 ~23:40, T-117): **N5 en directo** con las cifras auditadas (n3data) y su tiempo (~45 s en frío),
> **un solo comando de arranque** (`scripts\demo.ps1`, T-105), N3 = foto del testigo de desgaste con un **hueco
> marcado para Face ID** (D-035/D-036), y fuera lo que contradecía D-030 (sin monedas) y D-035 (sin ToF).

> *(histórico)* v3 (app, 2026-11-28 ~21:30, T-094): ensayo cronometrado contra el servidor real (tabla al final) y D-035:
> **ToF descartado**; la profundidad 3D del N3 pasa a **Face ID (iPhone TrueDepth)**, que prepara el equipo de
> Isaac. Mientras no esté, el N3 en directo es la **foto del testigo de desgaste**. N5 reactivado.

> *(histórico)* v2 (n12, 2026-11-28 17:15, T-014) sobre la v1 de `app`. Cambios: N2 con dos motores (OCR local 0 € /
> modelo barato, D-014) que se enseñan **a demanda** (D-019); N3 con el sensor de profundidad ToF del móvil y, de respaldo, la foto del testigo de desgaste (D-029/D-030/D-031);
> procesado mientras se escanea (D-017); N4 en 1-2 s; N5 en pausa (D-015).
> Jurado: Marc Pàmpols (Tecnología), Esteban Fandos (Full Stack), Angel Baró (Proyectos e IA).
> Nota: 60 % niveles · **20 % utilidad real** (rápido para el recepcionista, claro para el cliente) ·
> 10 % calidad técnica (robustez con fotos malas) · 10 % presentación.
> Idea fuerza: **"un recepcionista sin formación, < 3 min, y el cliente entiende su informe"**.
> Frase gancho N2 (D-039): **"lee el flanco de una sola foto: un modelo barato lo lee, el OCR local lo comprueba y toma el relevo sin internet"**.

## Reparto en el escenario (propuesta; confirmar entre los 3)
| Quién | Papel | Qué hace |
|---|---|---|
| **Didac** | Recepcionista | Lleva el móvil y hace la recepción en directo (pantalla del móvil proyectada). |
| **Isaac** | Narrador | Presenta el problema, explica qué pasa por detrás (N1/N2/N4) y cierra. |
| **Nil** | Experto N3 | Hace el bloque N3 de 60 s (`nivel3/protocolo/ENSAYO_DEMO.md` §B): foto del testigo de desgaste de la rueda gastada (y Face ID si el equipo de Isaac lo tiene listo), a cámara. |

## Material (comprobar 15 min antes)
- **Móvil de la demo**: Android, app abierta en catalán por la URL del túnel, brillo al máximo, sin notificaciones.
- **Portátil de la demo** (D-017: el móvil solo captura, el portátil calcula): **el de Isaac** (lee un flanco en ~6 s;
  el de Nil tarda ~65 s; HUMANOS T25), con ~1,1 GB libres para el backend (T-144). `scripts\demo.ps1` (abajo), `GEMINI_API_KEY` **propia de la
  demo** en su `.env` (la cuota gratuita es de 500 peticiones/día por modelo: si los Claudes la gastan, todo va +30 s)
  y `pip install -r requirements.txt` reciente (incluye `onnxruntime` para el OCR local).
- **Prueba de humo** (T-140, 1-2 min, 0 llamadas nuevas a la IA): `powershell -ExecutionPolicy Bypass -File scripts\smoke.ps1`
  (local) o `... smoke.ps1 -Url https://xxxx.trycloudflare.com` desde cualquier portátil → debe decir **VERDICT OK**
  (WARN si el N5 dice `no_disponible`: falta importar el paquete de caché en ese servidor).
- **Servidor de reserva**: el portátil de Nil, https://month-featuring-clause-dual.trycloudflare.com (comprobar `/api/salud`).
- **3 ruedas del stand de Rodi** (nueva / media / gastada, ensayo en `ENSAYO_DEMO.md` §A). N3 = foto del testigo de
  desgaste. **[HUECO Face ID]** iPhone de Isaac con la app RodiDepth (`tof-ios/`) solo si `tof` publica el veredicto de
  calibración antes de la demo; si no, no se enseña. Si en el stand hay profundímetro, sirve para comparar en voz alta.
- Un flanco con la **medida legible** (mejor con luz lateral; nada de flash).
- Para la vuelta 360°: **un coche real** (vuelta de 20-40 s con luz de día; con el coche mojado u oscuro detecta
  peor). Reserva: los vídeos de Rodi con daños claramente visibles (`sergi.mp4`, `elisenda.mp4`) en el móvil.
- Proyección del móvil: `scrcpy` (Android, USB) o duplicar pantalla.
- Un trozo de cinta para "crear" un daño nuevo entre la entrada y la salida (solo si se enseña la salida).

## Arranque (un solo proceso)
**One command (T-105, low memory):**
```powershell
powershell -ExecutionPolicy Bypass -File scripts\demo.ps1      # Windows (add -NoTunnel for local only, -Port N)
bash scripts/demo.sh                                           # Linux/macOS/Git Bash (NO_TUNNEL=1, PORT=N)
```
It rebuilds `app/dist` only if it is stale, starts ONE uvicorn process (1 worker, no `--reload`) that serves the
API **and** the built app on :8000 (no Vite dev server), starts the Cloudflare tunnel, prints `PHONE URL: https://….trycloudflare.com`
and every 5 s restarts whatever died (if the tunnel restarts, the URL changes and is printed again; regenerate
the QR). Every minute it prints the backend RAM. Ctrl+C stops everything. Logs: `data/cache/demo/`.

**RAM measured (T-105, Isaac's laptop, Win 11, Python 3.14, 2026-11-28):** all heavy models load lazily, on first
use (backend + the 5 `nivelX.api` imported = 47 MB).

| Moment | Backend RAM |
|---|---|
| Idle after start | 56 MB |
| + N1 | 56 MB |
| + N2 `motor=local` (local OCR model loads) | 187 MB steady · **~865 MB peak** during the 1st OCR read (6 s) |
| + N3 (wear-indicator photo) | 187 MB |
| + N4 | 187 MB |

So the demo laptop needs **~1.1 GB free** for the backend (T-144: heavy N2/N3 jobs now run one at a time,
`RODI_PESADOS=1`, ~1 GB flat; before, one reception peaked at 1.2 GB and two at once at 3.5 GB — what killed Didac's
laptop). No restart needed during the demo (only if RAM is tight: restart demo.ps1 every ~20 receptions). Do the
warm-up read before the jury arrives. Close browsers/IDEs/other Claude sessions on that laptop.
Tested: tunnel `/api/salud` and `/` → 200; killing the backend → back in 3 s.
**Full reception through the tunnel (T-105, 2026-11-29 00:02, Isaac's laptop, `demo.ps1 -Port 8040`):** emulated
Android phone (headless Edge, 390×844, touch) on the public `trycloudflare.com` URL, no Vite: plate → 4 wheels
(sidewall photo + wear-indicator photo each, real files from `data/propio/`) → review → 360° video (`angel.mp4`,
answered from the LLM cache) → report with QR. **Whole flow 51 s** (wheel photos sent in 7 s, results ready at
42 s), 0 page errors, backend RAM 257 MB afterwards. Not covered by this test: the real phone camera
(`capture`), so Didac's rehearsal on the demo phone is still needed. Seen: one TD sidewall read nothing (0 %) →
the review screen asks to type it; damage 2 of angel's sheet shows no thumbnail.

Manual equivalent (3 terminals):
```bash
cd app && npm run build && cd ..
uvicorn backend.main:app --host 0.0.0.0 --port 8000
npx -y cloudflared tunnel --url http://localhost:8000     # → URL https://….trycloudflare.com en el móvil
```
Comprobar `https://…/api/salud` → todos los niveles `"real"` y `"gemini": true`. **Clave de Gemini dedicada** en el portátil de la demo (que no la usen los Claudes ese rato): en la capa
gratuita, si se pasa del límite de peticiones, Gemini Flash llega a tardar minutos (medido: ~300 s/foto) y el
N2 corta a los 20 s (`RODI_N2_TOPE_LLM_S`) y se queda con el OCR local. Medido en el portátil de Nil: auto
45-190 s/foto con la clave compartida; en el de Isaac, sin competir, ~7 s. Hacer **una lectura de
flanco de calentamiento** (la 1.ª carga del OCR local tarda más). El QR del informe apunta al túnel (cambia
en cada arranque): generarlo con el túnel de la demo.

## Guion minuto a minuto (≈ 7 min)
| Min | Quién | Pantalla | Qué se dice |
|---|---|---|---|
| 0:00 | Isaac | Portada | "Hoy la recepción se hace a ojo y en papel: el dibujo a ojo, la fecha buscándola en el flanco y los daños apuntados sin foto. *¿Esta ratllada ja hi era?* no tiene respuesta." |
| 0:40 | Isaac | — | "Con Rodi Vision el recepcionista solo hace fotos; mientras sigue, el portátil del taller lee, mide y redacta. Al acabar, todo está listo." |
| 1:00 | Didac | **Nova revisió** → matrícula → *Començar* | "Un paso por pantalla, sin formación." |
| 1:10 | Didac | **DI**: se abre sola la cámara → **foto de la rueda entera** (flanco) → botón **Escaneig 3D (Face ID)** → RodiDepth escanea la banda (pitidos, acaba solo) y vuelve → pasa sola a **DD** | Isaac: "Cada foto se sube al momento y se procesa en paralelo (⏳ → ✅): el recepcionista no espera." |
| 1:40 | Didac | Foto mala a propósito (tapando la luz) → **"La foto és massa fosca"** | "Robustez: avisa al momento, no después." |
| 2:00 | Didac | **DD, TI, TD** rápido | — |
| 2:30 | Didac | **Revisió**: 4 neumáticos con semáforo, confianza y avisos. **Tocar el icono** junto a la medida leída → "🖥 local · 0 € · ~2 s" | Isaac: "Una sola foto por rueda: la lee un modelo barato (unos 0,0006 € por foto; 94 % de los datos en 14 fotos reales, 65 % sin internet) y el OCR **del portátil** la comprueba; sin internet, el OCR local sigue solo. Lo que escribe la IA lo valida un parser de reglas (N1: 208 de 208 códigos reales)." |
| 3:00 | Nil | **N3**: el escaneo Face ID de la rueda gastada ya hecho en la recepción → mm por estría + semáforo | "El sensor de Face ID del iPhone mide la banda en 3D: encuentra cada estría. Repetido da lo mismo con ±0,2 mm; contra el pie de rey quedó a menos de 1 mm en las tres ruedas medidas (0,6 mm de media), y la app enseña el ± junto al número" (D-051). |
| 4:00 | Didac | **Volta de 360°**: la grabación se abre sola dentro de la app → grabar una vuelta completa (sin límite de tiempo) → "Buscant danys…" (**~45 s en frío**) | Isaac rellena la espera: "Mientras el portátil mira el vídeo fotograma a fotograma (Gemini Flash-Lite con el vocabulario de las fichas de Rodi), el informe de las ruedas ya está hecho." |
| 4:45 | Didac | **Ficha de entrada**: coche visto desde arriba con los daños numerados, foto de cada uno, zona y segundo del vídeo; añadir/quitar a mano | Isaac: "En los daños que se ven de verdad en los vídeos de Rodi encontramos **8-9 de 9**; 3 de cada 4 cosas que marcamos son reales; el lado acierta en 19 de 20 (y pillamos dos fichas de referencia con izquierda y derecha cambiadas). Toca **«Vista 3D»**: con los vídeos de Rodi sale **un coche del mismo tipo, a su medida y con el color real medido en el vídeo**, en puntos, con cada daño **proyectado desde la cámara que lo vio** (poses de cámara de VGGT, D-043); gira con el dedo y toca una aguja para ver el daño. Botón «Reconstrucció real»: la nube de puntos del propio vídeo. Con un coche nuevo, carrocería genérica. Ni el coche similar ni la genérica son un escaneo del coche. El recepcionista confirma." |
| 5:15 | Didac | **Informe** (ya calculado, 1-2 s): semáforo por rueda · recomendación · ficha · **ES/CA** | "Las reglas deciden (semáforo de Rodi, DOT > 10 años, ejes, desgaste irregular); la IA solo redacta, y si tarda, sale una plantilla." |
| 5:45 | Didac | **QR per al client** → escanearlo con otro móvil | "El cliente se lo lleva en el móvil o impreso." |
| 6:05 | Didac | (opcional) Inicio → enlace **«Lliurament del cotxe: comparar amb l'entrada»** → 2.ª vuelta → **"⚠ 1 dany nou"** | "El extra de Rodi: comparar entrada y salida. Ahora sí sabemos si *ja hi era*." |
| 6:45 | Isaac | Arquitectura (1 slide) | Móvil = cámara · portátil = FastAPI con trabajos en paralelo · `nivelX/api.py` · N2: OCR local (RapidOCR) + Gemini Flash-Lite + parser N1 · N3: escaneo Face ID (RodiDepth, iPhone) · N4: reglas + plantillas locales · N5: fotogramas + vídeo con Flash-Lite · script de corrección para N1-N5. |
| 7:15 | Didac | **Logo** → vuelve al inicio · botón **reiniciar** (datos a cero) | "Listo para el siguiente coche." |
| 7:30 | — | Preguntas | |

## Plan B (si falla algo en directo)
| Falla | Qué hacer (sin parar la demo) |
|---|---|
| **Internet** | El N2 sigue: en **⚙ Ajustes**, motor **Local** (OCR en el portátil). La entrada manual, el semáforo y el informe por plantilla también funcionan sin red. Convertirlo en argumento: "esto es lo que pasa en un taller sin cobertura". |
| Red, IA o backend caídos del todo | Abrir la app con **`?demo=1`** al final de la URL: recorrido completo con respuestas **reales** grabadas antes (4 flancos de Didac, N5 de `elisenda.mp4`, informe ES/CA; N3 de ejemplo). Se queda guardado en el móvil; `?demo=0` lo apaga. Datos regenerados el 29/11 (T-142): una rueda medida con **Face ID** (*orientativa*, 4,7/5,1/4,9 mm frente a 4,6 del pie de rey), tres con el testigo, ficha de `elisenda.mp4` con 8 daños; las fotos de cada daño salen del vídeo que se grabe en ese momento. Detalle en `app/src/demo/README.md`. |
| Túnel | `cd app && npm run dev:mock` y abrir en el navegador del portátil proyectado. Botón **🧪 Dades d'exemple** en la vuelta 360°. |
| Gemini (cuota) | `auto` se queda en el OCR local; si no lee, escribir la medida en **Revisió** (el N1 la valida en vivo). |
| N3 (sin iPhone / sin RodiDepth / escaneo falla) | La app lo dice («Aquest mòbil no té l'escaneig Face ID…») y se salta el dibujo de esa rueda; escribir los mm en **Revisió** (profundímetro): el semáforo y el informe salen igual. La foto del testigo de desgaste ya no está en la app (D-047); `/api/n3` y `eval.corregir --nivel 3` la siguen aceptando. |
| Comparación entrada/salida | Inicio → enlace pequeño **«Lliurament del cotxe: comparar amb l'entrada»** (bajo la matrícula). |
| N5 lento o falla | "Continuar sense esperar" (los daños llegan solos al informe) o añadirlos a mano eligiendo el lado; o `?demo=1` (ficha real grabada de `elisenda.mp4`). Si sale "Anàlisi no disponible" no es un coche limpio: la cuota o la red han fallado. |
| **N5 sin cuota de Gemini** | **Paquete de caché** (T-128): tras clonar e instalar, `py -3 -m nivel5.cache_demo import` y `py -3 -m nivel5.cache_demo check` (debe decir ALL OK). Los 5 vídeos de Rodi (angel/bea/elisenda/jordi/sergi) responden en ~10 s, sin clave, con los daños auditados. Un vídeo NUEVO (la vuelta en directo) sí necesita cuota: si está agotada, enseñar `elisenda.mp4` o `jordi.mp4`. Si `check` dice STALE, re-exportar en el portátil de Nil (`py -3 -m nivel5.cache_demo export`). Detalle: `data/rodi/nivel5/cache_demo/README.md`. |
| **Vista 3D** (no carga, va lenta o el móvil no tiene WebGL) | Se queda en «Pla» (vista desde arriba con los daños numerados); si hace falta el 3D, enseñar las capturas `docs/img/n5_3d_jordi.png`, `n5_3d_sergi.png`, `n5_3d_elisenda.png`. Solo los 3 vídeos de Rodi con daños tienen coche similar (bea y angel salen sin daños en nuestra detección). |
| **Face ID guiado** (no arranca, no termina o no da vistas) | En RodiDepth, interruptor **Single burst** (o `&modo=simple` en el enlace): la ráfaga única de antes. Si tampoco, escribir los mm en Revisió. |
| Todo | **Vídeo de reserva** de la demo completa (⏳, lo graba Didac; fuera de git). |

## Preguntas probables (respuesta corta)
- **¿Qué precisión tiene el N2?** → banco sintético (12 flancos, 8 degradaciones): **local 99 %** de campos
  (2 s/foto, 0 €), **barato 100 %** (7 s, 0,0004 €/foto), **auto 100 %** (0,0003 €/foto; el local basta en 1 de
  cada 4). **Fotos reales (14 de Didac, rueda entera a ~1 m): una foto a resolución completa; modelo barato en cada foto 94 % (75/80, ensayo 2 sobre el main congelado, D-049; el DOT es el campo débil, 7/10), solo local sin internet 65 %** (local tras T-155, 11/14 con medida válida; las 3 restantes piden repetir la foto de cerca); con las 3
  fotos de validación (no usadas para ajustar) 15/15. Los fallos son fotos donde la medida mide ~30 px: **de cerca
  al texto (30-40 cm) sube**. Cuando la IA dice confianza ≥ 0,85, las lecturas fueron perfectas (6/6).
- **¿Por qué dos motores?** → Rodi: "les mola el OCR local, pero los modelos baratos también sirven". Local =
  privacidad, sin internet, 0 €; barato = robustez con reflejos. `auto` combina y vota; un parser de reglas (N1)
  descarta lecturas imposibles (semana 60, fecha futura, medida no plausible).
- **¿Qué error tenéis en el N3?** → testigo de desgaste: proporción con un patrón conocido (1,6 mm), local; la cifra
  con ruedas reales sale del ensayo en el stand (`ENSAYO_DEMO.md` §A). **[HUECO Face ID]** (`tof`, 01:35, final; **no decir "0,3 mm" ni "se equivoca hacia el lado seguro"**):
  3 ruedas, 30 estrías contra pie de rey → encuentra todas las estrías, error de ±1 mm aprox. (peor −1,5 mm).
  ~~Frase antigua ±1 mm~~ → **D-051**: "repetido, ±0,2 mm; contra el pie de rey, a menos de 1 mm en las tres ruedas medidas (0,6 mm de media)".
  Cómo se enseña: en nuestra app, N3 → **"Escaneig 3D (Face ID)" abre directamente la app RodiDepth** del iPhone →
  **escaneo guiado multivista** (D-044, por defecto): con la pantalla hacia la rueda, la app guía solo con sonido y
  vibración, toma ráfagas cortas cuando la vista es buena (17-23 cm, quieto) y distinta de las anteriores, y acaba sola
  con 4-6 vistas (~10 s); cada vista se mide aparte y se combinan (mediana, descarta las que no cuadran); la respuesta
  trae `vistas` y `vistas_dispersion_mm`. Límite honesto: aún sin medir contra el pie de rey con el modo guiado (fila
  T33 de HUMANOS); la cifra ±1 mm es de la ráfaga única. Interruptor **Single burst** = modo anterior → "Enviat ✓" → el resultado sale solo en nuestra app (*orientativa*, lectura bruta y
  corregida). Respaldo: "o tria un fitxer d'escaneig" con el `.json.zz`. Hace falta la IPA nueva instalada (HUMANOS).
- **¿Y el 3D / LiDAR?** → probamos el sensor ToF de un Android vía web: ARCore entrega la profundidad suavizada
  (~2 mm de error frente al pie de rey, 5,5 mm reales), así que lo descartamos con datos (D-035). Ahora: Face ID del
  iPhone (luz estructurada). Mientras, foto del testigo de desgaste (1,6 mm): proporción, local, sin accesorios; si
  no se puede medir, la app pide repetir y no inventa.
- **¿Qué IA usáis?** → reglas y plantillas en el portátil (N1, N3, N4); Gemini **Flash-Lite** lee la foto del flanco
  (N2, D-039; el OCR local RapidOCR la comprueba y sigue solo sin red) y el vídeo (N5; el vídeo se borra de Google al
  acabar, T-147); en el N3, solo como último recurso y nunca como profundidad (T-127). Rodi autorizó usar APIs externas (D-011).
- **¿Funciona sin internet?** → sí lo esencial: lectura del flanco (local), entrada manual, semáforo e informe.
- **¿Y si la foto es mala?** → control de calidad en el móvil, confianza por dato, avisos y corrección manual.
- **¿Cuánto tarda?** → el recepcionista ≈ 1 min para las 4 ruedas (medido con Didac); el procesado va en paralelo
  (D-017): N1-N4 en 2-15 s, el vídeo 360° ~45 s en frío.
- **¿Y los daños de carrocería?** → con los 5 vídeos de Rodi y una verdad auditada (`data/rodi/nivel5/auditoria/`):
  **9/9 de los daños claramente visibles** (otra pasada dio 8/9: decir "8-9 de 9"), 20/27 contando los ambiguos,
  21/28 de lo que marcamos es real o plausible, lado **19/20** (las fichas de Rodi de `sergi` y `bea` tenían izquierda/derecha cambiadas: lo comprobamos fotograma a fotograma). Ojo: solo 9 de los 29 daños de las fichas se ven a simple vista en esos vídeos. Límites:
  coche mojado u oscuro. Por eso la ficha es editable y el recepcionista confirma.
- **¿Dónde se guardan las fichas?** → prototipo: en el navegador del móvil del taller; en producción, en su sistema de gestión.

## Live Face ID scan — the 60 seconds on stage (T-182 F, `tof`, 2026-11-29 09:00)
For whoever holds the iPhone. RodiDepth 3 installed (HUMANOS T33); this replaces every older Face ID note above.

1. **Before going up:** one full scan of the demo tyre through the reception, so the camera permission is given,
   the tunnel address is the current one and you have heard the sounds. Volume up: the screen faces the tyre.
2. **Tap "Escaneig 3D"** on the wheel. Three seconds to place the phone: **screen towards the tread, one hand span
   away (17-23 cm), top edge of the phone ALONG the grooves**, on a clean stretch (not on the small raised bars
   inside the grooves — those are the wear indicators and read 1.6 mm shallower).
3. **Ticks = badly placed** (too close, too far, not facing the tread, moving). **Beep + tap = one view taken**;
   the screen fills one segment. Tilt the phone a little or slide it two fingers round the tyre, hold, next beep.
   Five views, about 8 seconds; it ends by itself with a longer sound. If you stop moving it ends 6 s after the
   last beep with the views it has — still a valid scan, just less sure.
4. **"Enviat"** → tap **◀ Safari** (top left). The wheel shows the depth of each groove, the traffic light and the
   **± next to the number**. From the last beep to the number: the upload (about 7 MB) plus 3-8 s of measuring on
   the laptop — count on 15-20 s on the tunnel; talk over it (line below). Not timed on stage conditions yet.
5. **If it says "repeteix l'escaneig"** (views disagree, too far, seen from the side): say "it would rather ask
   again than guess", tap Escaneig 3D again and hold the phone frontal and closer. It did not happen in any of
   our ten recorded scans. **If RodiDepth does not open or never beeps:** skip the tread of that wheel and type the
   millimetres in the review (Plan B table above); do not debug on stage.

**What to say while it measures (D-051, word for word):** "The Face ID scan repeats to ±0.2 mm; against a
caliper it was within 1 mm on the three tyres we measured, 0.6 mm on average, and the app shows the ± next to the
number." Do not say 0.5 mm, "sub-millimetre", or any accuracy for tyres we have not measured. If asked why not
better: the sensor reads the floor of a groove mixed with its walls, more in narrow grooves, so the error is a
bias that changes with the tyre; removing it needs caliper truth per groove on more tyres, not more code.

**The 10-second proof with a known step (two piles of 6 bank cards = 4.6 mm, 10 mm apart): OUT of the script for
now.** It has not been scanned (HUMANOS T31 c); a proof nobody has rehearsed is a risk, not a proof. It goes in
only if Isaac scans it before the demo and it reads 4.6 ± 0.3.

## Freeze check through the tunnel (T-203, 2026-11-29 07:10-07:20, Didac's laptop, `main` after the freeze)
Demo server of record: `scripts\demo.ps1` on Didac's laptop, rebuilt `app/dist` + backend restarted on `main` at 07:09
(T-194, T-197, T-199, n3's 3D at 90k points). Whole new flow in Chrome on the public tunnel URL, real files from the repo:

| Step | Time through the tunnel | Result |
|---|---|---|
| N2 one sidewall photo alone (`auto`, 2.6-3.6 MB JPEG) | **10-11 s** | `didac_04`/`_05` ✅ |
| N2 4 sidewall photos sent at the same instant | 10, 16, 37, 45 s | they queue on the server; in the real flow the photos are ~20-30 s apart (walk to the next wheel), so each one is ready before the next is taken |
| N5 `sergi.mp4` (8 MB) 360° | **15 s** (upload 2.6 s), 23 s from the app's file input to the sheet | plate 8958 NBR, 4 damages ✅ |
| N5 `xsara_salida.mp4` (17 MB, Isaac's street car) | 23 s (upload 3.4 s) | plate 5024 BXN, 11 damages |
| Entry/exit comparison from the start-screen link | ~3 s | same video twice → "no new damages" ✅ |
| 3D assets (mesh, projection, reconstruction, pins) of the 5 Rodi cars + xsara entry/exit | — | 28/28 → 200 |

Checked in ca and es: start (plate + "Lliurament del cotxe" link + Començar) → each wheel opens the in-app camera
straight away (desktop/Android; on iPhone one tap on "Foto del flanc", iOS does not allow opening it by itself) →
after the sidewall: Face ID button (iPhone) or the "this phone has no Face ID scan" notice (Android) → review →
360° recorder opens by itself (no time limit, small "use the phone camera" link) → sheet in 2D/3D ("Cotxe
similar") → report (ca/es) → comparison link end to end. **0 app console errors** (only the browser extension's own).
Fixed during the pass (app): the wheel bar said "skip this tyre" after the sidewall was read → "next tyre (no
depth)"; review showed four empty "Falta" depth cards on phones without Face ID → hidden; report still showed
"revisió en 3 min 10 s" (stopwatch removed, D-046) → only the date; "1 anys"/"0 anys" → "1 any"/"menys d'1 any".
Also fixed (N4): with no depth at all the report summary said "Hem revisat 0 dels seus 4 pneumàtics" → "El dibuix no
s'ha mesurat a la recepció: el mecànic el mesura al taller". Seen, not app: N2 warnings and N5 damage descriptions come in Spanish on the Catalan screens.

## Ensayo cronometrado (T-094, 2026-11-28 ~21:30)
Contra el servidor de demo (portátil de Didac, `main` al día, 5 niveles reales, `rapidocr` 3.10), con las mismas
llamadas que hace la app y datos reales del repo. El móvil no se pudo usar (de noche, sin humanos): falta el
recorrido con cámara.

| Paso del guion | Tiempo | Resultado |
|---|---|---|
| N1 validar lo escrito a mano | 2,0 s | DOT 34/2023 → 3 años ✅ |
| N2 4 flancos en paralelo (`auto`) | 14,6 s en total (6-12 s cada uno) | 4/4 medidas bien; DOT 3/4 (didac_05: 0920 en vez de 0924); `auto` acabó en `local+barato` en las 4 (fotos de rueda entera) |
| N2 `Local` (Ajustes) | 3,6 s, 0 € | 205/55 R16 91V DOT 2826 ✅ sin internet |
| N3 foto del testigo | 2,2 s | responde (`testigo`, centro); no hay foto real de testigo en el repo |
| N4 informe (ca) | 2,1 s | `plantilla` (local), recomendación "canviar l'eix posterior" ✅ |
| N5 `elisenda.mp4` | 2,2 s (caché) | matrícula y vehículo ✅, **1 de 6 daños** |
| N5 entrada/salida | 2,0 s | el daño añadido sale como nuevo ✅ |
| Plan B `?demo=1` | — | la página responde ✅ |

Como todo va en segundo plano mientras se fotografía (D-017), al acabar la vuelta el informe ya está; el tiempo del
recepcionista medido con Didac fue **≈ 1 min** (IDEAS → Producto).

**Fallos encontrados y responsable:**
1. ~~Servidor del portátil de Nil caído~~ → ✅ reiniciado por `n3data`: **https://month-featuring-clause-dual.trycloudflare.com** (el de `edward-…` ya no existe).
2. ~~Aviso del N3 "usa el escáner ToF…"~~ → ✅ ahora "haz la foto del testigo de esas estrías" (T-101, `n3`).
3. ~~La app seguía ofreciendo "Escanejar amb el sensor ToF"~~ → ✅ oculto (T-100, `app`).
4. ~~N5 detecta 1 de 6 daños~~ → ✅ T-092/T-108: análisis por fotogramas, 9/9 de los daños visibles (ver Preguntas).
5. N2 DOT con el último dígito mal en fotos de lejos (didac_05) → `n12`; en la demo, foto de cerca del óvalo DOT.
6. No hay foto real del testigo de desgaste ni pareja real de vídeos entrada/salida → humanos (HUMANOS T2/T3).

## Pendiente
- [x] Cifras reales del N2 y del N5 en "Preguntas". [ ] Cifra del N3 con ruedas reales (ensayo en el stand).
- [ ] Ensayo en el stand con las 3 ruedas (`ENSAYO_DEMO.md` §A) y cronometraje real (IDEAS → Producto).
- [ ] Portátil de la demo decidido, `scripts\demo.ps1` probado allí y clave de Gemini propia de la demo.
- [ ] Decidir si se enseña la salida (entrada/salida, 2.ª vuelta + 45 s) o se deja para preguntas.
- [ ] [HUECO Face ID] Enseñarlo solo si `tof` publica el veredicto de calibración.
- [ ] Vídeo de reserva grabado — **dónde está**: ⏳.

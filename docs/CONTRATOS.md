# Contratos entre módulos

> **BORRADOR v2 (D-005)**: los JSON se fijan cuando Rodi confirme el formato del script de
> corrección (`PREGUNTAS_RODI.md` #1). Las **firmas de función sí son firmes**.
> Cambiar un contrato = `/decision` + `/mensaje todos`.

## Convenciones
- Posiciones de neumático: `DI` (delantero izquierdo), `DD`, `TI`, `TD`.
- Zonas: `interior`, `centro`, `exterior`. Medidas en mm con 1 decimal.
- Todo campo calculado lleva `confianza` (0–1) y puede venir `null` si no se pudo leer.
- Todo campo puede sobrescribirse a mano en la app: `"origen": "auto" | "manual"`.
- Las funciones **no lanzan excepciones** por una foto mala: devuelven campos `null`,
  `confianza` baja y `"avisos": ["texto para el recepcionista"]`.

## Funciones (una por nivel, en `nivelX/api.py`)
| Nivel | Función | Devuelve |
|---|---|---|
| 1 | `nivel1.api.interpretar(texto: str) -> dict` | datos del neumático |
| 2 | `nivel2.api.leer_flanco(ruta_imagen: str) -> dict` | datos del neumático (+ `texto_leido`) |
| 3 | `nivel3.api.medir(rutas_imagenes: list[str], posicion: str \| None = None) -> dict` | profundidad |
| 4 | `nivel4.api.informe(vehiculo: dict) -> dict` | informe |
| 5 | `nivel5.api.detectar(ruta_video: str) -> dict` | `{"danos": [...]}` |

## Backend (borrador, dueño `orq`) — la app habla solo con esto
`POST /api/n1` `{texto}` · `POST /api/n2` (multipart `imagen`, `motor` = `local|barato|auto|completo`, D-014) · `POST /api/n3` (multipart
`imagenes[]`, `posicion`, `testigo` opcional = 1 foto de lado del testigo de desgaste, D-024) · `POST /api/n4` (JSON vehículo) · `POST /api/n5` (multipart `video`) · `POST /api/n5/comparar` (JSON `{antes, despues}` → `{nuevos, agravados, ya_estaban, avisos}`) · `GET /frames/<id_video>/<archivo>.jpg`.
Cada uno responde el JSON del nivel correspondiente.

## Nivel 1 y 2 — datos del neumático
```json
{
  "ancho_mm": 205, "perfil_pct": 55, "construccion": "R", "llanta_pulgadas": 16,
  "indice_carga": 91, "carga_kg": 615, "codigo_velocidad": "V", "velocidad_kmh": 240,
  "dot": {"semana": 34, "anyo": 2023, "edad_anyos": 3},
  "texto_leido": "205/55 R16 91V DOT 3423",
  "confianza": 0.93, "origen": "auto", "avisos": []
}
```
**D-037 addendum (T-150, Level 2 retake signal; optional, additive):** when a sidewall photo was read but **no
valid size** came out, the answer may add `repetir: true`, `motivo_repetir` (`demasiado_lejos | borrosa | oscura |
sin_texto`) and `altura_texto_px` (estimated height of the code, when the whole wheel is in frame); `avisos[0]` is
then the retake instruction for the receptionist. Never set when the size was read, nor on an engine failure
(quota / network). Consumers: the app asks for a closer photo at that wheel (T-151); graders can ignore them.
**D-040 addendum (T-165, Level 2 local fallback; optional, additive):** with the D-039 default (local OCR + cheap
model on every photo) the answer may add `respaldo_local` (`sin_clave | tiempo | sin_respuesta`) when the model
could not be used and the local reading is the answer; `motor_usado` is then `"local"` and `avisos` carries a
Spanish warning. Absent when the model answered. Consumers must tolerate it missing.

## Nivel 3 — profundidad
```json
{
  "posicion": "DI",
  "profundidad_mm": {"interior": 4.6, "centro": 4.9, "exterior": 4.7},
  "confianza": 0.8, "origen": "auto", "avisos": [],
  "explicacion": "Moneda de 1 € detectada en 3 de 3 fotos… Zona más gastada: exterior.",
  "anotada": "n3/<archivo>.jpg"
}
```
`explicacion` y `anotada` son opcionales (D-013).
**D-024 (testigo):** si llega la foto `testigo`, la respuesta añade `testigo_mm` (profundidad por proporción con el TWI de 1,6 mm) y `dibujo_util_mm` (lo que queda sobre el testigo); si discrepa > 1 mm de la estría correspondiente, aviso de comprobación cruzada. Sin foto de testigo, todo igual.
**D-037 (Face ID / TrueDepth scan, D-035; optional, additive):** when `/api/n3` receives the scan file (`escaneo`),
the answer keeps the same shape and may add `metodo_usado`, `calibracion` (since tof's 01:08 change:
`{sensor, modelo, neumaticos, ancho_mm, factor, lectura_mm}` — raw sensor reading and the correction applied, now
derived from a simulated sensor instead of tyre labels; every key optional, `w0_mm`/`ganancia` no longer sent) and
`estrias` (`[{profundidad_mm, lectura_mm, ancho_mm}]`, EVERY groove
found; with 4+ grooves `centro` is the shallowest of the middle ones). While the calibration rests on few tyres the
result carries the "orientativa" warning and `confianza` ≤ 0.5.
**D-037 addendum (T-127, AI estimate on the wear-indicator path; optional, additive):** when the local method finds
no wear indicator and the LLM places the lines, the number is **not a depth**: `profundidad_mm` stays `null` (no
colour, no verdict) and the answer may carry `estimacion_ia_mm` (`{groove: mm}`) with `metodo_usado:
"estimacion_ia"`, `confianza` ≤ 0.3 and a "repeat the photo" warning. Consumers may show it greyed as an AI
estimate or ignore it; never colour it, never use it for a Level 4 verdict. Without a key: nulls + warning.
**D-023** (sustituye a D-020): se miden las **3 estrías**; una zona que no se pueda medir va a `null` con aviso "repite la foto". `anotada` se sirve en `GET /n3/<archivo>.jpg`.

**D-050 (`relieve`, Face ID scan; optional, additive, T-182):** the Level 3 answer of a Face ID scan (also inside
`GET /api/escaneo/<token>` → `resultado`) may carry `relieve` = the scanned tread as a small height map for the 3D
view: `{"celda_mm": 2.0, "filas": 64, "columnas": 96, "u0_mm": -59.6, "v0_mm": -86.7, "cobertura": 0.76,
"z_mm": [[0.1, null, …] × 96] × 64, "estrias": [{"fila": 14, "u_mm": -31.0, "profundidad_mm": 5.5, "zona":
"interior"}, …]}`. `z_mm[fila][columna]` = mm BELOW the rib surface as the sensor read it in one frame (a groove is
positive; `null` = not seen); rows run across the tread, columns along the grooves; `estrias[].profundidad_mm` is
the REPORTED depth (after the correction), so a groove looks slightly shallower in the relief than its label —
label with `profundidad_mm`, never with `z_mm`. Absent when it cannot be built or with `RODI_N3_RELIEVE=0`;
consumers must work without it. About 33 KB.

**D-050 addendum (`repetir`, Face ID scan; optional, additive, T-182 D):** when a Face ID scan is not good enough
to be shown as a measurement the answer carries `repetir: true` and `repetir_motivo` (user-facing text, same as
`avisos[0]`), with `confianza` ≤ 0.2. Reasons: views disagree by more than 0.6 mm, phone beyond 26 cm, tread seen
more than 30° from the side, no groove found. The depths stay in the answer; consumers show the reason with a
"scan again" action instead of the number (or the number greyed out). Absent = behave as before.

## Nivel 4 — informe
Entrada (`vehiculo`):
```json
{
  "matricula": "1234ABC",
  "neumaticos": {
    "DI": {"datos": { "…nivel 1/2…": 0 }, "profundidad": { "…nivel 3…": 0 }},
    "DD": {}, "TI": {}, "TD": {}
  }
}
```
Salida:
```json
{
  "neumaticos": {
    "DI": {"min_mm": 4.6, "estado": "correcto", "edad_anyos": 3, "avisos": []}
  },
  "recomendaciones": [
    {"prioridad": "alta", "codigo": "cambiar_eje_trasero", "texto": "Cambiar el eje trasero"}
  ],
  "resumen_cliente": "Texto claro para el cliente"
}
```
Campo opcional de entrada: `"idioma": "es" | "ca"` (por defecto `es`), idioma del `resumen_cliente`.

`estado`: `ilegal` (< 1,6) · `cambiar` (1,6–3) · `planificar` (3–4) · `correcto` (> 4).

## Nivel 5 — daño
```json
{
  "danos": [{
    "id": 1, "pieza": "parachoques_delantero", "lado": "delante",
    "tipo": "rayon", "gravedad": "leve", "descripcion": "Rayón de unos 20 cm",
    "timestamp_s": 3.4, "frame": "frames/0034.jpg", "confianza": 0.7
  }]
}
```
`lado`: `delante | detras | izquierda | derecha` (sale de la **pieza**, no de la posición en el vídeo; D-012) ·
`tipo`: `rayon | golpe | abolladura | rotura | llanta_rascada | picotazo | pintura | optica_opaca |
falta_pieza | otro` · `gravedad`: `leve | media | grave`.
Opcionales por daño (estilo ficha de Rodi, D-012): `zona`, `seguridad` (`alta|media|baja`), `t_ini`,
`t_fin`, `donde_se_ve`. Opcionales en la raíz: `vehiculo`, `matricula`, `recorrido`
(lista de `{vista, t_ini, t_fin}`). Detalle en `nivel5/README.md`.

**D-037 (optional root fields, additive — nothing existing changes):**
- `analisis`: `completo | parcial | no_disponible`. **An empty `danos` only means "no damage found" when
  `analisis` is `completo`**; with `no_disponible` the video could not be analysed (the app must say so, not show a
  clean car), with `parcial` some frame batches failed and `danos` holds what was found.
- `motivo` (only when `analisis` is not `completo`): `sin_cuota | sin_clave | sin_conexion | video_ilegible | error`.
- `motor_usado`: provider/model that answered (`ninguno` when nothing ran) · `tiempo_s`: seconds spent.
- `modelo3d` (T-154/T-156): `{glb, pines, origen}` — URLs relative to the server (like `frame`) of a rotatable car
  model and the damage pins (`pines.json`: `[{id, pieza, lado, tipo, gravedad, xyz, normal, frame, t,
  descripcion}]`, metres, +X front, +Y car's left, +Z up; thumbnails relative to that folder). `origen: "generico"`
  = a generic car body with the real damages placed by part + side (not a scan of this car); `"reconstruccion"`
  if a real reconstruction exists. Present also with 0 damages; absent when `analisis` is `no_disponible`.
- `pieza` uses the canonical vocabulary of `nivel5/postproceso.py` (one name per part; the example above is
  illustrative).

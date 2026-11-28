# eval/

- **Affinity:** `orq` (D-018: edited through the board task that lists it in **Toca**).
- **What lives here:** the grading script `python -m eval.corregir` (calls only `levelX/api.py`, D-005), its
  tests, the backend integration test (`test_integracion.py`) and the robustness suite (`test_robustez.py`,
  see `docs/ROBUSTEZ.md`).
- **Format:** Rodi answered question #1: any output format is fine. CLI flags and JSON keys stay in Spanish
  until "contract v3" (D-028 phase 2).

## Usage
```bash
python -m eval.corregir --nivel N --entrada <folder|file> --salida out.json    # everything in one JSON
python -m eval.corregir --nivel N --entrada <folder|file> --salida out/        # one JSON per element
```
- **`.json` output:** `{"nivel", "total", "errores", "resultados": {"<id>": <contract JSON>}}`.
- **Folder output:** `out/<id>.json` (contract JSON of that element) + `out/_resumen.json`
  (`total`, `errores`, `con_error`, `con_avisos`, `contrato_roto`, `segundos_medio`, `elementos`).
- Every result carries `_segundos`. A failing element does not stop the rest: it carries `error`, `avisos`
  and `traza`. If the answer does not match `docs/CONTRATOS.md`, it is returned anyway with `avisos_contrato`.

| Level | Input | `<id>` |
|---|---|---|
| 1 | a `.txt`/`.csv` with one code per line, or a folder with one `.txt` per element | line number (`0001`) or `.txt` name |
| 2 | one sidewall image, or a folder of images | image name |
| 3 | a folder with **one subfolder per tyre** (1-3 wear-indicator photos and/or one ToF `.json`), or one photo / one ToF `.json` per tyre | subfolder / file name |
| 4 | one vehicle `.json` (N4 contract), or a folder of `.json` | `.json` name |
| 5 | one video, or a folder of videos | video name |

N3 (D-030, no coins; T-096):
- **Wear-indicator side photos**: each photo measures the groove named in its file name (`int|cen|ext`,
  `interior|centro|exterior`, `i|c|e`, `1|2|3`; centre if the name says nothing). A tyre folder with 3 photos
  gives the 3 grooves (3 unnamed photos = interior, centre, exterior in alphabetical order); the answer adds
  `por_estria` (`testigo_mm`, `dibujo_util_mm`, `confianza` per groove).
- **ToF depth captures**: the `.json` saved by escaneo.html / the app (`capturas_xr`), as a file per tyre or inside
  the tyre folder; if the folder also has wear-indicator photos, they are the fallback when ToF resolves nothing.
- The position (DI/DD/TI/TD) comes from the name if it appears as a word (`car1_DI`, `R02_TD_ext.jpg`).

## Reproducible examples (checked 2026-11-28 on Windows, Python 3.11)

**Level 1** — sidewall text:
```bash
printf '205/55 R16 91V DOT 1221\n195/65R15 91H XL\nthis is not a tyre\n' > codigos.txt
python -m eval.corregir --nivel 1 --entrada codigos.txt --salida out1/
# ✅ Level 1: 3 elements, 0 with error, 2 with warnings → out1/0001.json … out1/_resumen.json
```

**Level 2** — sidewall photo (`auto` engine: local OCR first, Gemini Flash-Lite only if it doubts, D-032):
```bash
python -m nivel2.sintetico                      # 12 test sidewalls in data/sintetico/nivel2/
python -m eval.corregir --nivel 2 --entrada data/sintetico/nivel2/sint_00_limpia.jpg --salida out2.json
# ✅ 1 element, ~4 s → 185/60 R18 98T, DOT week 47 of 2025, "motor_usado": "local"
```

**Level 3** — wear indicator (synthetic TWI side views, one per groove) and a real ToF capture:
```bash
python -c "import cv2, os; from nivel3.testigo import sintetica as s; os.makedirs('n3/R01_DI', exist_ok=True); [cv2.imwrite(f'n3/R01_DI/R01_{z}.jpg', s(mm, semilla=k)[0]) for k, (z, mm) in enumerate([('int', 6.2), ('cen', 4.8), ('ext', 2.9)], 1)]; cv2.imwrite('n3/R02_TD_ext.jpg', s(3.6, semilla=9)[0])"
cp data/propio/nivel3/tof/R02_DI.json n3/R03_DI.json      # real ToF file (escaneo.html)
python -m eval.corregir --nivel 3 --entrada n3 --salida out3/
# ✅ Level 3: 3 elements, 0 with error, ~0.8 s/element →
#    R01_DI: {"interior": 6.2, "centro": 4.8, "exterior": 2.9}, "metodo_usado": "testigo", "por_estria": {...}
#    R02_TD_ext: exterior 3.6 (the other two null: "sin medida…")
#    R03_DI: "metodo_usado": "tof", all null + "El sensor de profundidad no distingue las estrías…" (honest:
#            ARCore depth at ~20-30 cm does not resolve grooves; see docs/IDEAS.md N3)
```

**Level 4** — vehicle report (local templates by default, D-032; LLM wording only with `RODI_N4_LLM=1`):
```bash
mkdir -p n4 && cat > n4/car1.json <<'EOF'
{"matricula": "1234ABC", "neumaticos": {
  "DI": {"datos": {"ancho_mm": 205, "perfil_pct": 55, "llanta_pulgadas": 16, "dot": {"semana": 12, "anyo": 2021}},
         "profundidad": {"profundidad_mm": {"interior": 5.7, "centro": 3.4, "exterior": 1.8}}},
  "DD": {"profundidad": {"profundidad_mm": {"interior": 6.1, "centro": 6.0, "exterior": 5.9}}},
  "TI": {"profundidad": {"profundidad_mm": {"interior": 1.4, "centro": 1.5, "exterior": 1.5}}},
  "TD": {"profundidad": {"profundidad_mm": {"interior": 3.5, "centro": 3.6, "exterior": 3.4}}}}}
EOF
python -m eval.corregir --nivel 4 --entrada n4 --salida out4.json
# ✅ status DI cambiar · DD correcto · TI ilegal · TD planificar; recommendations cambiar_eje_delantero,
#    cambiar_eje_trasero, revisar_alineacion, …; "redaccion": "plantilla"
```

**Level 5** — damage in the 360° video (resumed, D-035/D-036; checked 2026-11-28 by T-106 on Rodi's `angel` and
`bea` videos, `nivel5.api.detectar` in frame mode):
```bash
python -m eval.corregir --nivel 5 --entrada data/rodi/nivel5/angel.mp4 --salida out5.json   # one video
python -m eval.corregir --nivel 5 --entrada data/rodi/nivel5/ --salida out5/              # one JSON per video
# ✅ Level 5: 2 elements, 0 with error, 0 with warnings, … s/element → out5/
```
Output per video (N5 contract, `docs/CONTRATOS.md`; validated, no `avisos_contrato`):
`{"danos": [{"id", "pieza", "lado", "tipo", "gravedad", "descripcion", "timestamp_s", "t_ini", "t_fin",
"donde_se_ve", "frame", "confianza", "zona", "seguridad", "vistas", ...}], "matricula", "vehiculo", "recorrido",
"avisos", "_segundos"}` — e.g. angel: 3 damages, plate read, "Renault Clio (azul)".
- **Engine:** Gemini (`gemini-3.5-flash-lite`, fallbacks `GEMINI_RESERVA`): one whole-video pass (walk-around,
  plate, vehicle) + batches of 6 sharp frames for the damages. **Needs `GEMINI_API_KEY`**; without it every video
  returns `{"danos": [], "analisis": "no_disponible", "motivo": "sin_clave", "avisos": [...]}` (no crash, counted as
  warning). **D-037: an empty `danos` means "no damage" only when `analisis` is `completo`** — the summary
  (`_resumen.json` → `n5_sin_analisis_completo`) and the console line `⚠️ Level 5: N video(s) NOT fully analysed`
  list the videos that were not (no key, quota, unreadable video). Note: the LLM disk cache answers even without a
  key, so on a machine that already analysed a video the result can be `completo` offline.
- **Time:** ~34 s per video cold (angel 34 s, bea 33 s on Isaac's laptop); a repeat run hits the LLM disk cache
  (`data/cache/llm/`, e.g. 8 s). `RODI_LLM_CACHE=0` forces fresh calls. All 5 videos: about 3 min (estimate; jordi and elisenda are longer).
- Score against Rodi's sheets: see `data/rodi/nivel5/auditoria/README.md` (n3data, T-103).
- Redirecting the output (`> log.txt`) on Windows works (console forced to UTF-8, T-106).

## Tests
```bash
python -m pytest eval -q              # grading + fast integration + robustness (no Gemini)
python -m pytest eval -q -m lento     # integration that calls Gemini (N2, N5)
```

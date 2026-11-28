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
| 3 | a folder with **one subfolder per tyre** (1-3 photos) or one image per tyre | subfolder / image name |
| 4 | one vehicle `.json` (N4 contract), or a folder of `.json` | `.json` name |
| 5 | one video, or a folder of videos | video name |

N3 (D-030, no coins): the photos are **wear-indicator side photos**; each one measures one groove (centre by
default). The position (DI/DD/TI/TD) comes from the name if it appears as a word (`car1_DI`). With 3 photos,
interior → centre → exterior order comes from the photo names (`int|cen|ext`, `interior|centro|exterior`,
`1|2|3`), otherwise alphabetical. ToF depth captures go through `/api/n3` (`capturas_xr`), not this script.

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

**Level 3** — depth from the wear indicator (synthetic TWI side views):
```bash
python -c "import cv2; from nivel3.testigo import sintetica as s; import os; os.makedirs('n3/car1_DI', exist_ok=True); im=s(4.2, semilla=4); cv2.imwrite('n3/car1_DI/cen.jpg', im[0] if isinstance(im, tuple) else im); im=s(1.9, semilla=4); cv2.imwrite('n3/car2_TD.jpg', im[0] if isinstance(im, tuple) else im)"
python -m eval.corregir --nivel 3 --entrada n3 --salida out3.json
# ✅ Level 3: 2 elements, ~0.2 s/element → car1_DI: centre 4.2 mm, car2_TD: centre 1.9 mm,
#    "metodo_usado": "testigo" (the other grooves: null + "use the ToF scanner or their indicator photo")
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

**Level 5** — damage in the 360° video (Gemini; paused, D-015; not run in this check):
```bash
python -m eval.corregir --nivel 5 --entrada data/rodi/nivel5/angel.mp4 --salida out5.json
```

## Tests
```bash
python -m pytest eval -q              # grading + fast integration + robustness (no Gemini)
python -m pytest eval -q -m lento     # integration that calls Gemini (N2, N5)
```

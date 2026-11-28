# eval/

- **Afinidad:** `orq` (D-018: se edita con la tarea del tablero que lo declare en **Toca**).
- **Qué va aquí:** script de corrección `python -m eval.corregir` (llama solo a `nivelX/api.py`, D-005),
  sus tests y la prueba de integración del backend (`test_integracion.py`).
- **Formato:** provisional hasta que Rodi responda la pregunta #1 (`docs/PREGUNTAS_RODI.md`).

## Uso
```bash
python -m eval.corregir --nivel N --entrada <carpeta|archivo> --salida out.json    # todo en un JSON
python -m eval.corregir --nivel N --entrada <carpeta|archivo> --salida out/        # un JSON por elemento
```
- **Salida `.json`:** `{"nivel", "total", "errores", "resultados": {"<id>": <JSON del contrato>}}`.
- **Salida carpeta:** `out/<id>.json` (JSON del contrato de ese elemento) + `out/_resumen.json`
  (`total`, `errores`, `con_error`, `con_avisos`, `contrato_roto`, `segundos_medio`, `elementos`).
- Cada resultado lleva `_segundos`. Un elemento que falla no para el resto: lleva `error`, `avisos` y `traza`.
  Si la respuesta no cumple `docs/CONTRATOS.md`, se devuelve igual con `avisos_contrato`.

| Nivel | Entrada | `<id>` |
|---|---|---|
| 1 | un `.txt`/`.csv` con un código por línea, o una carpeta con un `.txt` por elemento | nº de línea (`0001`) o nombre del `.txt` |
| 2 | una imagen de flanco, o una carpeta de imágenes | nombre de la imagen |
| 3 | una carpeta con una **subcarpeta por neumático** (1-3 fotos) o una imagen por neumático | nombre de la subcarpeta / imagen |
| 4 | un `.json` de vehículo (contrato N4), o una carpeta de `.json` | nombre del `.json` |
| 5 | un vídeo, o una carpeta de vídeos | nombre del vídeo |

N3: la posición (DI/DD/TI/TD) sale del nombre si aparece como palabra (`coche1_DI`). Con 3 fotos, el orden
interior → centro → exterior sale del nombre de la foto (`int|cen|ext`, `interior|centro|exterior`, `1|2|3`);
si no lo dice, orden alfabético. Con 1 foto, la misma medida va a las 3 zonas.

## Ejemplos reproducibles (comprobados el 2026-11-28 en Windows, Python 3.11)

**Nivel 1** — texto del flanco:
```bash
printf '205/55 R16 91V DOT 1221\n195/65R15 91H XL\nesto no es un neumatico\n' > codigos.txt
python -m eval.corregir --nivel 1 --entrada codigos.txt --salida out1/
# ✅ Nivel 1: 3 elementos, 0 con error, 2 con avisos → out1/0001.json … out1/_resumen.json
```

**Nivel 2** — foto del flanco (motor `auto`: OCR local y, si duda, Gemini Flash-Lite):
```bash
python -m nivel2.sintetico                      # 12 flancos de prueba en data/sintetico/nivel2/
python -m eval.corregir --nivel 2 --entrada data/sintetico/nivel2/sint_00_limpia.jpg --salida out2.json
# ✅ 1 elemento, ~4 s → 185/60 R18 98T, DOT semana 47 de 2025, "motor_usado": "local"
python -m eval.corregir --nivel 2 --entrada data/sintetico/nivel2 --salida out2/   # los 12
```

**Nivel 3** — profundidad con la moneda de 1 € (D-016):
```bash
python -m nivel3.sintetico                      # 40 fotos de moneda en data/sintetico/nivel3/
mkdir -p n3/coche1_DI
cp data/sintetico/nivel3/m_limpia_5.6.jpg      n3/coche1_DI/int.jpg
cp data/sintetico/nivel3/m_sombra_3.4.jpg      n3/coche1_DI/cen.jpg
cp data/sintetico/nivel3/m_torcida_1.8.jpg     n3/coche1_DI/ext.jpg
cp data/sintetico/nivel3/m_perspectiva_7.9.jpg n3/coche2_TD.jpg
python -m eval.corregir --nivel 3 --entrada n3 --salida out3/
# ✅ 2 elementos, ~0,2 s → coche1_DI: {"interior": 5.7, "centro": 3.4, "exterior": 1.8}, "posicion": "DI",
#    "anotada": "n3/<archivo>.jpg" (imagen explicativa en data/cache/nivel3/)
```
Sin moneda en la foto, `profundidad_mm` sale a `null` con el aviso "No veo la moneda…" (o una estimación de
Gemini con confianza ≤ 0,4 si hay key; `RODI_N3_SIN_LLM=1` lo desactiva).

**Nivel 4** — informe del vehículo:
```bash
mkdir -p n4 && cat > n4/coche1.json <<'EOF'
{"matricula": "1234ABC", "neumaticos": {
  "DI": {"datos": {"ancho_mm": 205, "perfil_pct": 55, "llanta_pulgadas": 16, "dot": {"semana": 12, "anyo": 2021}},
         "profundidad": {"profundidad_mm": {"interior": 5.7, "centro": 3.4, "exterior": 1.8}}},
  "DD": {"profundidad": {"profundidad_mm": {"interior": 6.1, "centro": 6.0, "exterior": 5.9}}},
  "TI": {"profundidad": {"profundidad_mm": {"interior": 1.4, "centro": 1.5, "exterior": 1.5}}},
  "TD": {"profundidad": {"profundidad_mm": {"interior": 3.5, "centro": 3.6, "exterior": 3.4}}}}}
EOF
RODI_N4_LLM=0 python -m eval.corregir --nivel 4 --entrada n4 --salida out4.json   # sin LLM: resumen por plantilla
# ✅ estados DI cambiar · DD correcto · TI ilegal · TD planificar; recomendaciones cambiar_eje_delantero,
#    cambiar_eje_trasero, revisar_alineacion, …
```

**Nivel 5** — daños en el vídeo 360° (Gemini; en pausa, D-015; no ejecutado en esta comprobación):
```bash
python -m eval.corregir --nivel 5 --entrada data/rodi/nivel5/angel.mp4 --salida out5.json
```

## Tests
```bash
python -m pytest eval -q              # corregir + integración rápida (sin Gemini)
python -m pytest eval -q -m lento     # integración que llama a Gemini (N2, N5)
```

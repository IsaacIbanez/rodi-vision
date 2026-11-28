# nivel3/

- **Dueño:** `n3`
- **Qué va aquí:** Medida de la profundidad del dibujo (interior, centro, exterior) y arnés de error.
- **Contrato:** nivel3.api.medir(rutas_imagenes, posicion) -> dict.
- Para tocar esta carpeta sin ser el dueño: `/mensaje n3` antes.

## Uso
- Métodos (`RODI_N3_METODO` o `medir(..., metodo=)`): `base`, `moneda` (A), `rasante` (B), `llm` (D),
  `combo` (media ponderada por confianza; elige con `RODI_N3_COMBO=moneda,rasante,llm`; avisa si discrepan > 1,5 mm).
- `py -m nivel3.evaluar --todos` → MAE global / por zona / por variante.
- `py -m nivel3.evaluar --todos --calibrar` → MAE en bruto + calibrado honesto (LOO por neumático)
  y guarda `nivel3/calibracion.json` (mm' = a·mm + b por método), que `medir()` aplica solo.
- Tests: `py -m pytest nivel3 -q`.

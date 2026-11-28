# Contratos entre módulos

> **BORRADOR**: se fija cuando Rodi confirme el formato del script de corrección
> (ver `PREGUNTAS_RODI.md` #1). Cambiar un contrato fijado = `/decision` + `/mensaje todos`.

## Convenciones
- Posiciones de neumático: `DI` (delantero izquierdo), `DD`, `TI`, `TD`.
- Zonas: `interior`, `centro`, `exterior`. Medidas en mm con 1 decimal.
- Todo campo calculado lleva `confianza` (0–1) y puede venir `null` si no se pudo leer.
- Todo campo puede sobrescribirse a mano en la app: `"origen": "auto" | "manual"`.

## Nivel 1 y 2 — datos del neumático (propuesta)
```json
{
  "ancho_mm": 205, "perfil_pct": 55, "construccion": "R", "llanta_pulgadas": 16,
  "indice_carga": 91, "carga_kg": 615, "codigo_velocidad": "V", "velocidad_kmh": 240,
  "dot": {"semana": 34, "anyo": 2023, "edad_anyos": 3},
  "confianza": 0.93, "origen": "auto"
}
```

## Nivel 3 — profundidad (propuesta)
```json
{
  "posicion": "DI",
  "profundidad_mm": {"interior": 4.6, "centro": 4.9, "exterior": 4.7},
  "confianza": 0.8, "origen": "auto"
}
```

## Nivel 5 — daño (propuesta)
```json
{
  "id": 1, "pieza": "parachoques_delantero", "lado": "delante",
  "tipo": "rayon", "gravedad": "leve",
  "timestamp_s": 3.4, "frame": "frames/0034.jpg", "confianza": 0.7
}
```

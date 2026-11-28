# Modo demo sin red (plan B, T-019)

Si en la demo falla la red, el túnel o la IA, la app enseña un recorrido **ya calculado** con
respuestas **reales** del backend grabadas antes (`grabado.ts`).

- **Activar:** abrir la app con `?demo=1` (se queda guardado en el móvil). **Apagar:** `?demo=0`.
- **Qué hay grabado** (2026-11-28 17:05, `nivelX.api` reales):
  - N2: 4 flancos de Didac (`data/propio/nivel2/didac_01/03/05/10.jpg`), motor `auto` (local y local+barato).
  - N5: `data/rodi/nivel5/elisenda.mp4` (Gemini).
  - N4: informe real de un vehículo con esos 4 flancos y el N3 de ejemplo, en ES y CA.
  - N3: **valores de ejemplo** (todavía no hay fotos reales válidas). Regenerar cuando las haya.
- **Enchufarlo en `api.ts`** (dueño: `app`), una línea al principio de cada función:
  ```ts
  import * as demo from './demo'
  // leerFlanco:     if (demo.ACTIVO) return demo.leerFlanco()
  // medir:          if (demo.ACTIVO) return demo.medir(imagenes, posicion)
  // informe:        if (demo.ACTIVO) return demo.informe(v)
  // detectarDanos:  if (demo.ACTIVO) return demo.detectarDanos()
  ```
  El N1 ya funciona sin red (`api.interpretar` cae en el validador local).
- **Regenerar** (con el venv y `GEMINI_API_KEY`): llamar a `nivel2.api.leer_flanco`, `nivel5.api.detectar`
  y `nivel4.api.informe` y volcar el resultado en `grabado.ts` (ver la cabecera del archivo).
  Ojo: el N2 con fotos de rueda entera tarda 45-190 s por foto en este portátil.

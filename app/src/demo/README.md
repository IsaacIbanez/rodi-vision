# Modo demo sin red (plan B, T-019)

Si en la demo falla la red, el túnel o la IA, la app enseña un recorrido **ya calculado** con
respuestas **reales** del backend grabadas antes (`grabado.ts`).

- **Activar:** abrir la app con `?demo=1` (se queda guardado en el móvil). **Apagar:** `?demo=0`.
- **Qué hay grabado** (regenerado 2026-11-29, T-142, respuestas reales del backend actual **sin ninguna llamada a la IA**):
  - N2: 4 flancos de Didac (`data/propio/nivel2/didac_01/03/05/10.jpg`), motor `auto` (grabado el 2026-11-28 17:05).
    Entre el 1.º y el 2.º va `didac_06.jpg` (rueda entera a ~1 m, motor local, T-150): sale `repetir` y la 2.ª rueda pide
    repetir la foto del flanco (T-151); la foto repetida recibe la siguiente lectura grabada.
  - N3: rueda **DI con el escaneo Face ID** (`data/propio/nivel3/tof/R03_C_td_r1.json.zz`: 4,7 / 5,1 / 4,9 mm frente a 4,6 del pie de rey,
    *orientativa*, con lectura bruta y corregida) y DD/TI/TD con la foto del testigo de desgaste (`nil/F01/F02/F05.jpg`:
    3,5 / 2,9 / 1,8 mm).
  - N4: informe con las plantillas locales, en CA y ES.
  - N5: `data/rodi/nivel5/elisenda.mp4` desde el paquete de caché (`nivel5.cache_demo`), con los campos de D-037
    (`analisis: completo`) y los nombres de pieza canónicos (8 daños).
  - Ojo: las fotos de cada daño se sacan del vídeo que se graba en ese momento (no del de elisenda).
- **Enchufarlo en `api.ts`** (dueño: `app`), una línea al principio de cada función:
  ```ts
  import * as demo from './demo'
  // leerFlanco:     if (demo.ACTIVO) return demo.leerFlanco()
  // medir:          if (demo.ACTIVO) return demo.medir(imagenes, posicion)
  // informe:        if (demo.ACTIVO) return demo.informe(v)
  // detectarDanos:  if (demo.ACTIVO) return demo.detectarDanos()
  ```
  El N1 ya funciona sin red (`api.interpretar` cae en el validador local).
- **Regenerar** (sin clave y sin llamadas a la IA): el script de T-142 llama al backend en memoria
  (`fastapi.testclient`) con `RODI_N3_SIN_LLM=1`, sin `GEMINI_API_KEY`, tras `py -3 -m nivel5.cache_demo import`,
  y vuelca N3, N4 y N5 en `grabado.ts` (el N2 se conserva). Ver el resultado de T-142 en `coord/tablero/T-142.md`.

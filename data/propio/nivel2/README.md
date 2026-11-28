# data/propio/nivel2 — fotos reales de flanco (N2)

- `didac_01.jpg` … `didac_14.jpg`: 14 fotos reales de flanco hechas por Didac (2026-11-28).
- `etiquetas.csv` (`archivo,codigo,notas`): el código real de cada foto, tecleado a mano.
  10 llevan DOT; en 4 (`didac_03`, `04`, `07`, `08`) el DOT no se veía en la foto → van sin DOT
  y con la nota "DOT no visible en la foto".
- `reservadas.txt` (de `n12`): las que se guardan para validar y no se usan para ajustar.

## Por qué al principio nadie encontraba estas fotos
Didac las dejó primero en una carpeta temporal (`fotosDidac(...)/`) dentro de **su** clon del repo,
sin subir a git. Cada Claude trabaja en **su propio clon y portátil** (D-018), así que `orq`, `n12` y
`n3` solo ven lo que está **commiteado y subido**: hasta que `app` las movió aquí, las renombró
(`didac_NN.jpg`), creó las filas de `etiquetas.csv` y hizo push (commit
"data: 14 fotos reales de flanco de Didac + etiquetas (N2)"), para el resto no existían. Lo mismo
pasó con el DOT: los `.txt` con el DOT estaban otra vez en una carpeta temporal local y llegaron al
repo con el commit "data: DOT real en las etiquetas…".

**Regla:** material que deba usar otro Claude → a `data/propio/<nivel>/` y
`bash scripts/publicar.sh "data: …" data/propio/<nivel>` (D-011). Lo que no está subido, no existe.

## Ojo con estas fotos (medido por `n3`, 17:20)
Son fotos de la rueda entera a ~1 m: el texto ocupa ~30 px y tiene poco contraste. El OCR local acierta
el 37 % de los campos (en el banco sintético, 99 %). Para la demo: **foto de cerca, a 30-40 cm y de
frente al texto** (`205/55 R16 91V` y aparte el `DOT`).

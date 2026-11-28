# data/

D-011: `rodi/` (material original de Rodi, sin tocar) y `propio/` (nuestras fotos/vídeos + CSV de
etiquetas) **van al repo, que es privado**. No lo hagáis público nunca: los datos de Rodi no se publican.
Fuera de git: `cache/` (respuestas del LLM, fotogramas) y `sintetico/` (se regenera).

- `rodi/nivel5/` — 5 vídeos 360° oficiales + fichas de daños (pdf/txt).
- `propio/nivel2/` — fotos de flanco + `etiquetas.csv`.
- `propio/nivel3/` — fotos de banda + `medidas.csv` (foto, posición, zona, mm reales).
- `propio/nivel5/` — vídeos 360° propios + `danos.csv`.
Al subir material: `bash scripts/publicar.sh "data: …" data/<ruta>` y marca tu fila en `docs/MATERIAL.md`.

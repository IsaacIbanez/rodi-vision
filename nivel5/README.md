# nivel5/

- **Dueño:** `n12`
- **Qué va aquí:** Vídeo 360° del coche → daños localizados (Gemini sobre el vídeo entero).
- **Contrato:** `nivel5.api.detectar(ruta_video) -> {"danos": [...], "avisos": [...], "matricula"?}`.
- Para tocar esta carpeta sin ser el dueño: `/mensaje n12` antes.

## Cómo grabar
Empieza **mirando el frontal** del coche y da **una vuelta completa** a ritmo constante (20-40 s,
720p basta). El `lado` se deduce de la posición en el vídeo: 0 % delante, ~25 % primer lateral,
~50 % detrás, ~75 % segundo lateral. Gemini dice cuál es el primer lateral.

## Lista cerrada de piezas (`pieza`)
Siempre una de estas (si no encaja, `otro`). Las palabras `delanter`/`traser` +
`izquierd`/`derech` están en el nombre para que la app coloque el punto en la silueta.

| Lado | Piezas |
|---|---|
| delante | `parachoques_delantero`, `capo`, `parabrisas`, `rejilla`, `faro_delantero_izquierdo`, `faro_delantero_derecho` |
| detras | `parachoques_trasero`, `maletero`, `luna_trasera`, `piloto_trasero_izquierdo`, `piloto_trasero_derecho` |
| izquierda | `aleta_delantera_izquierda`, `aleta_trasera_izquierda`, `puerta_delantera_izquierda`, `puerta_trasera_izquierda`, `llanta_delantera_izquierda`, `llanta_trasera_izquierda`, `cristal_delantero_izquierdo`, `cristal_trasero_izquierdo`, `retrovisor_izquierdo`, `estribo_izquierdo` |
| derecha | `aleta_delantera_derecha`, `aleta_trasera_derecha`, `puerta_delantera_derecha`, `puerta_trasera_derecha`, `llanta_delantera_derecha`, `llanta_trasera_derecha`, `cristal_delantero_derecho`, `cristal_trasero_derecho`, `retrovisor_derecho`, `estribo_derecho` |
| según posición | `techo`, `otro` |

## Campos extra (fuera del contrato, opcionales)
- `matricula` (raíz): si se lee entera, ej. `"1234 ABC"`.
- `vistas` (por daño): cuántas veces lo ha listado el modelo antes de fusionar duplicados.
- `frame`: `frames/<id_video>/<nn>_<décimas>.jpg`; el archivo está en
  `data/cache/nivel5/<id_video>/<nn>_<décimas>.jpg` (fotograma más nítido en t ± 0,4 s).

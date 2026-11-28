# nivel5/

- **Dueño:** `n12`
- **Qué va aquí:** Vídeo 360° del coche → daños localizados (Gemini sobre el vídeo entero).
- **Contrato:** `nivel5.api.detectar(ruta_video) -> {"danos": [...], "avisos": [...], "matricula"?}`.
- Para tocar esta carpeta sin ser el dueño: `/mensaje n12` antes.

## Cómo grabar
Una vuelta completa a ritmo constante (20-60 s, 720p basta), empezando por donde sea: Gemini
devuelve el `recorrido` (qué vista hay en cada tramo), como declaran las fichas de Rodi. El
`lado` sale de la pieza; el recorrido solo rellena el lado de `techo`/`otro` y avisa si
contradice a la pieza.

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

## Campos extra (fuera del contrato, opcionales) — alineados con las fichas de Rodi
Raíz: `matricula` ("1543 LBN"), `vehiculo` ("Renault Clio V (azul)"), `recorrido`
([{"vista": frontal|trasera|lateral_izquierdo|lateral_derecho|techo|detalle, "t_ini", "t_fin"}]).
Por daño:
- `zona`: texto como en la ficha ("Paragolpes delantero, esquina izquierda").
- `descripcion`: el "Desperfecto" de la ficha.
- `seguridad`: alta (≥0,85) · media-alta (≥0,7) · media (≥0,5) · media-baja (≥0,3) · baja.
- `t_ini`, `t_fin` (s) y `donde_se_ve` ("0:10-0:13").
- `vistas`: cuántas veces lo listó el modelo antes de fusionar duplicados.
- `frame`: `frames/<id_video>/<nn>_<décimas>.jpg` (archivo en `data/cache/nivel5/<id_video>/`,
  fotograma más nítido en t ± 0,4 s; el backend lo sirve en `/frames/...`).
Tipos que Rodi anota y no están en el contrato (picotazo, pintura quemada/desconchada, faro
opaco, falta pieza) van como `tipo: "otro"` + `descripcion`.

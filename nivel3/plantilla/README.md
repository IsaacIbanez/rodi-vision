# nivel3/plantilla — tarjeta imprimible para medir el dibujo (T-025)

Tarjeta que se apoya **plana sobre la banda**, puenteando el surco: 2 marcadores **ArUco**
(`DICT_4X4_50`, ids 0 y 1, 30 mm, centros a 100 mm) dan el plano de la banda y la escala; por la
**ranura** (26 × 3,2 mm) se mete la **moneda de 1 €** de pie hasta el fondo del surco. Regla de
100 mm en la tarjeta y **cota de control** de 100 mm fuera para comprobar la impresión.

- `plantilla.pdf` — para imprimir (A4, **al 100 %**, sin "ajustar a la página").
- `plantilla.svg` / `plantilla.html` — lo mismo en vectorial (medidas en mm reales).
- `plantilla.json` — geometría exacta para la medida (T-026, `n3`): posición de los ArUco respecto
  al centro de la ranura, tamaños, moneda.
- `generar.py` — la regenera: `python -m nivel3.plantilla.generar` (PDF con Chrome/Edge headless).

## Montaje (3 pasos)
1. Imprime al 100 % y comprueba que la barra de control mide **100 mm** (±1).
2. Pégala a un cartón plano y recorta la tarjeta y la **ranura gris**.
3. Ponla plana sobre la banda con la ranura sobre el surco, mete la moneda de pie por la ranura
   hasta el fondo y haz la foto a ras de la goma con **los 2 ArUco visibles**.

Comprobado (pantalla, sin imprimir): OpenCV detecta los 2 ArUco; separación medida 99,8 mm y lado
~30 mm. **Falta**: imprimirla de verdad y medir la cota con una regla.

# Protocolo de fotos — Nivel 3 (v3 · D-026: 1 foto por rueda, 3 monedas)

> Dueño: `n3data`. Versión 0 (2026-11-28): sirve para **construir el dataset** y comparar
> variantes. La versión final (v1) se queda con la variante más repetible, y con 1 a 3 fotos por rueda.
> Objetivo: < 30 s por rueda para un recepcionista, sin herramientas raras.

> **Cambio 15:40 (respuesta de Rodi, ver `docs/PREGUNTAS_RODI.md`):** no hay fotos de test
> privadas. Se evalúa en **demo con los neumáticos del stand**: que funcione, explicación,
> originalidad y **UX para el mecánico que recepciona el coche**. El usuario es un mecánico:
> sabe qué es un surco y lleva el móvil en la mano. Prioridad del protocolo: **rapidez y guía en
> pantalla** (la app dice qué zona toca y si la foto vale) por encima de la precisión de laboratorio.
> Para la demo: preparar 2-3 ruedas del stand con desgaste distinto (una cerca de 1,6 mm) y su
> medida con profundímetro, para enseñar "app vs. profundímetro" en directo.

## 1. Para el mecánico en recepción (v3 · D-026: 1 foto por rueda, 3 monedas)
> **Diagnóstico rápido en recepción** (D-020): orienta y prioriza; la confirmación la da el mecánico.
> De **una sola foto** por rueda salen las **3 estrías** (interior, centro, exterior), D-023/D-026.

1. Limpia con la mano las 3 estrías (piedras, barro).
2. Mete **3 monedas de 1 €** (no de 10 cts) **de pie DENTRO** de las 3 estrías, una en cada una,
   **con el canto tocando el fondo**, la cara paralela a las paredes y **escalonadas 3-4 cm** a lo
   largo de la rueda para que no se tapen. ❌ Apoyadas sobre la banda o el hombro no miden nada
   (lección de las 11 primeras fotos: salían 9-12 mm).
3. Ponte en el **lado de fuera** de la rueda. Móvil **a ras de la goma**, a **20-25 cm**, mirando de
   frente la cara de las monedas. Las **3 enteras** en la foto. **Sin flash ni dedos.**
4. **1 foto.** La app mide al momento; si sale "repite la foto", repítela desde el resultado.
5. Opcional (D-024/D-025): foto del **testigo** (§ 1b) para comprobar con otro método.

### 1a. Captura guiada en la app (T-046)
| # | Pantalla | Texto principal | Ayuda | Al validar |
|---|---|---|---|---|
| 0 | Guía (1.ª vez) | 4 pasos + ejemplo "Así: 3 monedas metidas, enteras" / "Así no: lejos o con dedos" | — | "Entendido" |
| 1 | Rueda | "Foto de la banda con 3 monedas" | "desde fuera, a ras de la goma" | — |
| 2 | Resultado | "6,2 · 5,9 · 4,1 mm" + semáforo (mínima) | patrón de desgaste si lo hay | Foto anotada (INTERIOR/CENTRO/EXTERIOR) |

- Avisos: el **primero** en grande (vienen de `medir()` y `calidad.py`), p. ej. "Estría centro sin
  medida: repite su foto", "Acércate", "Los dedos tapan la moneda".
- Lenguaje: "diagnóstico rápido", "orientativo", "lo confirma el mecánico".

### 1b. Foto del testigo de desgaste (TWI) — método proporcional (D-024)
El testigo (bulto dentro del surco, señalado con un triángulo o "TWI" en el flanco) mide **1,6 mm**
desde el fondo. Sirve como **método sin accesorios** y como **comprobación** de la moneda/plantilla:
`profundidad ≈ 1,6 × (altura del surco en px / altura del testigo en px)`.
1. Busca un testigo en la estría (sigue el triángulo del flanco hasta la banda).
2. Móvil **a ras de la goma**, mirando **a lo largo del surco**, con el **testigo en el centro** de
   la foto (`nivel3/testigo.py` busca los bordes en la franja central, ~15 % del ancho).
3. En esa franja se tienen que ver, de arriba abajo: **superficie de la banda → tope del testigo →
   fondo del surco** al pie del testigo. Foto **en horizontal**, sin girar (bordes horizontales).
4. A un palmo, nítida, **sin flash directo**: la sombra del surco ayuda (el hueco debe verse más
   oscuro que la cara del testigo). Sin moneda ni dedos en el centro.
5. Opcional: otra foto con la moneda al lado, para cruzar los dos métodos.
Si la goma está a ras del testigo → **1,6 mm = ilegal**, sin necesidad de medir más.
LiDAR (D-024): solo opcional y fuera de la web; no forma parte del protocolo del mecánico.

### 1a. Captura guiada en la app (para `app`, T-037)
| # | Pantalla | Texto principal | Ayuda | Al validar |
|---|---|---|---|---|
| 0 | Rueda | "Dibujo · Delantera izquierda" | "Necesitas una moneda de 1 €" | — |
| 1-3 | Interior / Centro / Exterior | "Moneda de pie en la estría {zona}" | "Hasta el fondo. Suéltala o cógela por arriba" | Silueta de moneda grande en pantalla |
| — | Cada foto | (disparo) | — | ✅ "Moneda detectada" · ⚠️ "Acércate: la moneda se ve pequeña" · ⚠️ "Mete la moneda hasta el fondo" · ⚠️ "Los dedos tapan la moneda" · ⚠️ "Muy oscura / movida" |
| 4 | Resultado | "6,2 · 5,9 · 4,1 mm" + semáforo (mínima) | "Exterior más gastado: revisar alineación" (si dif. > 1 mm) | Foto con el borde de la moneda dibujado |

- Avisos: el **primero** en grande, no una lista (vienen de `medir()` y `calidad.py`).
- Lenguaje: "diagnóstico rápido", "orientativo", "lo confirma el mecánico". Nunca "medida oficial".

## 2. Captura del dataset (v0, la hacemos nosotros)
Por cada neumático (`neumatico_id` = `N01`, `N02`, …; si está montado: `N01-DI`):

**Medidas (verdad):** profundímetro en el surco principal de cada zona (`interior`,
`centro`, `exterior`), **2 lecturas por zona** en el mismo punto. Apuntar en `punto_medida`
qué surco y a qué distancia del borde (p. ej. `surco2 a 3cm del borde ext`). Zonas mirando
el neumático montado desde fuera: exterior = lado que da a la calle.

**Prioridad (pedida por `n3`):** moneda ×3 → libre → testigo → (45° con flash, como `libre_2`, si sobra) → regla/rasante.

**Fotos** (`data/propio/nivel3/<neumatico_id>/<variante>_<n>.jpg`), en la misma zona de la
vuelta donde se midió:

| variante | cómo | nº |
|---|---|---|
| `moneda` | 1 € de pie en el surco de cada zona; cámara a ras de la goma mirando a lo ancho, cara de la moneda de frente, ~15 cm, sin flash | 3 (una por zona) |
| `regla` | regla/cinta apoyada cruzando la banda, foto de frente | 1–2 |
| `rasante` | linterna de otro móvil a ras de la banda (casi paralela), sala sin luz directa | 1–2 |
| `testigo` | primer plano de un testigo de desgaste (TWI, 1,6 mm) | 1 |
| `libre` | foto normal de frente de toda la banda, sin referencia | 1 |

Sin flash salvo en la rasante (y ahí la luz es la linterna lateral). Móvil: anotar el modelo
en `notas` la primera vez.

## 3. Formato de `data/propio/nivel3/medidas.csv`
`neumatico_id,foto,variante,zona,mm_real,punto_medida,notas`
- Una fila **por lectura del profundímetro** (2 por zona → 6 por neumático).
- Cada foto aparece **al menos en una fila** (columna `foto` = nombre de archivo, p. ej.
  `moneda_1.jpg`; se busca en `<neumatico_id>/`). Las fotos de una sola zona van en las filas
  de esa zona; las de toda la banda se reparten entre las filas.
- `mm_real` con 1 decimal, punto decimal. `zona` ∈ `interior | centro | exterior`.
- Conjunto de **validación** (Fase 1): `neumatico_id` con prefijo `V` (`V01`…); `n3` no lo usa
  para ajustar.

## 4. Pendiente
- Respuesta de Rodi a #2 (¿quién hace las fotos del test? ¿accesorios?) y #3 (puntos de medida).
- Elegir la variante más repetible a partir de los números de `n3` (`python -m nivel3.evaluar`).

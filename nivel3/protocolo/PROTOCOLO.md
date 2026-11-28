# Protocolo de fotos — Nivel 3 (v1 · D-020: solo estría exterior)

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

## 1. Para el mecánico en recepción (v1 · D-020: solo la estría EXTERIOR)
> La app es un **diagnóstico rápido en recepción**: orienta y prioriza; la confirmación la da el
> mecánico. Con el coche en el suelo solo se fotografía bien la **estría exterior** (la del lado de
> la calle). Centro e interior salen como **"Revisión del mecánico: zona no visible sin desmontar"**.

1. Ponte delante de la rueda (en las delanteras, la parte de delante deja ver más banda).
2. Limpia con la mano la estría exterior (piedras, barro).
3. Mete una **moneda de 1 €** de pie en la **estría exterior**, hasta el fondo, con la cara
   paralela a las paredes. **Suéltala** (o sujétala solo por el canto de arriba): los dedos no
   pueden tapar la moneda.
4. Móvil **a ras de la goma**, a **un palmo (~15 cm)**, mirando de frente la cara de la moneda.
   La moneda debe ocupar **al menos 1/4 de la foto**. ❌ No desde arriba ni desde lejos (rueda entera).
5. **Sin flash.** Si hay sombra dura, gírate para que la luz entre de lado.
6. **1 foto** (hasta 3 de la misma estría si la primera sale dudosa). Objetivo: **< 30 s por rueda**.

### 1a. Captura guiada en la app (para `app`, T-030)
| # | Pantalla | Texto principal | Ayuda | Al validar |
|---|---|---|---|---|
| 0 | Rueda | "Dibujo · Delantera izquierda" | "Necesitas una moneda de 1 €" | — |
| 1 | Moneda | "Moneda de pie en la estría exterior" | "Hasta el fondo. Suéltala o cógela por arriba" | — |
| 2 | Encuadre | "Móvil a ras de la goma, a un palmo" | "Que la moneda se vea grande. Sin flash." | Silueta de moneda grande en pantalla |
| 3 | Foto | (disparo) | — | ✅ "Moneda detectada" · ⚠️ "Acércate: la moneda se ve pequeña" · ⚠️ "Mete la moneda hasta el fondo" · ⚠️ "Los dedos tapan la moneda" · ⚠️ "Muy oscura / movida" |
| 4 | Resultado | "Exterior: 4,1 mm" + semáforo | "Centro e interior: revisión del mecánico" | Foto con el borde de la moneda dibujado |

- Avisos: el **primero** en grande, no una lista (vienen de `medir()` y `calidad.py`).
- Sin moneda: "Sin moneda" → 1 foto, modo `llm`, etiqueta "estimación, menos precisa".
- Lenguaje: "diagnóstico rápido", "orientativo", "lo confirma el mecánico". Nunca "medida oficial".

> Histórico (v0, 3 zonas) y modo coche aparcado: sustituidos por esta sección (D-020).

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

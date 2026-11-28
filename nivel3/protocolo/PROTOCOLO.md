# Protocolo de fotos — Nivel 3 (v0.1)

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

## 1. Para el mecánico en recepción (borrador de la v1)
1. Gira el volante (en las delanteras) o colócate de forma que veas la banda de frente.
2. Limpia con la mano la zona de la foto (piedras, barro).
3. Mete una **moneda de 1 €** de pie en el surco longitudinal de la zona (int/centro/ext), con
   la **cara paralela a las paredes del surco**. Limpia y entera en el encuadre.
4. Cámara **a ras de la banda** (a la altura de la goma), mirando **a lo ancho** del neumático,
   con la cara de la moneda de frente, a **~15 cm**. ❌ No desde arriba (se ve el canto) ni en
   diagonal desde arriba (se ve el fondo del surco y la medida sale corta).
5. **Sin flash.** Si hay sombra dura, gírate para que la luz entre de lado, no de frente.
6. Haz **3 fotos**: interior, centro y exterior (una por zona), o 1 foto de toda la banda si
   la variante elegida lo permite.

## 1a. Cotxe aparcat (sense poder girar el volant) — modo rápido
En un coche aparcado solo se llega a **una zona** (normalmente la exterior o el centro de la parte
de la banda que se ve por delante/detrás de la rueda). Vale igual: **1 foto con moneda por rueda**,
en la zona que llegues, y apunta cuál es. Mejor muchas ruedas con 1 zona que pocas con 3.
Truco: en las delanteras, la parte de delante de la rueda deja ver más banda que la de detrás.

## 1b. Captura guiada en la app: textos pantalla a pantalla (para `app`)
> Usuario = mecánico en recepción, una mano con el móvil y otra con la moneda. Frases de ≤ 8
> palabras, un dibujo por paso, botón grande. Objetivo: **< 45 s por rueda**. Sin profundímetro (D-016).

| # | Pantalla | Texto principal | Ayuda (pequeña) | Al validar |
|---|---|---|---|---|
| 0 | Inicio rueda | "Dibujo · Delantera izquierda" | "Necesitas una moneda de 1 €" | — |
| 1 | Zona interior | "Moneda de pie en el surco interior" | "La cara de la moneda mirando hacia ti" | — |
| 2 | Encuadre | "Baja el móvil a ras de la goma" | "A un palmo (~15 cm). Sin flash." | Guía en pantalla: silueta de moneda centrada |
| 3 | Foto | (disparo) | — | ✅ "Moneda detectada" · ⚠️ "No veo la moneda: acércate" · ⚠️ "Desde más abajo" (si se ve el canto) · ⚠️ "Muy oscura / movida: repite" |
| 4-6 | Centro, exterior | igual que 1-3 con "surco central" / "surco exterior" | "Exterior = lado de la calle" | — |
| 7 | Resultado | "6,2 · 5,9 · 4,1 mm" + semáforo | "Exterior más gastado: revisar alineación" (si dif. > 1,5 mm) | Foto con el borde de la moneda dibujado (D-013) |

- Los avisos vienen de `nivel3/calidad.py` y de `medir()` (`avisos`): mostrar el **primero** en
  grande, no una lista.
- Si el mecánico no tiene moneda: botón secundario "Sin moneda" → 1 foto de toda la banda (modo
  `llm`), con la etiqueta "estimación, menos precisa".
- Con D-017, cada foto se sube al hacerla: el resultado de la zona puede aparecer ✅ mientras ya
  se está haciendo la siguiente.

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

# Nivel 3 — ensayo en el stand de Rodi y guion de la demo (D-013)

> Dueño: `n3data`. Rodi juzga el N3 **en directo con sus neumáticos**: que funcione, que se
> explique bien, originalidad y UX para el **mecánico que recepciona**. Ver `docs/DEMO.md` (guion
> general) y `PROTOCOLO.md` (cómo se hace cada foto).

## A. Ensayo en el stand (Nil, ~20 min, antes de la demo)
> **D-016:** no hay profundímetro; la referencia es la **moneda de 1 €** (borde dorado ≈ 3,5 mm).
> "Verdad" para el error: lectura visual de la moneda (¿se ve el borde dorado entero / medio / nada?)
> y los **testigos TWI (1,6 mm)**. Si en el stand de Rodi sí hay profundímetro, usar sus medidas.

1. Elegir **≥ 6 ruedas** (mínimo 3 para el ensayo) con desgaste distinto:
   una nueva (~7-8 mm), una media (~4 mm) y una **gastada (~2 mm, cerca de 1,6 = rojo)**.
2. **1 foto, 3 monedas (D-026).** Por rueda, con una moneda de pie en cada estría (interior / centro / exterior), apuntar a ojo para cada moneda
   cuánto borde dorado se ve (`todo` ≈ < 3 mm · `medio` ≈ 3-5 mm · `nada` ≈ > 5 mm) y si la goma
   está a ras del TWI (= 1,6 mm). En `medidas.csv`: `mm_real` vacío o estimado, y en `notas`
   `ref=moneda_visual` / `ref=twi` / `ref=profundimetro` (id `S01`…, `stand`).
3. Hacer las fotos **con la app** (no con la cámara suelta), tal como lo haría el mecánico:
   3 monedas de 1 € metidas de pie (escalonadas 3-4 cm), desde fuera, móvil a ras a 20-25 cm, sin
   dedos, 1 foto. Cronometrar (objetivo < 45 s por rueda, monedas incluidas).
4. Apuntar por rueda: mm de la app vs. referencia, semáforo, **segundos totales**, y
   cualquier fallo (moneda no detectada, reflejos, sombra de los focos del stand).
5. Repetir la rueda que peor salga cambiando **una sola cosa** (ángulo, distancia, luz) para
   saber qué decirle al mecánico en pantalla.
6. Subir fotos + CSV (`bash scripts/publicar.sh "data: ensayo stand" data/propio/nivel3`) y avisar
   a `n3` (calibración) y `app` (textos de la captura guiada).

**Criterio para ir a la demo con el N3:** en las 3 ruedas, semáforo correcto y error ≤ 1 mm por
estría, en < 45 s por rueda. Si no, la demo enseña la gastada (la más vistosa) y explica el plan B.

## B. Guion N3 en la demo (≈ 60 s)
1. **Problema** (Nil, 10 s): "El mecánico mide el dibujo a ojo o no lo mide; el cliente no lo ve."
2. **En vivo** (30 s): con la rueda gastada del stand, 3 monedas de pie en las 3 estrías y **una
   sola foto** desde fuera. Resultado en segundos: mm de cada estría + semáforo (es un
   **diagnóstico rápido**: lo confirma el mecánico).
3. **Cómo lo mide** (10 s): la app enseña la foto con el borde de la moneda superpuesto y la
   parte tapada = profundidad. Explicable y sin hardware: una moneda de 1 €.
4. **Credibilidad** (10 s): Nil enseña la moneda en el surco a cámara ("se ve medio borde dorado ≈ 3,5 mm") y el TWI;
   "en nuestras pruebas, error medio X mm" (cifra de `nivel3/evaluar.py`).

## C. Preguntas probables
- *¿Y sin moneda?* → modo `llm` (Gemini) con menos confianza; la app lo marca.
- *¿Y si la foto es mala?* → control de calidad: borrosa/oscura → "repite la foto".
- *¿Sustituye al profundímetro?* → no: es un diagnóstico rápido en recepción que prioriza; el
  mecánico lo confirma en el taller.
- *¿Desgaste irregular?* → por eso medimos 3 estrías: interior ≠ exterior = alineación; centro ≠
  bordes = presión.

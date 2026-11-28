# Nivel 3 — ensayo en el stand de Rodi y guion de la demo (D-013)

> Dueño: `n3data`. Rodi juzga el N3 **en directo con sus neumáticos**: que funcione, que se
> explique bien, originalidad y UX para el **mecánico que recepciona**. Ver `docs/DEMO.md` (guion
> general) y `PROTOCOLO.md` (cómo se hace cada foto).

## A. Ensayo en el stand (Nil, ~20 min, antes de la demo)
1. Pedir a Rodi el **profundímetro** y elegir **3 ruedas** con desgaste distinto:
   una nueva (~7-8 mm), una media (~4 mm) y una **gastada (~2 mm, cerca de 1,6 = rojo)**.
2. Por rueda: medir interior / centro / exterior **2 veces** y apuntar (`medidas.csv`, id `S01`…
   con `notas=stand`).
3. Hacer las fotos **con la app** (no con la cámara suelta), tal como lo haría el mecánico:
   moneda de 1 € de pie en el surco, móvil a ras de la goma, 3 zonas. Cronometrar.
4. Apuntar por rueda: mm de la app vs. profundímetro, semáforo, **segundos totales**, y
   cualquier fallo (moneda no detectada, reflejos, sombra de los focos del stand).
5. Repetir la rueda que peor salga cambiando **una sola cosa** (ángulo, distancia, luz) para
   saber qué decirle al mecánico en pantalla.
6. Subir fotos + CSV (`bash scripts/publicar.sh "data: ensayo stand" data/propio/nivel3`) y avisar
   a `n3` (calibración) y `app` (textos de la captura guiada).

**Criterio para ir a la demo con el N3:** en las 3 ruedas, semáforo correcto y error ≤ 1 mm por
zona, en < 60 s por rueda. Si no, la demo enseña la gastada (la más vistosa) y explica el plan B.

## B. Guion N3 en la demo (≈ 60 s)
1. **Problema** (Nil, 10 s): "El mecánico mide el dibujo a ojo o no lo mide; el cliente no lo ve."
2. **En vivo** (30 s): con la rueda gastada del stand, la app guía "zona interior → centro →
   exterior", moneda en el surco, 3 fotos. Resultado en segundos: mm por zona + semáforo.
3. **Cómo lo mide** (10 s): la app enseña la foto con el borde de la moneda superpuesto y la
   parte tapada = profundidad. Explicable y sin hardware: una moneda de 1 €.
4. **Credibilidad** (10 s): Nil mide con el profundímetro de Rodi a la vez y lo dice en voz alta;
   "en nuestras pruebas, error medio X mm" (cifra de `nivel3/evaluar.py`).

## C. Preguntas probables
- *¿Y sin moneda?* → modo `llm` (Gemini) con menos confianza; la app lo marca.
- *¿Y si la foto es mala?* → control de calidad: borrosa/oscura → "repite la foto".
- *¿Desgaste irregular?* → por eso medimos 3 zonas: interior ≠ exterior = alineación/presión.

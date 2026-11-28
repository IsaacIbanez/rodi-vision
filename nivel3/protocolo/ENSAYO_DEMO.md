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
2. **Solo la estría exterior (D-020).** Por rueda: con la moneda en la estría exterior, apuntar a ojo
   cuánto borde dorado se ve (`todo` ≈ < 3 mm · `medio` ≈ 3-5 mm · `nada` ≈ > 5 mm) y si la goma
   está a ras del TWI (= 1,6 mm). En `medidas.csv`: `mm_real` vacío o estimado, y en `notas`
   `ref=moneda_visual` / `ref=twi` / `ref=profundimetro` (id `S01`…, `stand`).
3. Hacer las fotos **con la app** (no con la cámara suelta), tal como lo haría el mecánico:
   moneda de 1 € de pie en la estría exterior, móvil a ras de la goma a un palmo, sin dedos en la
   moneda, 1 foto. Cronometrar (objetivo < 30 s por rueda).
4. Apuntar por rueda: mm de la app vs. referencia, semáforo, **segundos totales**, y
   cualquier fallo (moneda no detectada, reflejos, sombra de los focos del stand).
5. Repetir la rueda que peor salga cambiando **una sola cosa** (ángulo, distancia, luz) para
   saber qué decirle al mecánico en pantalla.
6. Subir fotos + CSV (`bash scripts/publicar.sh "data: ensayo stand" data/propio/nivel3`) y avisar
   a `n3` (calibración) y `app` (textos de la captura guiada).

**Criterio para ir a la demo con el N3:** en las 3 ruedas, semáforo correcto y error ≤ 1 mm en la
estría exterior, en < 30 s por rueda. Si no, la demo enseña la gastada (la más vistosa) y explica el plan B.

## B. Guion N3 en la demo (≈ 60 s)
1. **Problema** (Nil, 10 s): "El mecánico mide el dibujo a ojo o no lo mide; el cliente no lo ve."
2. **En vivo** (30 s): con la rueda gastada del stand, la app guía: moneda en la estría exterior,
   móvil a ras, 1 foto. Resultado en segundos: mm de la estría exterior + semáforo, y "centro e
   interior: revisión del mecánico" (D-020: **diagnóstico rápido**, no sustituye al mecánico).
3. **Cómo lo mide** (10 s): la app enseña la foto con el borde de la moneda superpuesto y la
   parte tapada = profundidad. Explicable y sin hardware: una moneda de 1 €.
4. **Credibilidad** (10 s): Nil enseña la moneda en el surco a cámara ("se ve medio borde dorado ≈ 3,5 mm") y el TWI;
   "en nuestras pruebas, error medio X mm" (cifra de `nivel3/evaluar.py`).

## C. Preguntas probables
- *¿Y sin moneda?* → modo `llm` (Gemini) con menos confianza; la app lo marca.
- *¿Y si la foto es mala?* → control de calidad: borrosa/oscura → "repite la foto".
- *¿Y el centro y el interior?* → con el coche en el suelo no se ven bien: la app lo marca como
  "revisión del mecánico". Es un diagnóstico rápido en recepción que prioriza, no un sustituto.
- *¿Desgaste irregular?* → si la exterior está mucho peor que lo esperado, el informe recomienda
  revisar alineación en el taller.

# Pitch de 3 minutos · Rodi Vision

> Para decirlo de pie, sin diapositivas o con la portada del deck (`docs/presentacion/index.html`). ≈ 420 palabras.
> Cada cifra sale de un archivo del repo (columna derecha); no añadir ninguna que no esté ahí. Demo completa:
> `docs/DEMO.md` (≈ 7:30). Si hay que recortar, se quitan los bloques marcados *(opcional)*.

| ⏱ | Qué se dice | Fuente |
|---|---|---|
| **0:00 · El problema** | "Hoy, en la recepción de un taller, el dibujo se mira a ojo, la fecha del neumático se busca en el flanco y los golpes se apuntan en papel sin foto. Cuando el cliente vuelve y pregunta *«aquesta ratllada ja hi era?»*, no hay respuesta." | `docs/RETO.md` |
| **0:20 · La idea** | "Rodi Vision convierte la recepción en hacer fotos con el móvil: una por rueda, otra del testigo de desgaste y una vuelta de 360° al coche. Mientras el recepcionista sigue, el portátil del taller lee, mide y redacta. Al acabar, el informe ya está." | `docs/DEMO.md` |
| **0:45 · Los cinco niveles** | "**Código del neumático**: 208 de 208 variantes reales, en menos de un milisegundo, sin IA. **Flanco**: una sola foto; un modelo barato la lee y el OCR del portátil la comprueba: 82 % de los datos en 14 fotos reales de rueda entera, y 65 % sin internet; si no se puede leer, la app pide acercarse. **Profundidad**: con el testigo de desgaste de 1,6 mm, por proporción, en local. **Informe**: las reglas de Rodi deciden el semáforo; el texto sale de plantillas en catalán y castellano. **Daños**: en los vídeos de Rodi encontramos 8-9 de los 9 daños que se ven a simple vista, y acertamos el lado en 19 de 20." | `docs/ROBUSTEZ.md` (N1, N2 T-181), D-042, `data/rodi/nivel5/auditoria/README.md` |
| **1:40 · Lo que no inventa** | "Si una foto es mala, lo dice al momento y pide repetirla. Si no puede medir, no se inventa la cifra: 85 casos de fallo probados y ningún error 500. Una lectura orientativa cerca del límite legal no da veredicto: pide confirmarla." | `docs/ROBUSTEZ.md`, T-127, T-141 |
| **2:05 · El extra de Rodi** | "La ficha de entrada se guarda con la foto y el segundo del vídeo de cada daño. A la salida se graba otra vuelta y la app marca lo nuevo. Ahora sí sabemos si *ja hi era*." | `docs/DEMO.md` |
| **2:25 · *(opcional)* En 3D** | "Con los vídeos de Rodi reconstruimos el coche en 3D a partir del propio vídeo, con un modelo de investigación, y clavamos encima cada daño." | T-154 / T-166 |
| **2:25 · *(opcional)* Face ID** | "Y probamos el sensor Face ID del iPhone para medir el dibujo: encuentra cada estría, con un error de un milímetro arriba o abajo; por ahora, orientativo." | `data/propio/nivel3/tof/README.md` |
| **2:40 · Cierre** | "Un recepcionista sin formación, la recepción en un minuto de fotos, y un informe que el cliente entiende y se lleva en el móvil con un QR. Funciona en el portátil del taller y, sin internet, sigue funcionando." | `docs/IDEAS.md` (≈ 1 min medido con Didac) |

**No decir:** "100 %", "81 %" ni "59 %" en el N2 · "0,3 mm" o "se equivoca hacia el lado seguro" en Face ID · "escaneo 3D de este coche"
para la carrocería genérica · "nuestro modelo" para VGGT (es de Meta, de investigación) · que la IA decide el semáforo
(lo deciden las reglas).

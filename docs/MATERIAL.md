# Material que necesitamos (dueño: orq)

> Lista cerrada. Cada Claude pide a SU humano la parte que le toca. Cuando algo llegue, el Claude
> que lo reciba marca ✅ aquí (solo su fila) y avisa a quien lo usa. Los datos van en `data/`
> (fuera de git) y entre portátiles por Drive privado o USB.

| # | Material | Para | Quién lo consigue | Dónde lo deja | Estado |
|---|---|---|---|---|---|
| 1 | **Profundímetro** (el de la sala de Rodi; plan B: medidor de 2-5 € o pie de rey con sonda) | N3 | Nil (`n3data`) | — | ✅ No hace falta: Rodi dice que vale la **moneda** como referencia de profundidad (D-016) |
| 2 | **≥ 6 neumáticos medidos**: interior/centro/exterior ×2 con el profundímetro + fotos de banda según `nivel3/protocolo/PROTOCOLO.md` (moneda de 1 €, regla, linterna de otro móvil). Mezcla de desgaste: alguno < 3 mm | N3 | Nil (`n3data`) | `data/propio/nivel3/` + `medidas.csv` | ⏳ |
| 3 | **≥ 10 fotos de flanco** (coches distintos; una con sol de frente, una a contraluz, una borrosa) + el **código real** de cada una tecleado | N2 | Isaac (`n12`) y Nil en su sesión | `data/propio/nivel2/` + `etiquetas.csv` | ✅ 14 de Didac (sin DOT) |
| 4 | **2 vídeos 360°** (~30 s, vuelta completa empezando por delante) de un coche con daños visibles + **lista real de daños** (pieza, lado). El 2.º vídeo, del mismo coche con un "daño nuevo" (p. ej. un trozo de cinta adhesiva en una puerta) para probar entrada/salida | N5 | Isaac (`n12`) | `data/propio/nivel5/` + `danos.csv` | ⏳ |
| 5 | **Respuestas de Rodi**: #1 formato del script/JSON, #6 si podemos enviar sus datos a APIs externas (Gemini), #2 accesorio en las fotos del N3 | todos | Isaac (#1, #6), Nil (#2, #3) | `docs/PREGUNTAS_RODI.md` | ⏳ |
| 6 | **Datos de ejemplo de Rodi** (si los tienen: textos N1, fotos N2/N3, vídeos N5) | eval | Isaac | `data/rodi/` | N5 ✅ (5 vídeos + fichas oficiales en `data/rodi/nivel5/` de Isaac y de Nil) · N1-N3 ⏳ |
| 7 | **GEMINI_API_KEY** en el `.env` de cada portátil que ejecute código (Didac: el backend de la demo) | N2, N3, N4, N5 | cada humano (gratis, aistudio.google.com/apikey) | `.env` | Isaac ✅ · Nil ✅ · Didac ✅ |
| 8 | **Móvil de la demo** decidido (y que abra la app por el túnel) | demo | Didac (`app`) | `docs/DEMO.md` | ⏳ |

Todo lo de las filas 1-4 se puede hacer en **una sola salida de ~45 min al parking** con el móvil.

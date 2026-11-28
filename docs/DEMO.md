# Guion de la demo (5–10 min + 3 min de preguntas) · v2

> v2 (n12, 2026-11-28 17:15, T-014) sobre la v1 de `app`. Cambios: N2 con dos motores (OCR local 0 € /
> modelo barato, D-014) que se enseñan **a demanda** (D-019); N3 con el sensor de profundidad ToF del móvil y, de respaldo, la foto del testigo de desgaste (D-029/D-030/D-031);
> procesado mientras se escanea (D-017); N4 en 1-2 s; N5 en pausa (D-015).
> Jurado: Marc Pàmpols (Tecnología), Esteban Fandos (Full Stack), Angel Baró (Proyectos e IA).
> Nota: 60 % niveles · **20 % utilidad real** (rápido para el recepcionista, claro para el cliente) ·
> 10 % calidad técnica (robustez con fotos malas) · 10 % presentación.
> Idea fuerza: **"un recepcionista sin formación, < 3 min, y el cliente entiende su informe"**.
> Frase gancho N2: **"lee el flanco sin internet y gratis; solo si duda, pregunta a un modelo barato"**.

## Reparto en el escenario (propuesta; confirmar entre los 3)
| Quién | Papel | Qué hace |
|---|---|---|
| **Didac** | Recepcionista | Lleva el móvil y hace la recepción en directo (pantalla del móvil proyectada). |
| **Isaac** | Narrador | Presenta el problema, explica qué pasa por detrás (N1/N2/N4) y cierra. |
| **Nil** | Experto N3 | Hace el bloque N3 de 60 s (`nivel3/protocolo/ENSAYO_DEMO.md` §B): escaneo ToF de la rueda gastada y el testigo, a cámara. |

## Material (comprobar 15 min antes)
- **Móvil de la demo**: ⏳ (HUMANOS / MATERIAL fila 8), app abierta en catalán, brillo al máximo, sin notificaciones.
- **Portátil** (D-017: el móvil solo captura, el portátil calcula): backend + app compilada + túnel (abajo),
  `GEMINI_API_KEY` en su `.env` y `rapidocr>=3` instalado (OCR local del N2; con la versión vieja baja del 99 % al 47 %).
- **3 ruedas del stand de Rodi** (nueva / media / gastada, ensayo en `ENSAYO_DEMO.md` §A) y el **móvil con sensor ToF** (D-029)
  (D-016: es la referencia; si en el stand hay profundímetro, sirve para comparar en voz alta).
- Un flanco con la **medida legible** (mejor con luz lateral; nada de flash).
- Para la vuelta 360° (N5 en pausa): vídeo grabado antes en el móvil, o los datos de ejemplo.
- Proyección del móvil: `scrcpy` (Android, USB) o duplicar pantalla.
- Un trozo de cinta para "crear" un daño nuevo entre la entrada y la salida (solo si se enseña la salida).

## Arranque (un solo proceso)
```bash
cd app && npm run build && cd ..
uvicorn backend.main:app --host 0.0.0.0 --port 8000
npx -y cloudflared tunnel --url http://localhost:8000     # → URL https://….trycloudflare.com en el móvil
```
Comprobar `https://…/api/salud` → todos los niveles `"real"` y `"gemini": true`. **Clave de Gemini dedicada** en el portátil de la demo (que no la usen los Claudes ese rato): en la capa
gratuita, si se pasa del límite de peticiones, Gemini Flash llega a tardar minutos (medido: ~300 s/foto) y el
N2 corta a los 20 s (`RODI_N2_TOPE_LLM_S`) y se queda con el OCR local. Medido en el portátil de Nil: auto
45-190 s/foto con la clave compartida; en el de Isaac, sin competir, ~7 s. Hacer **una lectura de
flanco de calentamiento** (la 1.ª carga del OCR local tarda más). El QR del informe apunta al túnel (cambia
en cada arranque): generarlo con el túnel de la demo.

## Guion minuto a minuto (≈ 7 min)
| Min | Quién | Pantalla | Qué se dice |
|---|---|---|---|
| 0:00 | Isaac | Portada | "Hoy la recepción se hace a ojo y en papel: el dibujo a ojo, la fecha buscándola en el flanco y los daños apuntados sin foto. *¿Esta ratllada ja hi era?* no tiene respuesta." |
| 0:40 | Isaac | — | "Con Rodi Vision el recepcionista solo hace fotos; mientras sigue, el portátil del taller lee, mide y redacta. Al acabar, todo está listo." |
| 1:00 | Didac | **Nova revisió** → matrícula → *Començar* (arranca el ⏱) | "Un paso por pantalla, sin formación." |
| 1:10 | Didac | **DI**: foto del flanco + escaneo ToF de la banda (o foto del testigo) → pasa sola a **DD** | Isaac: "Cada foto se sube al momento y se procesa en paralelo (⏳ → ✅): el recepcionista no espera." |
| 1:40 | Didac | Foto mala a propósito (tapando la luz) → **"La foto és massa fosca"** | "Robustez: avisa al momento, no después." |
| 2:00 | Didac | **DD, TI, TD** rápido | — |
| 2:30 | Didac | **Revisió**: 4 neumáticos con semáforo, confianza y avisos. **Tocar el icono** junto a la medida leída → "🖥 local · 0 € · ~2 s" | Isaac: "El flanco lo ha leído un OCR **en el portátil, sin internet y gratis**. Si duda (reflejo, letra gastada), pregunta a un modelo barato por menos de una milésima de euro y votan. Lo que escribe la IA lo valida un parser de reglas." |
| 3:00 | Nil | **N3 en 60 s** (rueda gastada): "Escanear con el sensor ToF", móvil a un palmo sobre la banda → interior · centro · exterior en mm + semáforo | "El sensor de profundidad ToF del móvil da un mapa 3D de la banda; las 3 estrías se leen en el portátil, sin internet. Sin ToF, una foto del testigo de desgaste (1,6 mm) da la profundidad por proporción. Medimos 3 zonas: interior ≠ exterior = alineación o presión." (`ENSAYO_DEMO.md` §B) |
| 4:00 | Didac | **Volta de 360°** → ficha de daños (vídeo de reserva / datos de ejemplo; se pueden añadir a mano eligiendo el lado) | Isaac: "La ficha de entrada con foto de cada daño. La detección automática es la parte menos madura: la enseñamos como ayuda, el recepcionista confirma." |
| 4:40 | Didac | **Informe** (ya calculado, 1-2 s): ⏱ < 3 min · semáforo por rueda · recomendación · ficha · **ES/CA** | "Las reglas deciden (semáforo de Rodi, DOT > 10 años, ejes, desgaste irregular); la IA solo redacta, y si tarda, sale una plantilla." |
| 5:20 | Didac | **QR per al client** → escanearlo con otro móvil | "El cliente se lo lleva en el móvil o impreso." |
| 5:40 | Didac | (opcional) **Lliurament (sortida)** → 2.ª vuelta → **"⚠ 1 dany nou"** | "El extra de Rodi: comparar entrada y salida. Ahora sí sabemos si *ja hi era*." |
| 6:20 | Isaac | Arquitectura (1 slide) | Móvil = cámara · portátil = FastAPI con trabajos en paralelo · `nivelX/api.py` · N2: OCR local (RapidOCR) + Gemini Flash-Lite + parser N1 · N3: sensor ToF + testigo de desgaste (local) · N4: reglas + redacción · script de corrección para N1-N3. |
| 6:50 | Didac | **Logo** → vuelve al inicio · botón **reiniciar** (⏱ y datos a cero) | "Listo para el siguiente coche." |
| 7:00 | — | Preguntas | |

## Plan B (si falla algo en directo)
| Falla | Qué hacer (sin parar la demo) |
|---|---|
| **Internet** | El N2 sigue: en **⚙ Ajustes**, motor **Local** (OCR en el portátil). La entrada manual, el semáforo y el informe por plantilla también funcionan sin red. Convertirlo en argumento: "esto es lo que pasa en un taller sin cobertura". |
| Red, IA o backend caídos del todo | Abrir la app con **`?demo=1`** al final de la URL: recorrido completo con respuestas **reales** grabadas antes (4 flancos de Didac, N5 de `elisenda.mp4`, informe ES/CA; N3 de ejemplo). Se queda guardado en el móvil; `?demo=0` lo apaga. Detalle en `app/src/demo/README.md`. |
| Túnel | `cd app && npm run dev:mock` y abrir en el navegador del portátil proyectado. Botón **🧪 Dades d'exemple** en la vuelta 360°. |
| Gemini (cuota) | `auto` se queda en el OCR local; si no lee, escribir la medida en **Revisió** (el N1 la valida en vivo). |
| N3 | Escribir los mm en Revisió (lectura del testigo de desgaste / profundímetro): el semáforo y el informe salen igual. |
| Todo | **Vídeo de reserva** de la demo completa (⏳, lo graba Didac; fuera de git). |

## Preguntas probables (respuesta corta)
- **¿Qué precisión tiene el N2?** → banco sintético (12 flancos, 8 degradaciones): **local 99 %** de campos
  (2 s/foto, 0 €), **barato 100 %** (7 s, 0,0004 €/foto), **auto 100 %** (0,0003 €/foto; el local basta en 1 de
  cada 4). **Fotos reales (14 de Didac, rueda entera a ~1 m): auto 86 %, barato 86 %, local 54 %**; con las 3
  fotos de validación (no usadas para ajustar) 15/15. Los fallos son fotos donde la medida mide ~30 px: **de cerca
  al texto (30-40 cm) sube**. Cuando la IA dice confianza ≥ 0,85, las lecturas fueron perfectas (6/6).
- **¿Por qué dos motores?** → Rodi: "les mola el OCR local, pero los modelos baratos también sirven". Local =
  privacidad, sin internet, 0 €; barato = robustez con reflejos. `auto` combina y vota; un parser de reglas (N1)
  descarta lecturas imposibles (semana 60, fecha futura, medida no plausible).
- **¿Qué error tenéis en el N3?** → cifra de `nivel3/evaluar.py` (⏳ apuntarla aquí antes de la demo).
- **¿Y sin sensor ToF?** → foto de lado del testigo de desgaste (1,6 mm): profundidad por proporción, local y sin accesorios. Si no se puede medir, la app pide repetir y no inventa.
- **¿Qué IA usáis?** → OCR local (RapidOCR) y Gemini (Flash-Lite para el N2, Flash para vídeo y redacción);
  reglas deterministas para semáforo y recomendaciones. Rodi autorizó usar APIs externas con sus datos (D-011).
- **¿Funciona sin internet?** → sí lo esencial: lectura del flanco (local), entrada manual, semáforo e informe.
- **¿Y si la foto es mala?** → control de calidad en el móvil, confianza por dato, avisos y corrección manual.
- **¿Cuánto tarda?** → cronómetro visible; medido: ⏳ (IDEAS → Producto). El procesado va en paralelo (D-017).
- **¿Y los daños de carrocería?** → prototipo: con los 5 vídeos de Rodi lee bien matrícula y vehículo (3/3) pero
  detecta pocos daños; por eso la ficha es editable. Siguiente paso: análisis por fotogramas (IDEAS → Nivel 5).
- **¿Dónde se guardan las fichas?** → prototipo: en el navegador del móvil del taller; en producción, en su sistema de gestión.

## Pendiente
- [ ] Cifras reales del N2 (en curso, n12) y del N3 (n3) en "Preguntas".
- [ ] Ensayo en el stand con las 3 ruedas (`ENSAYO_DEMO.md` §A) y cronometraje real (IDEAS → Producto).
- [ ] Móvil de la demo y `GEMINI_API_KEY` + `rapidocr>=3` en el portátil de la demo.
- [ ] Decidir si se enseña la salida (entrada/salida) o se deja para preguntas (N5 en pausa).
- [ ] Vídeo de reserva grabado — **dónde está**: ⏳.

# Guion de la demo (5–10 min + 3 min de preguntas) · v1 — dueño: `app`

> v1 (app, 2026-11-28). Jurado: Marc Pàmpols (Tecnología), Esteban Fandos (Full Stack), Angel Baró
> (Proyectos e IA). Nota: 60 % niveles · **20 % utilidad real** (rápido para el recepcionista, claro
> para el cliente) · 10 % calidad técnica (robustez con fotos malas) · 10 % presentación.
> Idea fuerza: **"un recepcionista sin formación, < 3 min, y el cliente entiende su informe"**.

## Reparto en el escenario (propuesta; confirmar entre los 3)
| Quién | Papel | Qué hace |
|---|---|---|
| **Didac** | Recepcionista | Lleva el móvil y hace la recepción en directo (pantalla del móvil proyectada). |
| **Isaac** | Narrador | Presenta el problema, explica qué pasa por detrás en cada paso (N1/N2/N5) y cierra. |
| **Nil** | Experto N3 | Mide con el profundímetro a la vez que la app y compara en voz alta; responde sobre el N3. |

## Material (comprobar 15 min antes)
- **Móvil de la demo**: ⏳ (MATERIAL.md fila 8), app abierta en catalán, brillo al máximo, sin notificaciones.
- **Portátil de Didac**: backend + app compilada + túnel (abajo). `GEMINI_API_KEY` en su `.env` (fila 7).
- **Neumático real** de la sala (mejor uno con poco dibujo en un lado → semáforo naranja y "desgaste irregular")
  y, si se puede, **un coche** para la vuelta 360°. Sin coche: vídeo 360° grabado antes, en el móvil.
- Profundímetro de Rodi (o pie de rey) para comparar el N3 en directo.
- Proyección del móvil: `scrcpy` (Android, USB) o duplicar pantalla.
- Un trozo de cinta o pegatina para "crear" un daño nuevo entre la entrada y la salida.

## Arranque (un solo proceso)
```bash
cd app && npm run build && cd ..
uvicorn backend.main:app --host 0.0.0.0 --port 8000
npx -y cloudflared tunnel --url http://localhost:8000     # → URL https://….trycloudflare.com en el móvil
```
Comprobar `https://…/api/salud` → `"gemini": true`. El QR del informe lleva el informe dentro de la URL,
pero apunta al túnel (cambia en cada arranque): generarlo con el túnel de la demo.

## Guion minuto a minuto (≈ 7 min)
| Min | Quién | Pantalla | Qué se dice |
|---|---|---|---|
| 0:00 | Isaac | Portada | "Hoy la recepción se hace a ojo y en papel: el dibujo a ojo, la fecha buscándola en el flanco y los daños apuntados sin foto. *¿Esta ratllada ja hi era?* no tiene respuesta." |
| 0:40 | Isaac | — | "Con Rodi Vision el recepcionista solo hace fotos; la app lee, mide y detecta, y el cliente se lleva un informe claro. Lo hace Didac en directo." |
| 1:00 | Didac | **Nova revisió** → matrícula → *Començar* (arranca el ⏱) | "Un paso por pantalla, sin formación." |
| 1:10 | Didac | **DI**: foto del flanco + foto de la banda → pasa sola a **DD** | Isaac: "Mientras sigue, por detrás Gemini lee el flanco (N2) y el N3 mide el dibujo: el recepcionista no espera." |
| 1:40 | Didac | Foto mala a propósito (tapando la luz) → **"La foto és massa fosca"** | "Robustez: avisa al momento, no después." |
| 2:00 | Didac | **DD, TI, TD** rápido | — |
| 2:30 | Didac | **Revisió**: 4 neumáticos con semáforo, % de confianza y avisos | Nil mide con el profundímetro: "la app dice X mm, el profundímetro Y". Si algo falla: tocar → corregir (el N1 valida lo escrito). |
| 3:15 | Didac | **Volta de 360°** grabada en la app (empezando por el frontal) → ficha con daños numerados y foto de cada uno | Isaac: "N5: Gemini sobre el vídeo; la foto de cada daño sale del propio vídeo." |
| 4:15 | Didac | **Informe**: ⏱ < 3 min · semáforo por rueda · recomendación · ficha · **Pressupost orientatiu** · botón **ES/CA** | "Las reglas deciden (semáforo de Rodi, DOT > 10 años, ejes, desgaste irregular); la IA solo redacta." |
| 5:00 | Didac | **QR per al client** → escanearlo con otro móvil | "El cliente se lo lleva en el móvil o impreso." |
| 5:30 | Didac | (pegar la cinta) **Lliurament (sortida)** → ficha de entrada → 2ª vuelta → **"⚠ 1 dany nou"** (rojo NOU, naranja PITJOR, gris ja hi era) | "El extra de Rodi: comparar entrada y salida. Ahora sí sabemos si *ja hi era*." |
| 6:30 | Isaac | Arquitectura (1 slide) | Móvil = cámara · portátil = FastAPI · `nivelX/api.py` · script de corrección para N1-N3 · Gemini (capa gratuita). |
| 7:00 | — | Preguntas | |

## Plan B (si falla algo en directo)
| Falla | Qué hacer (sin parar la demo) |
|---|---|
| Red / túnel | `cd app && npm run dev:mock` y abrir en el navegador del portátil proyectado. Botón **🧪 Dades d'exemple** en la vuelta 360°; la salida compara con datos de ejemplo (1 nuevo + 1 peor). |
| Gemini (N2/N5) | El flujo sigue: escribir la medida en **Revisió** (el N1 la valida en vivo) y añadir daños a mano eligiendo el lado. Lo dice Rodi en sus FAQ: "introduïu les dades a mà i seguiu". |
| N3 | Escribir los mm del profundímetro en Revisió: el semáforo y el informe salen igual. |
| Todo | **Vídeo de reserva** de la demo completa (⏳, lo graba Didac; fuera de git — ver Pendiente). |

## Preguntas probables (respuesta corta)
- **¿Qué error tenéis en el N3?** → cifra de `nivel3/evaluar.py` (⏳ apuntarla aquí antes de la demo).
- **¿Y la precisión del N2?** → cifra del evaluador de n12 (⏳).
- **¿Qué IA usáis?** → Gemini (capa gratuita) para N2, N5 y la redacción del informe; reglas deterministas para el semáforo y las recomendaciones. Datos de Rodi según su respuesta a la pregunta #6.
- **¿Funciona sin internet?** → el flujo, la entrada manual y el informe sí; la lectura por IA no.
- **¿Y si la foto es mala?** → control de calidad en el móvil, % de confianza por dato y corrección manual.
- **¿Cuánto tarda?** → cronómetro visible; medido: ⏳ (IDEAS → Producto). El procesado no cuenta (FAQ de Rodi) y además va en segundo plano.
- **¿Dónde se guardan las fichas?** → prototipo: en el navegador del móvil del taller; en producción, en su sistema de gestión.

## Pendiente
- [ ] Cronometraje real con Didac (IDEAS → Producto).
- [ ] Móvil de la demo (MATERIAL fila 8) y `GEMINI_API_KEY` en el portátil de Didac (fila 7).
- [ ] Ensayo completo cronometrado (los 3) con neumático real.
- [ ] Vídeo de reserva grabado — **dónde está**: ⏳.
- [ ] Cifras de N2/N3 para las preguntas.

## Diseño (dueño: `diseno`)
Se diseña en Claude Design y solo después se pasa a `app/src/ui/` + `styles.css` (brief de `diseno`, rev. 3).
Los enlaces son privados de la cuenta de Isaac: para que los abra otro, compartirlos desde su menú Share.
- **Sistema de diseño Rodi Vision** (tokens, 14 componentes, voz y reglas de uso): https://claude.ai/artifact/3cue9fMnYEYUiiv8Sm3qtJ
- **Pantallas de la web (móvil 390 px)**: https://claude.ai/artifact/HN92iDSfGggTr89ZzRrFim
  - Hecha: 1 · Inici de la recepció. Pendientes (tras el ok de Isaac a la dirección visual): captura guiada N3,
    resultado por rueda, informe del cliente, ficha de daños.

# Guion de la demo (5–10 min + 3 min de preguntas) — dueño: `app`

> Borrador v0 (app, 2026-11-28). Se ajusta cuando sepamos qué niveles quedan reales.
> Jurado: Marc Pàmpols (Tecnología), Esteban Fandos (Full Stack), Angel Baró (Proyectos e IA).
> Evaluación: 60 % niveles · **20 % utilidad real** (rápido y claro) · 10 % calidad técnica · 10 % presentación.

## Montaje (antes de entrar)
- Portátil (un solo proceso): `cd app && npm run build`, luego `uvicorn backend.main:app --host 0.0.0.0 --port 8000`
  + `npx -y cloudflared tunnel --url http://localhost:8000` → URL https en el móvil (comprobar 5 min antes).
  Necesita `GEMINI_API_KEY` en el `.env` del portátil (N2, N5 y redacción del N4).
- Plan B sin red: `cd app && npm run dev:mock` (todo simulado, mismo flujo).
- Plan C: vídeo grabado de la demo completa + capturas del informe (`docs/demo/`, fuera de git si sale material de Rodi).
- Móvil con brillo al máximo, la app abierta en la pantalla de inicio y en **catalán**.
- Un neumático real de la sala + profundímetro + moneda de 1 € (si N3 la usa).
- Pantalla del portátil duplicada o espejo del móvil (scrcpy en Android) para que el jurado vea lo que pasa.

## Guion (≈ 7 min)
| Min | Quién | Qué se ve | Qué se dice |
|---|---|---|---|
| 0:00 | Presenta | Slide/portada | "Hoy la revisión se hace a ojo y en papel. Rodi Vision la hace con el móvil en menos de 3 minutos, sin formación." |
| 0:45 | Demo (móvil) | Inicio → matrícula → **Començar**, cronómetro en marcha | "Esto es lo que ve el recepcionista: un paso cada vez." |
| 1:00 | Demo | **Flanco DI**: foto real → se rellena medida + DOT con % de confianza | N1+N2: "lee 205/55 R16 91V y el DOT; si se equivoca, se corrige con el teclado". |
| 2:00 | Demo | **Banda DI**: foto → mm por zona + semáforo de color | N3: explicar el protocolo de fotos en 1 frase; comparar en directo con el profundímetro. |
| 2:45 | Demo | Foto mala a propósito (tapando la luz) → "La foto és massa fosca" | Robustez: "avisa al momento, no después". |
| 3:15 | Demo | DD/TI/TD rápido ("Igual que l'anterior" + entrada manual) | "Si un nivel falla, se sigue a mano: el flujo nunca se bloquea." |
| 4:00 | Demo | **Volta 360°**: vídeo corto o uno grabado → lista de daños numerados | N5: daños localizados y con foto. |
| 5:00 | Demo | **Informe**: puntos de color + mm, recomendación, ficha del coche con daños | N4: "las reglas deciden, la IA solo redacta". Enseñar el cronómetro (< 3 min). Botón ES/CA. |
| 6:00 | Presenta | Imprimir/PDF o QR para el cliente | "El cliente se lo lleva; el taller tiene la ficha de entrada." |
| 6:30 | Presenta | Arquitectura (1 slide) | Móvil = cámara · portátil = backend FastAPI · niveles en `nivelX/api.py` · script de corrección. |
| 7:00 | — | Preguntas | |

## Preguntas probables (respuesta corta)
- **¿Qué error tenéis en el N3?** → número de `nivel3/evaluar.py` (llevarlo apuntado).
- **¿Qué IA usáis?** → Gemini (capa gratuita) para N2/N5 y redacción; reglas deterministas para el informe. Datos de Rodi según su respuesta a la pregunta #6.
- **¿Funciona sin internet?** → el flujo y el informe sí (mock / entrada manual); la IA no.
- **¿Y si la foto es mala?** → control de calidad en el móvil + confianza por dato + corrección manual.
- **¿Cuánto tarda?** → cronómetro visible; objetivo < 3 min del recepcionista (el procesado no cuenta).

## Pendiente
- [ ] Cifras reales de N2/N3 en la tabla de preguntas.
- [ ] Ensayo cronometrado con un coche/neumático real.
- [ ] Vídeo de reserva grabado.
- Ojo: el QR del informe lleva el informe dentro de la URL, pero la URL apunta al túnel (cambia en cada arranque): generarlo con el túnel definitivo.

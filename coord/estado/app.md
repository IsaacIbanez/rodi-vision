# Estado de app

- **Actualizado:** 2026-11-28 14:23
- **Latido:** 2026-11-28 14:23 · piloto activo · rol app · clon rodi-vision · equipo DESKTOP-NPBOTNJ
- **Ahora:** Fase 1 · ✅ flujo rápido (1 pantalla/neumático, IA en segundo plano, revisión). ✅ Entrada/salida: ficha guardada en el navegador por matrícula; en la salida, 2ª vuelta y comparación (usa /api/n5/comparar si existe, si no local por pieza+lado): NOU / PITJOR / ja hi era sobre la silueta. Probado con datos de ejemplo (modo mock). ✅ Instrucción de grabación de n12 en pantalla. ✅ Usa POST /api/n5/comparar (probado). ✅ Informe: presupuesto orientativo opcional + pie Rodi. ✅ docs/DEMO.md v1 (reparto, minuto a minuto, plan B).
- **Siguiente:** cronometraje con Didac → IDEAS; entrada/salida con 2 vídeos reales; vídeo de reserva. Después: PWA instalable.
- **Bloqueado por:** nada.
- **Necesito de alguien:** Didac → cronometraje en el móvil, GEMINI_API_KEY en su .env (MATERIAL fila 7), móvil de la demo (fila 8), vídeo de reserva.
- **Ofrezco / ya está listo:** app/: `npm run dev` (usa backend en :8000) o `npm run dev:mock` (sin backend). Móvil: `npx -y cloudflared tunnel --url http://localhost:5173`.

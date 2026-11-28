# Estado de app

- **Actualizado:** 2026-11-28 14:16
- **Latido:** 2026-11-28 14:16 · piloto activo · rol app · clon rodi-vision · equipo DESKTOP-NPBOTNJ
- **Ahora:** Fase 1 · ✅ flujo rápido (1 pantalla/neumático, IA en segundo plano, revisión). ✅ Entrada/salida: ficha guardada en el navegador por matrícula; en la salida, 2ª vuelta y comparación (usa /api/n5/comparar si existe, si no local por pieza+lado): NOU / PITJOR / ja hi era sobre la silueta. Probado con datos de ejemplo (modo mock). ✅ Instrucción de grabación de n12 en pantalla.
- **Siguiente:** probar entrada/salida con 2 vídeos reales (falta GEMINI_API_KEY en el portátil de Didac); informe pulido (presupuesto orientativo); DEMO.md v1.
- **Bloqueado por:** nada.
- **Necesito de alguien:** Didac → cronometrar una recepción en el móvil, GEMINI_API_KEY en el .env del portátil, qué móvil se usa en la demo, vídeo de reserva (más tarde).
- **Ofrezco / ya está listo:** app/: `npm run dev` (usa backend en :8000) o `npm run dev:mock` (sin backend). Móvil: `npx -y cloudflared tunnel --url http://localhost:5173`.

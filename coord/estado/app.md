# Estado de app

- **Actualizado:** 2026-11-28 14:41
- **Latido:** 2026-11-28 14:41 · piloto activo · rol app · clon rodi-vision · equipo DESKTOP-NPBOTNJ
- **Ahora:** Fase 1 · ✅ flujo rápido (1 pantalla/neumático, IA en segundo plano, revisión). ✅ Entrada/salida: ficha guardada en el navegador por matrícula; en la salida, 2ª vuelta y comparación (usa /api/n5/comparar si existe, si no local por pieza+lado): NOU / PITJOR / ja hi era sobre la silueta. Probado con datos de ejemplo (modo mock). ✅ Instrucción de grabación de n12 en pantalla. ✅ Usa POST /api/n5/comparar (probado). ✅ Informe: presupuesto orientativo opcional + pie Rodi. ✅ docs/DEMO.md v1 (reparto, minuto a minuto, plan B). ✅ Cronometrado con Didac: ≈ 1 min (IDEAS). ✅ Arreglado: Android recargaba la pestaña al abrir la cámara (sesión guardada); 360° con cámara nativa por defecto. ✅ GEMINI_API_KEY en el backend de la demo (5 niveles reales). ✅ PWA instalable (icono, manifest, service worker) y sin conexión: N1 e informe con respaldo local. ✅ Firma del cliente en la ficha de entrada (se ve en la salida).
- **Siguiente:** solo lo que pide el reto (decisión de Didac: nada de extras de 'Si acabas antes'; NO haré la pantalla 'taller'). Pendiente: entrada/salida con 2 vídeos reales y vídeo de reserva.
- **Bloqueado por:** nada.
- **Necesito de alguien:** Didac → móvil de la demo (MATERIAL fila 8), probar entrada/salida con 2 vídeos, vídeo de reserva.
- **Ofrezco / ya está listo:** app/: `npm run dev` (usa backend en :8000) o `npm run dev:mock` (sin backend). Móvil: `npx -y cloudflared tunnel --url http://localhost:5173`.

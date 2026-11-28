# Estado de app

- **Actualizado:** 2026-11-28 14:16
- **Latido:** 2026-11-28 14:16 · piloto activo · rol app · clon rodi-vision · equipo DESKTOP-NPBOTNJ
- **Ahora:** ✅ Fase 0 completa. ✅ nivel4/api.py real (21 tests, ca/es). ✅ Control de calidad de foto. ✅ DEMO.md v0. ✅ Informe por enlace/QR (comprimido en la URL, sin BD). ✅ Entrada manual validada en vivo con nivel1 real. ✅ Ficha de entrada N5: silueta con daños numerados (posición por lado+pieza), foto de cada daño sacada del vídeo en el móvil (timestamp_s), gravedad, avisos del N5, alta manual por lado. ✅ Grabación 360° dentro de la app a 720p/2,5 Mbit/s (máx. 40 s ≈ 12 MB), con la cámara nativa como alternativa.
- **Siguiente:** probar la ficha con el N5 real (n12) cuando haya GEMINI_API_KEY en el backend de la demo; pulir informe.
- **Bloqueado por:** nada.
- **Necesito de alguien:** —
- **Ofrezco / ya está listo:** app/: `npm run dev` (usa backend en :8000) o `npm run dev:mock` (sin backend). Móvil: `npx -y cloudflared tunnel --url http://localhost:5173`.

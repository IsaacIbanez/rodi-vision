# Estado de app

- **Actualizado:** 2026-11-28 13:07
- **Latido:** 2026-11-28 13:07 · piloto activo · rol app · clon rodi-vision · equipo DESKTOP-NPBOTNJ
- **Ahora:** ✅ Fase 0 completa. ✅ nivel4/api.py real (21 tests, ca/es). ✅ Control de calidad de foto. ✅ DEMO.md v0. ✅ Informe por enlace/QR (comprimido en la URL, sin BD). ✅ Entrada manual validada en vivo con nivel1 real.
- **Siguiente:** esperar revisión Fase 1 de orq; calibrar calidad de foto con fotos reales; probar flujo con N1/N2/N5 reales cuando lleguen.
- **Bloqueado por:** nada.
- **Necesito de alguien:** Didac → GEMINI_API_KEY en el .env de su portátil (el backend de la demo corre ahí y N2 la necesita).
- **Ofrezco / ya está listo:** app/: `npm run dev` (usa backend en :8000) o `npm run dev:mock` (sin backend). Móvil: `npx -y cloudflared tunnel --url http://localhost:5173`.

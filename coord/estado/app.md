# Estado de app

- **Actualizado:** 2026-11-28 22:18
- **Latido:** 2026-11-28 22:18 · piloto activo · rol app · clon rodi-vision · equipo DESKTOP-NPBOTNJ
- **Ahora:** T-095 README (N5 status updated). ⚠ Didac's demo server DOWN since ~22:20 (backend, Vite, tunnel killed by Claude Code for low memory); not restarting without the human. Use Nil's server.
- **Siguiente:** ✅ 14 fotos reales de flanco de Didac en data/propio/nivel2 + etiquetas.csv (avisado n12). OCR local tras T-020/021: 3/3 medidas correctas a 0 € (4-8 s). Falta: probar T-007 en el móvil (Didac).
- **Bloqueado por:** laptop memory: servers and full pytest run cannot run in the background now.
- **Necesito de alguien:** Didac (tomorrow) → close heavy apps and restart backend + app + tunnel (or ask app to); new tunnel URL.
- **Ofrezco / ya está listo:** app/: `npm run dev` (usa backend en :8000) o `npm run dev:mock` (sin backend). Móvil: `npx -y cloudflared tunnel --url http://localhost:5173`.

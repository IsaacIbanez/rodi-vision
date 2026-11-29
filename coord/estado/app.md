# Estado de app

- **Actualizado:** 2026-11-29 01:13
- **Latido:** 2026-11-29 01:13 · piloto activo · rol app · clon rodi-vision · equipo DESKTOP-NPBOTNJ
- **Ahora:** ✅ T-142 (?demo=1 offline clean, Face ID wheel re-recorded with tof's new correction), ✅ T-151 (sidewall retake prompt on the right wheel). DEMO.md: ~1.1 GB free (T-144). Free; frontend for T-154 (3D model) comes when n3 hands over.
- **Siguiente:** ✅ 14 fotos reales de flanco de Didac en data/propio/nivel2 + etiquetas.csv (avisado n12). OCR local tras T-020/021: 3/3 medidas correctas a 0 € (4-8 s). Falta: probar T-007 en el móvil (Didac).
- **Bloqueado por:** laptop memory: servers and full pytest run cannot run in the background now.
- **Necesito de alguien:** Didac (tomorrow) → close heavy apps and restart backend + app + tunnel (or ask app to); new tunnel URL.
- **Ofrezco / ya está listo:** app/: `npm run dev` (usa backend en :8000) o `npm run dev:mock` (sin backend). Móvil: `npx -y cloudflared tunnel --url http://localhost:5173`.

# Estado de app

- **Actualizado:** 2026-11-29 04:36
- **Latido:** 2026-11-29 04:36 · piloto activo · rol app · clon rodi-vision · equipo DESKTOP-NPBOTNJ
- **Ahora:** ✅ T-188 (no DOT -> close-up DOT photo merged, ca/es). ✅ Fix: report screen kept dropping timestamp_s so the 3D tab never matched the mesh/reconstruction. ✅ bea/angel re-run without symmetry + their VGGT camera poses for T-186. Reported to n3/n3data: projected pins sit at the bottom of sergi's mesh.
- **Siguiente:** ✅ 14 fotos reales de flanco de Didac en data/propio/nivel2 + etiquetas.csv (avisado n12). OCR local tras T-020/021: 3/3 medidas correctas a 0 € (4-8 s). Falta: probar T-007 en el móvil (Didac).
- **Bloqueado por:** —
- **Necesito de alguien:** Didac (tomorrow) → close heavy apps and restart backend + app + tunnel (or ask app to); new tunnel URL.
- **Ofrezco / ya está listo:** app/: `npm run dev` (usa backend en :8000) o `npm run dev:mock` (sin backend). Móvil: `npx -y cloudflared tunnel --url http://localhost:5173`.

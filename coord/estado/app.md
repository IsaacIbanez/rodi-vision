# Estado de app

- **Actualizado:** 2026-11-28 17:53
- **Latido:** 2026-11-28 17:53 · piloto activo · rol app · clon rodi-vision · equipo DESKTOP-NPBOTNJ
- **Ahora:** T-062: ToF capture tool ready (/escaneo.html: label, depth+intrinsics+pose+RGB per capture, <tyre>_<wheel>.json). Waiting for the real test on the ToF phone (humans) to report precision.
- **Siguiente:** ✅ 14 fotos reales de flanco de Didac en data/propio/nivel2 + etiquetas.csv (avisado n12). OCR local tras T-020/021: 3/3 medidas correctas a 0 € (4-8 s). Falta: probar T-007 en el móvil (Didac).
- **Bloqueado por:** prueba en el S25 Ultra (humano) para cerrar T-049.
- **Necesito de alguien:** Didac → móvil de la demo (MATERIAL fila 8), probar entrada/salida con 2 vídeos, vídeo de reserva.
- **Ofrezco / ya está listo:** app/: `npm run dev` (usa backend en :8000) o `npm run dev:mock` (sin backend). Móvil: `npx -y cloudflared tunnel --url http://localhost:5173`.

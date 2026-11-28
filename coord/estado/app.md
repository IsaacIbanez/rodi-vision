# Estado de app

- **Actualizado:** 2026-11-28 15:56
- **Latido:** 2026-11-28 15:56 · piloto activo · rol app · clon rodi-vision · equipo DESKTOP-NPBOTNJ
- **Ahora:** brief rev. 4 · ✅ Captura guiada N3 (PROTOCOLO de n3data: guía con dibujo de la moneda + 3 fotos interior/centro/exterior, en cada neumático y en el modo 'Mesurar un pneumàtic' para la demo/ensayo en el stand); muestra `anotada`/`anotadas` + `explicacion` del N3 si llegan (propuesto a n3). ✅ N2: selector de motor Local (0 €) / Model barat / Auto → campo `motor` en /api/n2, insignia con motor_usado + coste + tiempo_s. ✅ N4: resumen LLM con modelo barato y tope de 8 s → plantilla (de 94 s a ~2 s). ✅ N3: imagen anotada + explicación + primer aviso en grande; la revisión avisa de los neumáticos sin dibujo.
- **Siguiente:** ✅ D-019 en T-007: botón ↺ reiniciar (con confirmación), logo = volver al inicio, motor N2 oculto (icono 🖥/☁ → detalle al tocar; selector en ⚙ Ajustes). Falta: probar T-007 en el móvil (Didac) y subir las fotos de flanco de Didac cuando tengan su código.
- **Bloqueado por:** nada.
- **Necesito de alguien:** Didac → móvil de la demo (MATERIAL fila 8), probar entrada/salida con 2 vídeos, vídeo de reserva.
- **Ofrezco / ya está listo:** app/: `npm run dev` (usa backend en :8000) o `npm run dev:mock` (sin backend). Móvil: `npx -y cloudflared tunnel --url http://localhost:5173`.

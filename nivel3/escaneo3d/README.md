# nivel3/escaneo3d — escaneo 3D de la banda por fotogrametría (T-041, D-027)

El S25 Ultra no tiene LiDAR: reconstruimos la banda en 3D desde un **vídeo corto** con OpenCV + NumPy (CPU, sin
COLMAP) y medimos las 3 estrías en mm. La **moneda de 1 €** de pie en un surco da la escala.

```bash
python -m nivel3.escaneo3d.sintetico          # banco sintético: 8 vídeos, error por estría
python -c "from nivel3.escaneo3d.reconstruir import medir_video; print(medir_video('rueda.mp4'))"
```

## Cómo grabar (propuesta para el protocolo)
- Moneda de 1 € **de pie** en uno de los surcos (cara hacia fuera de la rueda), sin dedos.
- Desde el **lado de fuera** de la rueda, móvil a ~15-20 cm de la banda y algo por encima, en horizontal.
- **Barrido lento de 5-10 s a lo largo de la rueda** (paralelo a los surcos), sin girar el móvil; que la
  moneda salga en todo el vídeo. Sin zoom, con buena luz y sin flash.

## Cómo funciona (`reconstruir.py`)
1. ~8 fotogramas del vídeo · 2. pose relativa entre el primero y el que da ~6 % de paralaje (SIFT + matriz
esencial) · 3. rectificación + estéreo denso SGBM + triangulación → nube de puntos · 4. escala: eje mayor de la
moneda en la imagen × su profundidad / focal = 23,25 mm · 5. plano de la banda por RANSAC · 6. perfil a lo ancho
(dirección con más contraste) → tramos hundidos = surcos; fondo = percentil 85 · 7. exterior = surco más cercano a
la cámara · 8. nube coloreada en `.ply` (`malla`: `n3/escaneo_*.ply`, se sirve como las anotadas).

## Estado (2026-11-28 18:55)
- Sintético (cámara conocida): **MAE 0,27 mm**, 21/24 estrías (7/8 vídeos; en 1 no ve la moneda), ~15 s/vídeo.
  El error que queda es casi todo de la escala con la moneda.
- **Sin probar con un vídeo real.** Riesgos: focal del móvil (se supone 0,78 × lado), goma con poca textura
  (el estéreo necesita detalle), reflejos.

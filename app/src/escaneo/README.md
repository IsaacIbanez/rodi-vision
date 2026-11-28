# ToF depth capture tool — WebXR Depth Sensing (T-049, T-062, D-027/D-029/D-031)

`/escaneo.html` (through the HTTPS tunnel, Chrome Android with ARCore) opens an `immersive-ar` session with
`depth-sensing` and shows live: depth-map resolution, distance to the centre, mm covered by one depth pixel,
temporal noise (std over 1 s, mm) and a horizontal depth profile. Type the label (tyre id, wheel, note), press
**Capturar** 5+ times holding still (portrait, grooves up-down, OUTER sidewall on the RIGHT, ~15 cm), then
**Desar** downloads `<tyre>_<wheel>.json`; **Següent pneumàtic** clears and bumps the id (R03 → R04).
Dataset goes to `data/propio/nivel3/tof/` + `medidas.csv` (n3: `nivel3.profundidad_xr.medir_xr`).

## Saved JSON (`escaneo-<timestamp>.json`)
```jsonc
{
  "dispositivo": "<user agent>",
  "etiqueta": { "neumatico": "R03", "rueda": "DI" | "DD" | "TI" | "TD" | "-", "nota": "free text", "fecha": "ISO" },
  "capturas": [{
    "resumen": { "ancho", "alto", "centro_m", "perfil_m": [64 values, m], "mm_por_px", "ruido_mm" },
    "mapa": {
      "ancho", "alto",                       // depth buffer size (px)
      "formato": "luminance-alpha" | "float32",  // luminance-alpha = uint16 little-endian per pixel
      "raw_to_m",                            // metres = raw * raw_to_m
      "datos_b64",                           // raw depth buffer, base64 (row-major, ancho*alto values)
      "norm_depth_from_norm_view": [16],     // column-major 4x4: normalized view coords -> normalized depth-buffer coords
      "proyeccion": [16],                    // view.projectionMatrix (column-major); fx = P[0]*W/2, fy = P[5]*H/2,
                                             // cx = (1 - P[8])*W/2, cy = (1 + P[9])*H/2 for a W x H image
      "pose_vista": [16],                    // view.transform.matrix: camera pose in the 'local' reference space
      "vista_px": [W, H],                    // viewport size of that view in px
      "rgb_jpeg": "data:image/jpeg;base64,…",  // RGB frame of the same view (WebXR raw camera access), if available
      "rgb_px": [w, h]                       // its size (same intrinsics as `proyeccion`, scaled)
    }
  }]
}
```
Decoding (Python): `np.frombuffer(base64.b64decode(datos_b64), '<u2' or '<f4').reshape(alto, ancho) * raw_to_m`.

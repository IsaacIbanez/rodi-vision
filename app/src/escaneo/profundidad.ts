// Escaneo 3D, vía 1 (D-027, T-049): profundidad en directo con WebXR Depth Sensing (ARCore) en
// Chrome Android. Solo mide y resume; no decide nada del N3 hasta saber la precisión real.
/* eslint-disable @typescript-eslint/no-explicit-any */

export interface Muestra {
  t: number                 // ms
  ancho: number; alto: number   // resolución del mapa de profundidad
  centro_m: number | null   // mediana 5x5 en el centro
  perfil_m: (number | null)[]   // 64 puntos en la línea horizontal central
  mm_por_px: number | null  // lado de un píxel del mapa de profundidad a esa distancia
}

export const soportado = async (): Promise<string | null> => {
  const xr = (navigator as any).xr
  if (!window.isSecureContext) return 'Cal HTTPS (obre-la pel túnel). · Hace falta HTTPS (ábrela por el túnel).'
  if (!xr) return 'Aquest navegador no té WebXR (cal Chrome Android). · Este navegador no tiene WebXR (hace falta Chrome Android).'
  if (!(await xr.isSessionSupported('immersive-ar').catch(() => false))) return 'Aquest mòbil no admet realitat augmentada (ARCore). · Este móvil no admite AR (ARCore).'
  return null
}

const mediana = (xs: number[]) => {
  if (!xs.length) return null
  const s = [...xs].sort((a, b) => a - b); return s[Math.floor(s.length / 2)]
}

/** Lee un mapa de profundidad (XRCPUDepthInformation) y lo resume. */
export function resumir(d: any, view: any): Muestra {
  const val = (x: number, y: number) => {
    try { const m = d.getDepthInMeters(x, y); return m > 0 && Number.isFinite(m) ? m : null } catch { return null }
  }
  const centro: number[] = []
  for (let i = -2; i <= 2; i++) for (let j = -2; j <= 2; j++) {
    const v = val(0.5 + i / d.width, 0.5 + j / d.height); if (v != null) centro.push(v)
  }
  const perfil = Array.from({ length: 64 }, (_, k) => val(0.1 + 0.8 * k / 63, 0.5))
  const c = mediana(centro)
  // FOV horizontal a partir de la matriz de proyección: tan(fov/2) = 1 / P[0]
  const p = view?.projectionMatrix
  const mmPx = c && p ? (2 * c * (1 / p[0]) / d.width) * 1000 : null
  return { t: performance.now(), ancho: d.width, alto: d.height, centro_m: c, perfil_m: perfil, mm_por_px: mmPx }
}

/** Ruido temporal: desviación típica del centro en la ventana (mm). */
export function ruidoMm(muestras: Muestra[]): number | null {
  const v = muestras.map(m => m.centro_m).filter((x): x is number => x != null)
  if (v.length < 5) return null
  const media = v.reduce((a, b) => a + b, 0) / v.length
  return Math.sqrt(v.reduce((a, b) => a + (b - media) ** 2, 0) / v.length) * 1000
}

/** Full capture for offline analysis (n3/n12: depth map -> grooves). Taken inside the XR frame,
 *  because XRCPUDepthInformation is only valid during that frame. */
export interface Captura {
  t: number
  ancho: number; alto: number
  raw_to_m: number                       // rawValueToMeters
  formato: string                        // 'luminance-alpha' (uint16) | 'float32'
  datos_b64: string                      // raw depth buffer, base64
  norm_depth_from_norm_view: number[]    // 4x4 column-major (XRRigidTransform.matrix)
  proyeccion: number[]                   // view.projectionMatrix (intrinsics: fx = P[0]*w/2, fy = P[5]*h/2)
  pose_vista: number[]                   // view.transform.matrix (camera pose in 'local' space)
  vista_px?: [number, number]            // viewport size of the view (for intrinsics in pixels)
  rgb_jpeg?: string                      // RGB camera frame (data URL) via WebXR raw camera access, if available
  tipo_profundidad?: string | null       // session.depthType: 'raw' (sensor) or 'smooth' (ARCore fused), if known
  uso_profundidad?: string | null        // session.depthUsage
  rgb_px?: [number, number]              // its size; same intrinsics as `proyeccion` scaled to this size
}

export interface Sesion { parar: () => void; capturar: () => Promise<Captura> }

/** Abre la sesión AR con profundidad y llama a `onMuestra` en cada frame con datos. */
export async function empezar(overlay: HTMLElement, onMuestra: (m: Muestra) => void, onFin: (motivo?: string) => void): Promise<Sesion> {
  const xr = (navigator as any).xr
  const session = await xr.requestSession('immersive-ar', {
    requiredFeatures: ['depth-sensing'],
    optionalFeatures: ['dom-overlay', 'camera-access'],
    domOverlay: { root: overlay },
    // Ask for RAW depth first (tof, D-034): Chrome's ARCore backend may ignore it and give 'smooth';
    // `session.depthType` (saved in every capture) tells which one we really got.
    depthSensing: { usagePreference: ['cpu-optimized'], dataFormatPreference: ['luminance-alpha', 'float32'],
                    depthTypeRequest: ['raw', 'smooth'] },
  })
  const canvas = document.createElement('canvas')
  const gl = canvas.getContext('webgl', { xrCompatible: true }) as WebGLRenderingContext
  session.updateRenderState({ baseLayer: new (window as any).XRWebGLLayer(session, gl) })
  const ref = await session.requestReferenceSpace('local')
  let vivo = true
  let pendiente: ((c: Captura) => void) | null = null
  const binding = (window as any).XRWebGLBinding ? new (window as any).XRWebGLBinding(session, gl) : null
  const formato: string = session.depthDataFormat ?? 'luminance-alpha'
  const tipo: string | null = session.depthType ?? null   // 'raw' | 'smooth' | null (browser without depthType)
  const uso: string | null = session.depthUsage ?? null    // 'cpu-optimized' | 'gpu-optimized'
  const frame = (_t: number, f: any) => {
    if (!vivo) return
    const layer = session.renderState.baseLayer
    gl.bindFramebuffer(gl.FRAMEBUFFER, layer.framebuffer)
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT)
    const pose = f.getViewerPose(ref)
    const view = pose?.views?.[0]
    if (view) {
      const d = f.getDepthInformation(view)
      if (d) {
        onMuestra(resumir(d, view))
        if (pendiente) {
          const vp = layer.getViewport(view)
          const bytes = new Uint8Array(d.data)
          let bin = ''; for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000))
          const rgb = leerRGB(gl, binding, view)
          pendiente({
            ...rgb,
            t: Date.now(), ancho: d.width, alto: d.height, raw_to_m: d.rawValueToMeters, formato, tipo_profundidad: tipo, uso_profundidad: uso,
            datos_b64: btoa(bin),
            norm_depth_from_norm_view: Array.from(d.normDepthBufferFromNormView.matrix as Float32Array),
            proyeccion: Array.from(view.projectionMatrix as Float32Array),
            pose_vista: Array.from(view.transform.matrix as Float32Array),
            vista_px: vp ? [vp.width, vp.height] : undefined,
          })
          pendiente = null
        }
      }
    }
    session.requestAnimationFrame(frame)
  }
  session.addEventListener('end', () => { vivo = false; onFin() })
  session.requestAnimationFrame(frame)
  return {
    parar: () => { vivo = false; session.end().catch(() => {}) },
    capturar: () => new Promise<Captura>(ok => { pendiente = ok }),
  }
}

/** Reads the RGB camera image of this view (WebXR Raw Camera Access) into a JPEG data URL.
 *  Must be called inside the XR frame. Returns {} if the browser does not expose the camera. */
function leerRGB(gl: WebGLRenderingContext, binding: any, view: any): { rgb_jpeg?: string; rgb_px?: [number, number] } {
  try {
    const cam = view?.camera
    if (!binding || !cam) return {}
    const tex = binding.getCameraImage(cam)
    const w = cam.width, h = cam.height
    const fb = gl.createFramebuffer()
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb)
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0)
    const px = new Uint8Array(w * h * 4)
    gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px)
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.deleteFramebuffer(fb)
    const c = document.createElement('canvas'); c.width = w; c.height = h
    const ctx = c.getContext('2d')!
    const img = ctx.createImageData(w, h)
    for (let y = 0; y < h; y++) img.data.set(px.subarray((h - 1 - y) * w * 4, (h - y) * w * 4), y * w * 4)   // GL is bottom-up
    ctx.putImageData(img, 0, 0)
    return { rgb_jpeg: c.toDataURL('image/jpeg', 0.85), rgb_px: [w, h] }
  } catch { return {} }
}

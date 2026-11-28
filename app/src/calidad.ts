// Photo quality check on the phone, before uploading it:
// mean brightness (dark / burnt) and sharpness (variance of the Laplacian, as in OpenCV).
export interface Calidad { ok: boolean; problema?: 'oscura' | 'quemada' | 'borrosa'; brillo: number; nitidez: number }

const LADO = 400            // a downscaled copy is analysed: fast and stable
// Provisional: calibrate with real photos (tyres are black → low brightness anyway).
export const UMBRAL = { oscura: 35, quemada: 220, borrosa: 40 }

export async function analizar(f: File): Promise<Calidad> {
  const bmp = await createImageBitmap(f)
  const k = LADO / Math.max(bmp.width, bmp.height)
  const w = Math.round(bmp.width * k), h = Math.round(bmp.height * k)
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h
  const ctx = cv.getContext('2d')!
  ctx.drawImage(bmp, 0, 0, w, h); bmp.close()
  const px = ctx.getImageData(0, 0, w, h).data
  const g = new Float32Array(w * h)
  let suma = 0
  for (let i = 0; i < w * h; i++) { g[i] = 0.299 * px[i * 4] + 0.587 * px[i * 4 + 1] + 0.114 * px[i * 4 + 2]; suma += g[i] }
  const brillo = suma / (w * h)
  let m = 0, m2 = 0, n = 0
  for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
    const i = y * w + x
    const l = g[i - 1] + g[i + 1] + g[i - w] + g[i + w] - 4 * g[i]
    m += l; m2 += l * l; n++
  }
  const nitidez = m2 / n - (m / n) ** 2
  const problema = brillo < UMBRAL.oscura ? 'oscura' : brillo > UMBRAL.quemada ? 'quemada' : nitidez < UMBRAL.borrosa ? 'borrosa' : undefined
  return { ok: !problema, problema, brillo: Math.round(brillo), nitidez: Math.round(nitidez) }
}

/** Never blocks the flow: if the analysis fails, the photo is accepted. */
export async function analizarSeguro(f: File): Promise<Calidad> {
  try { return await analizar(f) } catch { return { ok: true, brillo: -1, nitidez: -1 } }
}

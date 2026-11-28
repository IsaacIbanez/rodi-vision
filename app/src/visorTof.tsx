// ToF result view (T-087, D-027/D-031): the Level 3 visual for the jury. From the scan JSON
// (escaneo.html / EscaneoToF) and the /api/n3 answer it draws:
//  1. a heatmap of the tread: how far each pixel sinks below the fitted tread surface (grooves light up);
//  2. the cross-section across the tread with the 3 grooves (interior / centre / exterior) and their mm;
//  3. the traffic-light colour per groove and the confidence.
// Honest: if /api/n3 did not resolve the grooves, it says so and points to the wear-indicator photo.
// Canvas + SVG only. Geometry runs in the browser on one capture (no alignment between captures).
import { useEffect, useMemo, useRef } from 'react'
import { t } from './i18n'
import { COLOR, estadoPorMm } from './reglas'
import { ZONAS, type Profundidad, type Zona } from './types'
import './visorTof.css'

interface MapaCaptura { ancho: number; alto: number; formato?: string; raw_to_m: number; datos_b64: string }
interface ScanJSON { capturas: { resumen?: { centro_m?: number | null }; mapa: MapaCaptura }[] }

const MAX_MM = 10          // colour scale: 0 mm (tread surface) … 10 mm deep
const BANDA_M = 0.04       // tread crop: pixels within ±4 cm of the depth at the centre

/** Depth buffer → metres (row-major, ancho × alto). 0 / NaN = no data. */
export function decodificar(m: MapaCaptura): Float32Array {
  const bin = atob(m.datos_b64)
  const bytes = new Uint8Array(bin.length)
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i)
  const n = m.ancho * m.alto
  const out = new Float32Array(n)
  if ((m.formato ?? '').includes('float')) {
    const f = new Float32Array(bytes.buffer, 0, n)
    for (let i = 0; i < n; i++) out[i] = f[i] * m.raw_to_m
  } else {
    const v = new DataView(bytes.buffer)
    for (let i = 0; i < n; i++) out[i] = v.getUint16(i * 2, true) * m.raw_to_m
  }
  return out
}

/** Least squares z = a + bx + cy + dx² + ey² + fxy (tread curvature), via 6x6 normal equations. */
function ajustarCuadrica(xs: number[], ys: number[], zs: number[]): number[] {
  const A = Array.from({ length: 6 }, () => new Array(6).fill(0)), B = new Array(6).fill(0)
  for (let k = 0; k < zs.length; k++) {
    const x = xs[k], y = ys[k], r = [1, x, y, x * x, y * y, x * y]
    for (let i = 0; i < 6; i++) { B[i] += r[i] * zs[k]; for (let j = 0; j < 6; j++) A[i][j] += r[i] * r[j] }
  }
  for (let i = 0; i < 6; i++) {          // Gaussian elimination with partial pivoting
    let p = i; for (let r = i + 1; r < 6; r++) if (Math.abs(A[r][i]) > Math.abs(A[p][i])) p = r
    ;[A[i], A[p]] = [A[p], A[i]]; [B[i], B[p]] = [B[p], B[i]]
    if (Math.abs(A[i][i]) < 1e-12) continue
    for (let r = i + 1; r < 6; r++) { const f = A[r][i] / A[i][i]; for (let c = i; c < 6; c++) A[r][c] -= f * A[i][c]; B[r] -= f * B[i] }
  }
  const s = new Array(6).fill(0)
  for (let i = 5; i >= 0; i--) { let v = B[i]; for (let c = i + 1; c < 6; c++) v -= A[i][c] * s[c]; s[i] = Math.abs(A[i][i]) < 1e-12 ? 0 : v / A[i][i] }
  return s
}

export interface Relieve {
  ancho: number; alto: number
  hundido_mm: Float32Array          // mm below the fitted surface (NaN outside the tread)
  transpuesto: boolean              // true: grooves ran along x in the buffer → shown rotated
  perfil_mm: number[]               // mean sinking across the tread (left = interior, right = exterior)
}

/** Crop the tread, remove its curvature and build the across-tread profile. */
export function relieve(m: MapaCaptura): Relieve | null {
  const { ancho: w, alto: h } = m
  const d = decodificar(m)
  const centro: number[] = []
  for (let y = Math.floor(h * 0.35); y < h * 0.65; y++) for (let x = Math.floor(w * 0.35); x < w * 0.65; x++) {
    const v = d[y * w + x]; if (v > 0) centro.push(v)
  }
  if (centro.length < 20) return null
  centro.sort((a, b) => a - b)
  const d0 = centro[Math.floor(centro.length / 2)]
  const xs: number[] = [], ys: number[] = [], zs: number[] = []
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const v = d[y * w + x]; if (v > 0 && Math.abs(v - d0) < BANDA_M) { xs.push(x / w); ys.push(y / h); zs.push(v) }
  }
  if (zs.length < 200) return null
  const c = ajustarCuadrica(xs, ys, zs)
  const hund = new Float32Array(w * h).fill(NaN)
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const v = d[y * w + x]; if (!(v > 0 && Math.abs(v - d0) < BANDA_M)) continue
    const X = x / w, Y = y / h
    hund[y * w + x] = (v - (c[0] + c[1] * X + c[2] * Y + c[3] * X * X + c[4] * Y * Y + c[5] * X * Y)) * 1000
  }
  // Grooves run along the axis where the mean profile is flattest: compare the two mean profiles.
  const media = (len: number, f: (i: number, j: number) => number, otros: number) => Array.from({ length: len }, (_, i) => {
    let s = 0, n = 0; for (let j = 0; j < otros; j++) { const v = f(i, j); if (Number.isFinite(v)) { s += v; n++ } }
    return n ? s / n : NaN
  })
  const porColumna = media(w, (x, y) => hund[y * w + x], h)   // varies across x → grooves along y
  const porFila = media(h, (y, x) => hund[y * w + x], w)      // varies across y → grooves along x
  const sd = (a: number[]) => { const v = a.filter(Number.isFinite); const m = v.reduce((p, q) => p + q, 0) / (v.length || 1); return Math.sqrt(v.reduce((p, q) => p + (q - m) ** 2, 0) / (v.length || 1)) }
  const transpuesto = sd(porFila) > sd(porColumna)
  return { ancho: w, alto: h, hundido_mm: hund, transpuesto, perfil_mm: (transpuesto ? porFila : porColumna).filter(Number.isFinite) }
}

/** Colour for "mm below the surface": rubber grey → yellow → orange → red. */
function color(mm: number): [number, number, number] {
  const k = Math.max(0, Math.min(1, mm / MAX_MM))
  const pasos: [number, number, number][] = [[58, 59, 64], [246, 209, 0], [242, 106, 27], [200, 40, 30]]
  const p = k * (pasos.length - 1), i = Math.min(pasos.length - 2, Math.floor(p)), f = p - i
  return [0, 1, 2].map(c => Math.round(pasos[i][c] + (pasos[i + 1][c] - pasos[i][c]) * f)) as [number, number, number]
}

function Mapa({ r }: { r: Relieve }) {
  const cv = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const W = r.transpuesto ? r.alto : r.ancho, H = r.transpuesto ? r.ancho : r.alto
    const val = (x: number, y: number) => r.transpuesto ? r.hundido_mm[x * r.ancho + y] : r.hundido_mm[y * r.ancho + x]
    // Crop to the pixels that belong to the tread (no empty black margins)
    let x0 = W, y0 = H, x1 = -1, y1 = -1
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (Number.isFinite(val(x, y))) {
      x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y)
    }
    if (x1 < 0) return
    const w = x1 - x0 + 1, h = y1 - y0 + 1
    const c = cv.current!; c.width = w; c.height = h
    const ctx = c.getContext('2d')!, img = ctx.createImageData(w, h)
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const v = val(x + x0, y + y0), o = (y * w + x) * 4
      if (!Number.isFinite(v)) { img.data[o + 3] = 0; continue }
      const [R, G, B] = color(v); img.data[o] = R; img.data[o + 1] = G; img.data[o + 2] = B; img.data[o + 3] = 255
    }
    ctx.putImageData(img, 0, 0)
  }, [r])
  return <canvas ref={cv} className="vtof-mapa" aria-label={t('vtofMapa')} />
}

function Perfil({ r, mm }: { r: Relieve; mm: Record<Zona, number | null> }) {
  const p = r.perfil_mm, W = 320, H = 130, top = 18, alto = 92
  const max = Math.max(MAX_MM / 2, ...p.map(v => Math.abs(v)))
  const x = (i: number) => (i / Math.max(1, p.length - 1)) * W
  const y = (v: number) => top + (Math.max(-max, Math.min(max, v)) + max) / (2 * max) * alto   // deeper = lower
  const puntos = p.map((v, i) => `${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(' ')
  return (
    <svg className="vtof-perfil" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={t('vtofPerfil')}>
      <line x1="0" y1={y(0)} x2={W} y2={y(0)} className="vtof-superficie" />
      {ZONAS.map((z, i) => {
        const e = estadoPorMm(mm[z]), x0 = (i * W) / 3
        return <g key={z}>
          <rect x={x0 + 2} y={top} width={W / 3 - 4} height={alto} rx="6" fill={e ? COLOR[e] : 'transparent'} opacity="0.14" />
          <text x={x0 + W / 6} y="12" textAnchor="middle" className="vtof-zona">{t(z)}</text>
          <text x={x0 + W / 6} y={H - 4} textAnchor="middle" className="vtof-mm" fill={e ? COLOR[e] : undefined}>
            {mm[z] != null ? `${mm[z]!.toFixed(1).replace('.', ',')} mm` : t('vtofNoResuelta')}
          </text>
        </g>
      })}
      <polyline points={puntos} className="vtof-linea" />
    </svg>
  )
}

/** Pick the capture whose centre distance is the median (the steadiest, most typical one). */
function capturaTipica(s: ScanJSON): MapaCaptura | null {
  const cs = s.capturas.filter(c => c.mapa?.datos_b64)
  if (!cs.length) return null
  const orden = [...cs].sort((a, b) => (a.resumen?.centro_m ?? 0) - (b.resumen?.centro_m ?? 0))
  return orden[Math.floor(orden.length / 2)].mapa
}

export function VisorTof({ escaneo, resultado }: { escaneo: ScanJSON; resultado: Profundidad }) {
  const r = useMemo(() => { const m = capturaTipica(escaneo); return m ? relieve(m) : null }, [escaneo])
  const mm = resultado.profundidad_mm
  const resuelto = ZONAS.some(z => mm[z] != null)
  return (
    <div className="vtof">
      <div className="vtof-cab">
        <b>{t('vtofTitulo')}</b>
        <span className="vtof-conf">{t('vtofConfianza')} {Math.round((resultado.confianza ?? 0) * 100)} %</span>
      </div>
      {r ? <>
        <div className="vtof-fila">
          <Mapa r={r} />
          <div className="vtof-leyenda" aria-hidden="true">
            <span>0 mm</span><i /><span>{MAX_MM} mm</span>
          </div>
        </div>
        <Perfil r={r} mm={mm} />
        <p className="vtof-nota">{t('vtofLado')}</p>
      </> : <p className="vtof-nota">{t('vtofSinMapa')}</p>}
      {!resuelto && <p className="vtof-aviso">{t('vtofNoResueltoTexto')}</p>}
    </div>
  )
}

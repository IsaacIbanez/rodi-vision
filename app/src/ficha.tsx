// Ficha de entrada del taller (N5): silueta del coche desde arriba con los daños numerados,
// como el slide 9 de Rodi. Las fotos de cada daño se sacan en el móvil del propio vídeo
// (fotograma en `timestamp_s`), sin pedir nada más al backend.
import { Component, lazy, Suspense, useState, type ReactNode } from 'react'
import type { Dano } from './types'
import { idioma, nombrePieza, t, textoDano } from './i18n'
import { Icono } from './ui'

export type DanoFicha = Pick<Dano, 'id' | 'lado' | 'descripcion'> & Partial<Dano> & {
  miniatura?: string
  marca?: 'nuevo' | 'agravado' | 'ya'   // comparación entrada/salida
  gravedad_antes?: string
  sin_confirmar?: boolean   // T-197: seen only at the exit, but that place is not clear in the entry video
}
const CLASE_MARCA = { nuevo: '', agravado: ' peor', ya: ' ya' } as const
/** orq 07:30: two laps of the same car often differ by one severity level (leve→media) by chance → a one-level rise is
 *  "to check", only a two-level rise (leve→grave) is "worse". */
const NIVEL: Record<string, number> = { leve: 0, media: 1, grave: 2 }
export const soloRevisar = (d: { marca?: string; gravedad?: string; gravedad_antes?: string }) =>
  d.marca === 'agravado' && (NIVEL[d.gravedad ?? ''] ?? 0) - (NIVEL[d.gravedad_antes ?? ''] ?? 0) < 2

// Coordenadas en un coche de 300×144 con el frontal a la DERECHA (x=300).
// x a lo largo del coche según la pieza (lista cerrada de n12 en nivel5/README.md).
const X_PIEZA: [RegExp, number][] = [
  [/^faro/, 282], [/^piloto/, 18], [/^aleta_delantera/, 250], [/^aleta_trasera/, 50],
  [/^llanta_delantera/, 227], [/^llanta_trasera/, 77], [/^retrovisor/, 205],
  [/^(puerta|cristal)_delanter/, 182], [/^(puerta|cristal)_traser/, 118], [/^estribo/, 150],
  [/^(capo|parabrisas)/, 235], [/^(maletero|luna_trasera)/, 45], [/^techo/, 150],
]
export function posicionBase(d: DanoFicha): [number, number] {
  const p = (d.pieza ?? '').toLowerCase()
  const izq = /izquierd/.test(p), der = /derech/.test(p)
  const xp = X_PIEZA.find(([r]) => r.test(p))?.[1]
  if (/^(capo|parabrisas|techo|maletero|luna_trasera)/.test(p)) return [xp!, 80]   // piezas de arriba
  // The part name wins over `lado` (T-116: a rear bumper must never land on the front)
  const yExtremo = izq ? 40 : der ? 120 : 80
  if (/^parachoques_trasero/.test(p)) return [0, yExtremo]
  if (/^(parachoques_delantero|rejilla)/.test(p)) return [300, yExtremo]
  if (d.lado === 'delante' && xp == null) return [300, yExtremo]
  if (d.lado === 'detras' && xp == null) return [0, yExtremo]
  const x = xp ?? (/delanter/.test(p) ? 225 : /traser/.test(p) ? 75 : 150)
  const lado = izq ? 'izquierda' : der ? 'derecha' : d.lado
  return [x, lado === 'izquierda' ? 8 : lado === 'derecha' ? 152 : 80]
}
/** Posiciones sin solaparse: si un punto cae encima de otro, se desplaza a lo largo del borde. */
function posiciones(danos: DanoFicha[]): [number, number][] {
  const usadas: [number, number][] = []
  for (const d of danos) {
    let [x, y] = posicionBase(d)
    const vertical = x <= 0 || x >= 300
    for (let k = 1; usadas.some(([a, b]) => Math.hypot(a - x, b - y) < 28) && k < 12; k++) {
      const paso = Math.ceil(k / 2) * 30 * (k % 2 ? 1 : -1)
      const [x0, y0] = posicionBase(d)
      if (vertical) y = Math.min(150, Math.max(10, y0 + paso)); else x = Math.min(290, Math.max(10, x0 + paso))
    }
    usadas.push([x, y])
  }
  return usadas
}

function Coche2D({ danos }: { danos: DanoFicha[] }) {
  const pos = posiciones(danos)
  return (
    <svg className="rv-coche" viewBox="-24 -22 348 208" role="img" aria-label={t('ficha')}>
      {[[52, -2], [204, -2], [52, 148], [204, 148]].map(([x, y]) =>
        <rect key={`${x}${y}`} className="rv-coche-rueda" x={x} y={y} width="48" height="14" rx="4" />)}
      <path className="rv-coche-tinta" d="M212 9l5-11h11l-4 11zM212 151l5 11h11l-4-11z" />
      <rect className="rv-coche-chapa" x="0" y="8" width="300" height="144" rx="44" />
      <path className="rv-coche-linea" d="M214 26q22 54 0 108M92 28q-16 52 0 104" />
      <rect className="rv-coche-techo" x="104" y="32" width="96" height="96" rx="18" />
      <rect className="rv-coche-faro" x="284" y="30" width="9" height="26" rx="4.5" />
      <rect className="rv-coche-faro" x="284" y="104" width="9" height="26" rx="4.5" />
      <text className="rv-coche-rotulo" x="150" y="182" textAnchor="middle">{t('delante')} →</text>
      {danos.map((d, i) => {
        const [x, y] = pos[i]
        // La forma cambia además del color: círculo rojo = nuevo, cuadrado naranja = peor, círculo gris = ya estaba
        return (
          <g key={d.id} className={'rv-coche-dano' + CLASE_MARCA[d.marca ?? 'nuevo']}>
            {d.marca === 'agravado' ? <rect x={x - 14} y={y - 14} width="28" height="28" rx="7" /> : <circle cx={x} cy={y} r="15" />}
            <text x={x} y={y + 5} textAnchor="middle">{d.id}</text>
          </g>)
      })}
    </svg>
  )
}

// T-157: optional 3D view (generic car body with the damages pinned), loaded on demand so three.js is not in the
// first bundle. The 2D sheet stays the default and the fallback (no WebGL, chunk fails to load, render error).
const Ficha3D = lazy(() => import('./ficha3d'))
const hayWebGL = (() => { let v: boolean | undefined; return () => v ??= (() => { try { return !!document.createElement('canvas').getContext('webgl2') } catch { return false } })() })()
class Respaldo extends Component<{ fallback: ReactNode; children: ReactNode }, { fallo: boolean }> {
  state = { fallo: false }
  static getDerivedStateFromError() { return { fallo: true } }
  render() { return this.state.fallo ? this.props.fallback : this.props.children }
}

// T-208 / D-052: after the 360° video, the 3D "scan → found" reveal opens first (lazy; ?v3d=0 or
// localStorage.rodi3d = '0' turn it off; any error → the 2D sheet, onFallo).
const Revelar3D = lazy(() => import('./revelar3d'))
const conRevelar = () => {
  try { return new URLSearchParams(location.search).get('v3d') !== '0' && localStorage.getItem('rodi3d') !== '0' } catch { return true }
}

export function Coche({ danos, matricula, revelar }: { danos: DanoFicha[]; matricula?: string; revelar?: boolean }) {
  const [vista, setVista] = useState<'2d' | '3d' | 'revelar'>(() => (revelar && conRevelar() && hayWebGL() ? 'revelar' : '2d'))
  const plano = <Coche2D danos={danos} />
  if (!hayWebGL()) return plano
  const reserva = <div style={{ height: 300 }} />   // same height as the 3D view: no layout jump while it loads
  return <>
    <div className="rv-segmentos no-print" role="group" aria-label={t('vista3d')}>
      <button aria-pressed={vista === '2d'} onClick={() => setVista('2d')}>{t('vista2d')}</button>
      <button aria-pressed={vista !== '2d'} onClick={() => setVista(revelar && conRevelar() ? 'revelar' : '3d')}>{t('vista3d')}</button>
    </div>
    {vista === 'revelar'
      ? <><div className="no-print"><Respaldo fallback={plano}><Suspense fallback={reserva}><Revelar3D danos={danos} matricula={matricula} onFallo={() => setVista('2d')} /></Suspense></Respaldo></div>
        <div className="rv-solo-print">{plano}</div></>
      : vista === '3d'
        ? <Respaldo fallback={plano}><Suspense fallback={plano}><Ficha3D danos={danos} matricula={matricula} /></Suspense></Respaldo>
        : plano}
  </>
}

/** T-208: the turning generic car with "analitzant…" while the 360° video is being analysed (no pins). Nothing if
 *  there is no WebGL, the reveal is off, or anything fails. */
export function CocheEspera() {
  const [fallo, setFallo] = useState(false)
  if (fallo || !hayWebGL() || !conRevelar()) return null
  return <Respaldo fallback={null}><Suspense fallback={<div style={{ height: 300 }} />}>
    <Revelar3D danos={[]} espera onFallo={() => setFallo(true)} />
  </Suspense></Respaldo>
}

/** T-208 part 1 (D-050): the scanned tread as a 3D relief on the wheel card, only when the scan answer has `relieve`. */
const Relieve3D = lazy(() => import('./relieve3d'))
export function Relieve({ relieve }: { relieve: unknown }) {
  if (!relieve || !hayWebGL() || !conRevelar()) return null
  return <Respaldo fallback={null}><Suspense fallback={<div style={{ height: 180 }} />}>
    <Relieve3D relieve={relieve as never} />
  </Suspense></Respaldo>
}

/** Fotograma del vídeo en el segundo `t` como JPEG pequeño (data URL). */
export async function fotograma(video: File, seg: number, ancho = 320): Promise<string | undefined> {
  const url = URL.createObjectURL(video)
  try {
    const v = document.createElement('video')
    v.muted = true; v.playsInline = true; v.preload = 'auto'; v.src = url
    await new Promise<void>((ok, ko) => { v.onloadedmetadata = () => ok(); v.onerror = () => ko(new Error('video')) })
    v.currentTime = Math.min(Math.max(seg, 0), Math.max(v.duration - 0.1, 0))
    await new Promise<void>((ok, ko) => { v.onseeked = () => ok(); v.onerror = () => ko(new Error('seek')); setTimeout(ok, 4000) })
    const cv = document.createElement('canvas')
    cv.width = ancho; cv.height = Math.round(ancho * v.videoHeight / v.videoWidth) || ancho
    cv.getContext('2d')!.drawImage(v, 0, 0, cv.width, cv.height)
    return cv.toDataURL('image/jpeg', 0.7)
  } catch { return undefined } finally { URL.revokeObjectURL(url) }
}

export function ListaDanos({ danos, onBorrar }: { danos: DanoFicha[]; onBorrar?: (id: number) => void }) {
  return (
    <ul className="rv-danos">{danos.map(d => (
      <li key={d.id} className="rv-dano">
        <span className={'rv-dano-num' + CLASE_MARCA[d.marca ?? 'nuevo']}>{d.id}</span>
        {(d.miniatura || d.frame) && <img className="rv-dano-foto" src={d.miniatura ?? '/' + d.frame} alt=""
          onError={e => { const im = e.currentTarget; if (d.frame && d.miniatura && !im.src.endsWith(d.frame)) im.src = '/' + d.frame; else im.style.display = 'none' }} />}
        <span className="rv-dano-txt">
          {d.marca && d.marca !== 'ya' && <span className={'rv-chip ' + (d.marca === 'nuevo' && !d.sin_confirmar ? 'nuevo' : 'peor')}>{t(d.marca === 'nuevo' ? (d.sin_confirmar ? 'marcaConfirmar' : 'marcaNuevo') : soloRevisar(d) ? 'marcaRevisar' : 'marcaAgravado')}</span>}
          {d.pieza && d.pieza !== 'otra' && <b className="rv-dano-pieza">{nombrePieza(d.pieza)}: </b>}
          {textoDano(d).linea}
          {d.gravedad && <> <span className={'rv-chip' + (d.gravedad === 'grave' ? ' baja' : d.gravedad === 'media' ? ' media' : '')}>{t(d.gravedad)}</span></>}
          {d.confianza != null && d.confianza < 1 && <small className="rv-ayuda"> · {Math.round(d.confianza * 100)}%</small>}
          {/* Columns of Rodi's sheet (D-012): where on the car and where in the video */}
          {textoDano(d).detalle && <small className="rv-ayuda" style={{ display: 'block' }}>{textoDano(d).detalle}</small>}
          {/* zona is the model's free Spanish text: shown in Spanish only (T-205) */}
          {((idioma() === 'es' && d.zona) || d.donde_se_ve) && <small className="rv-ayuda" style={{ display: 'block' }}>
            {[idioma() === 'es' && d.zona, d.donde_se_ve && `${t('dondeSeVe')} ${d.donde_se_ve}`].filter(Boolean).join(' · ')}
          </small>}
        </span>
        {onBorrar && <button className="rv-dano-x" onClick={() => onBorrar(d.id)} aria-label={`${t('quitarDano')} ${d.id}`}><Icono n="x" t="s" /></button>}
      </li>))}
    </ul>
  )
}

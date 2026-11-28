// Ficha de entrada del taller (N5): silueta del coche desde arriba con los daños numerados,
// como el slide 9 de Rodi. Las fotos de cada daño se sacan en el móvil del propio vídeo
// (fotograma en `timestamp_s`), sin pedir nada más al backend.
import type { Dano } from './types'
import { t } from './i18n'

export type DanoFicha = Pick<Dano, 'id' | 'lado' | 'descripcion'> & Partial<Dano> & {
  miniatura?: string
  marca?: 'nuevo' | 'agravado' | 'ya'   // comparación entrada/salida
  gravedad_antes?: string
}
const COLOR_MARCA = { nuevo: '#e03c31', agravado: '#ff7a30', ya: '#9a9a9a' }

// Coordenadas en un coche de 300×144 con el frontal a la DERECHA (x=300).
// x a lo largo del coche según la pieza (lista cerrada de n12 en nivel5/README.md).
const X_PIEZA: [RegExp, number][] = [
  [/^faro/, 282], [/^piloto/, 18], [/^aleta_delantera/, 250], [/^aleta_trasera/, 50],
  [/^llanta_delantera/, 227], [/^llanta_trasera/, 77], [/^retrovisor/, 205],
  [/^(puerta|cristal)_delanter/, 182], [/^(puerta|cristal)_traser/, 118], [/^estribo/, 150],
  [/^(capo|parabrisas)/, 235], [/^(maletero|luna_trasera)/, 45], [/^techo/, 150],
]
function posicionBase(d: DanoFicha): [number, number] {
  const p = (d.pieza ?? '').toLowerCase()
  const izq = /izquierd/.test(p), der = /derech/.test(p)
  const xp = X_PIEZA.find(([r]) => r.test(p))?.[1]
  if (/^(capo|parabrisas|techo|maletero|luna_trasera)/.test(p)) return [xp!, 80]   // piezas de arriba
  if (/^parachoques_delantero|^rejilla/.test(p) || (d.lado === 'delante' && xp == null)) return [300, izq ? 40 : der ? 120 : 80]
  if (/^parachoques_trasero/.test(p) || (d.lado === 'detras' && xp == null)) return [0, izq ? 40 : der ? 120 : 80]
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

export function Coche({ danos }: { danos: DanoFicha[] }) {
  const pos = posiciones(danos)
  return (
    <svg className="coche" viewBox="-24 -24 348 208" role="img" aria-label={t('ficha')}>
      {[[55, -2], [205, -2], [55, 148], [205, 148]].map(([x, y]) =>
        <rect key={`${x}${y}`} x={x} y={y} width="45" height="14" rx="3" fill="#35363a" />)}
      <rect x="0" y="8" width="300" height="144" rx="40" fill="#f2f2f2" stroke="#999" strokeWidth="2" />
      <rect x="90" y="35" width="120" height="90" rx="18" fill="none" stroke="#999" strokeWidth="2" />
      <text x="150" y="178" fontSize="11" fill="#8a8a8a" textAnchor="middle">{t('delante')} →</text>
      {danos.map((d, i) => {
        const [x, y] = pos[i]
        const color = d.marca ? COLOR_MARCA[d.marca] : '#e03c31'
        return <g key={d.id}><circle cx={x} cy={y} r={d.marca === 'nuevo' ? 16 : 14} fill={color} stroke="#fff" strokeWidth="3" />
          <text x={x} y={y + 5} fontSize="14" fontWeight="800" fill="#fff" textAnchor="middle">{d.id}</text></g>
      })}
    </svg>
  )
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
    <ul className="danos">{danos.map(d => (
      <li key={d.id}>
        <span className="num" style={d.marca ? { background: COLOR_MARCA[d.marca], boxShadow: 'none' } : undefined}>{d.id}</span>
        {(d.miniatura || d.frame) && <img className="mini" src={d.miniatura ?? '/' + d.frame} alt="" onError={e => (e.currentTarget.style.display = 'none')} />}
        <span className="dano-txt">{d.marca && d.marca !== 'ya' && <b className={'marca ' + d.marca}>{t(d.marca === 'nuevo' ? 'marcaNuevo' : 'marcaAgravado')}</b>}{d.descripcion}
          {d.gravedad && <small className={'grav ' + d.gravedad}>{t(d.gravedad)}</small>}
          {d.confianza != null && d.confianza < 1 && <small className="ayuda"> · {Math.round(d.confianza * 100)}%</small>}
        </span>
        {onBorrar && <button className="x" onClick={() => onBorrar(d.id)} aria-label="✕">✕</button>}
      </li>))}
    </ul>
  )
}

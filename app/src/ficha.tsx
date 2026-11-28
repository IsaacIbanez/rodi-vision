// Ficha de entrada del taller (N5): silueta del coche desde arriba con los daños numerados,
// como el slide 9 de Rodi. Las fotos de cada daño se sacan en el móvil del propio vídeo
// (fotograma en `timestamp_s`), sin pedir nada más al backend.
import type { Dano } from './types'
import { t } from './i18n'

export type DanoFicha = Pick<Dano, 'id' | 'lado' | 'descripcion'> & Partial<Dano> & { miniatura?: string }

// Coordenadas en un coche de 300×144 con el frontal a la DERECHA (x=300).
function posicion(d: DanoFicha, i: number): [number, number] {
  const p = (d.pieza ?? '').toLowerCase()
  const delante = /delanter|capo|faro|frontal|parabrisas/.test(p)
  const detras = /traser|maletero|piloto|portón|porton/.test(p)
  const izq = /izquierd/.test(p), der = /derech/.test(p)
  const x = delante ? 225 : detras ? 75 : 150
  const y = izq ? 30 : der ? 130 : 80
  const desv = (i % 3) * 16 - 16   // separa daños en el mismo sitio
  switch (d.lado) {
    case 'delante': return [292, (izq || der ? y : 80) + desv]
    case 'detras': return [8, (izq || der ? y : 80) + desv]
    case 'izquierda': return [x + desv, 8]
    case 'derecha': return [x + desv, 152]
    default: return [150 + desv, 80]
  }
}

export function Coche({ danos }: { danos: DanoFicha[] }) {
  const cuenta: Record<string, number> = {}
  return (
    <svg className="coche" viewBox="-20 -20 340 200" role="img" aria-label={t('ficha')}>
      {[[55, -2], [205, -2], [55, 148], [205, 148]].map(([x, y]) =>
        <rect key={`${x}${y}`} x={x} y={y} width="45" height="14" rx="3" fill="#35363a" />)}
      <rect x="0" y="8" width="300" height="144" rx="40" fill="#f2f2f2" stroke="#999" strokeWidth="2" />
      <rect x="90" y="35" width="120" height="90" rx="18" fill="none" stroke="#999" strokeWidth="2" />
      <text x="316" y="84" fontSize="12" fill="#8a8a8a" transform="rotate(90 316 84)" textAnchor="middle">{t('delante')}</text>
      {danos.map(d => {
        const k = `${d.lado}`; const i = (cuenta[k] = (cuenta[k] ?? -1) + 1)
        const [x, y] = posicion(d, i)
        return <g key={d.id}><circle cx={x} cy={y} r="14" fill="#e03c31" stroke="#fff" strokeWidth="3" />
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
        <span className="num">{d.id}</span>
        {d.miniatura && <img className="mini" src={d.miniatura} alt="" />}
        <span className="dano-txt">{d.descripcion}
          {d.gravedad && <small className={'grav ' + d.gravedad}>{t(d.gravedad)}</small>}
          {d.confianza != null && d.confianza < 1 && <small className="ayuda"> · {Math.round(d.confianza * 100)}%</small>}
        </span>
        {onBorrar && <button className="x" onClick={() => onBorrar(d.id)} aria-label="✕">✕</button>}
      </li>))}
    </ul>
  )
}

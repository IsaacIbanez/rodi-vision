// Result screen pieces of the "Tarjeta" visual language (docs/DISENO.md): the car seen from above with each tyre
// in its state colour, one card per tyre sitting in the same corner as the wheel, and the progress dots used over
// the camera. Presentation only: the numbers and the states come from whoever uses them (reglas.ts decides).
import type { ReactNode } from 'react'
import type { Estado as TEstado, Posicion, Zona } from '../types'
import { POSICIONES } from '../types'
import { Icono } from './Icono'
import { Estado, Zonas, mmTexto } from './Semaforo'

const RUEDA: Record<Posicion, [number, number]> = { DI: [4, 30], DD: [74, 30], TI: [4, 128], TD: [74, 128] }

/** Car from above: thin outline, white body, each tyre filled with its state colour and a mark on the worst one. */
export function Planta({ estados, peor, etiqueta }: { estados: Record<Posicion, TEstado | null>; peor?: Posicion; etiqueta: string }) {
  const marca = peor && RUEDA[peor]
  return (
    <svg role="img" aria-label={etiqueta} viewBox="0 0 96 198">
      <rect className="rv-planta-chapa" x="16" y="6" width="64" height="186" rx="26" />
      <path className="rv-planta-luna" d="M25 62q23-11 46 0l-4 24q-19-6-38 0z" />
      <path className="rv-planta-luna" d="M29 136q19 6 38 0l4 22q-23 9-46 0z" />
      {POSICIONES.map(p => <rect key={p} className="rv-planta-rueda" data-estado={estados[p] ?? undefined}
        x={RUEDA[p][0]} y={RUEDA[p][1]} width="18" height="42" rx="7" />)}
      {marca && <path className={'rv-planta-marca' + (estados[peor!] === 'ilegal' ? '' : ' tinta')}
        d={`M${marca[0] + 5} ${marca[1] + 15}l8 12M${marca[0] + 13} ${marca[1] + 15}l-8 12`} />}
    </svg>
  )
}

/** One tyre card in its corner: name, the mm figure, the state pill and the three zones (mirrored on the right
 *  side so the outer edge always points outwards). `peor` = solid card in its state colour. */
export function Esquina({ pos, nombre, mm, estado, zonas, peor, pendiente, onTocar }: {
  pos: Posicion
  nombre: string
  mm: number | null
  estado: TEstado | null
  zonas?: Record<Zona, number | null>
  peor?: boolean
  pendiente?: ReactNode          // shown instead of the figure while it is being measured / when it is missing
  onTocar: () => void
}) {
  const derecha = pos === 'DD' || pos === 'TD'
  return (
    <button className={'rv-esquina' + (peor ? ' peor' : '')} data-estado={estado ?? undefined}
      style={{ gridColumn: derecha ? 3 : 1, gridRow: pos === 'DI' || pos === 'DD' ? 1 : 2 }} onClick={onTocar}>
      <span className="rv-esquina-nombre">{nombre}</span>
      {mm != null ? <span className="rv-esquina-mm">{mmTexto(mm)}<small>mm</small></span> : pendiente}
      {estado && <Estado estado={estado} />}
      {zonas && <Zonas mm={zonas} compacta lado={derecha ? 'derecha' : 'izquierda'} />}
    </button>
  )
}

/** Progress dots over the camera: done = white with a check, current = yellow with a dot, pending = empty ring. */
export function Puntos({ total, actual, etiqueta }: { total: number; actual: number; etiqueta: string }) {
  return (
    <div className="rv-puntos" role="img" aria-label={etiqueta}>
      {Array.from({ length: total }, (_, i) =>
        <span key={i} className={'rv-punto' + (i < actual ? ' hecho' : i === actual ? ' actual' : '')}>
          {i < actual && <Icono n="check" />}
        </span>)}
    </div>
  )
}

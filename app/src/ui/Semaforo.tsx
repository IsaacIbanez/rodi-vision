// Semáforo de Rodi (< 1,6 ilegal · 1,6–3 cambiar · 3–4 planificar · > 4 correcto): siempre color + palabra + icono.
// Los colores salen de los tokens (ui/tokens.css) por `data-estado`, no de reglas.ts.
import type { Estado as TEstado, Zona } from '../types'
import { ZONAS } from '../types'
import { estadoPorMm } from '../reglas'
import { t, textoEstado } from '../i18n'
import { Icono, type NombreIcono } from './Icono'

export const ICONO_ESTADO: Record<TEstado, NombreIcono> = {
  ilegal: 'prohibido', cambiar: 'alerta', planificar: 'calendario', correcto: 'check',
}
/** mm con coma decimal y un decimal: 4,1 */
export const mmTexto = (mm: number) => mm.toFixed(1).replace('.', ',')

/** Píldora de estado para tarjetas y listas. Con `mm` añade «· 4,1 mm». */
export function Estado({ estado, mm }: { estado: TEstado; mm?: number | null }) {
  return (
    <span className="rv-estado" data-estado={estado}>
      <Icono n={ICONO_ESTADO[estado]} t="s" />{textoEstado(estado)}{mm != null && ` · ${mmTexto(mm)} mm`}
    </span>
  )
}

/** Bloque grande con la cifra. Uno por pantalla. `mm` = mínimo de las tres zonas. */
export function Semaforo({ mm, nota }: { mm: number; nota?: string }) {
  const e = estadoPorMm(mm)
  if (!e) return null
  return (
    <div className="rv-semaforo" data-estado={e}>
      <span className="rv-semaforo-mm">{mmTexto(mm)}<small>mm</small></span>
      <span className="rv-semaforo-txt"><Icono n={ICONO_ESTADO[e]} t="l" />{textoEstado(e)}</span>
      {nota && <p className="rv-semaforo-nota">{nota}</p>}
    </div>
  )
}

/** Dónde cae la medida entre 0 y 8 mm, con los umbrales de Rodi rotulados. */
export function Escala({ mm }: { mm: number }) {
  const pct = Math.max(0, Math.min(100, (mm / 8) * 100))
  return (
    <div className="rv-escala" role="img" aria-label={`${mmTexto(mm)} mm · 1,6 / 3 / 4 / 8 mm`}>
      <div className="rv-escala-barra"><i /><i /><i /><i /></div>
      <span className="rv-escala-marca" style={{ left: pct + '%' }} />
      <span className="rv-escala-num" style={{ left: '20%' }}>1,6</span>
      <span className="rv-escala-num" style={{ left: '37.5%' }}>3</span>
      <span className="rv-escala-num" style={{ left: '50%' }}>4</span>
      <span className="rv-escala-num" style={{ right: 0, transform: 'none' }}>8 mm</span>
    </div>
  )
}

/** Las tres zonas (interior · centro · exterior) con su surco en sección. Enmarca la peor si la
 *  diferencia con la mejor supera 1,5 mm (desgaste irregular). */
export function Zonas({ mm, compacta, lado }: { mm: Record<Zona, number | null>; compacta?: boolean; lado?: 'izquierda' | 'derecha' }) {
  const v = ZONAS.map(z => mm[z]).filter((x): x is number => x != null)
  const min = Math.min(...v), max = Math.max(...v)
  // `lado`: the zones in the order they sit on the car seen from above (outside edge towards the outside).
  const orden: Zona[] = lado === 'izquierda' ? ['exterior', 'centro', 'interior'] : lado === 'derecha' ? ['interior', 'centro', 'exterior'] : ZONAS
  return (
    <div className={'rv-zonas' + (compacta ? ' compacta' : '')}>
      {orden.map(z => {
        const x = mm[z]
        const peor = x != null && v.length > 1 && x === min && max - min > 1.5
        return (
          <div key={z} className={'rv-zona' + (peor ? ' peor' : '')} data-estado={estadoPorMm(x) ?? undefined}>
            <div className="rv-surco">{x != null && <i style={{ height: Math.round((Math.min(x, 8) / 8) * 100) + '%' }} />}</div>
            <b>{x != null ? mmTexto(x) : '–'}</b>
            <span title={t(z)}>{compacta ? t(z).slice(0, 3) : t(z)}</span>
          </div>
        )
      })}
    </div>
  )
}

// Piezas de estructura de pantalla del sistema de diseño (docs/DISENO.md): cabecera, pasos, avisos y
// barra de acción. Son solo presentación: los textos y los manejadores los pone quien las usa.
import type { ReactNode } from 'react'
import type { Estado } from '../types'
import { Icono, type NombreIcono } from './Icono'

/** Cabecera (D-019): la marca vuelve al inicio; cronómetro con objetivo; reiniciar; configuración. */
export function Cabecera({ seg, objetivoSeg = 180, mock, textos, onInicio, onReiniciar, onAjustes }: {
  seg: number
  objetivoSeg?: number
  mock?: boolean
  textos: { inicio: string; reiniciar: string; ajustes: string }
  onInicio: () => void
  onReiniciar: () => void
  onAjustes?: () => void
}) {
  const mmss = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
  return (
    <header className="rv-cabecera">
      <button className="rv-marca" aria-label={textos.inicio} onClick={onInicio}><b>RODI</b> VISION</button>
      {mock && <span className="rv-chip peor">MOCK</span>}
      <span className={'rv-crono' + (seg > objetivoSeg ? ' tarde' : '')}>
        <Icono n="crono" t="s" />{mmss(seg)}<small>/ {mmss(objetivoSeg)}</small>
      </span>
      <span className="rv-cabecera-acciones">
        <button className="rv-icono-boton" aria-label={textos.reiniciar} onClick={onReiniciar}><Icono n="reiniciar" /></button>
        {onAjustes && <button className="rv-icono-boton" aria-label={textos.ajustes} onClick={onAjustes}><Icono n="ajustes" /></button>}
      </span>
    </header>
  )
}

export type FasePaso = 'pendiente' | 'actual' | 'hecho' | 'procesando'

/** Los pasos de la recepción. `semaforo` tiñe la barra de un neumático ya medido; `procesando` = la foto
 *  está hecha y el portátil sigue calculando (D-017). Informa, no se toca. */
export function Pasos({ pasos, etiqueta }: {
  pasos: { nombre: string; fase: FasePaso; semaforo?: Estado | null }[]
  etiqueta: string
}) {
  return (
    <nav className="rv-pasos" aria-label={etiqueta} style={{ gridTemplateColumns: `repeat(${pasos.length}, 1fr)` }}>
      {pasos.map(p => (
        <span key={p.nombre} className={'rv-paso' + (p.fase === 'pendiente' ? '' : ' ' + p.fase)}
          data-estado={p.fase === 'hecho' && p.semaforo ? p.semaforo : undefined}
          aria-current={p.fase === 'actual' ? 'step' : undefined}>{p.nombre}</span>
      ))}
    </nav>
  )
}

/** Aviso en el sitio donde ha pasado. Sin `tipo`: la foto no vale (naranja). Enseña uno, el primero. */
export function Aviso({ tipo, grande, icono, children }: {
  tipo?: 'error' | 'ok' | 'info'
  grande?: boolean
  icono?: NombreIcono
  children: ReactNode
}) {
  const porDefecto: NombreIcono = tipo === 'ok' ? 'check' : tipo === 'info' ? 'info' : 'alerta'
  return (
    <div className={'rv-aviso' + (tipo ? ' ' + tipo : '') + (grande ? ' grande' : '')} role={tipo === 'error' ? 'alert' : undefined}>
      <Icono n={icono ?? porDefecto} t={grande ? 'l' : undefined} />
      <div className="rv-aviso-cuerpo">{children}</div>
    </div>
  )
}

/** «El portátil está calculando»: giro + texto. */
export function Procesando({ children }: { children: ReactNode }) {
  return <span className="rv-procesando">{children}</span>
}

/** Barra fija inferior con la acción principal de la pantalla (una sola `principal`). */
export function Barra({ children }: { children: ReactNode }) {
  return <div className="rv-barra">{children}</div>
}

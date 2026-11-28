// Semáforo de Rodi (D-005 / brief app). Se usa en la UI y en el mock del N4.
// La versión "oficial" de las reglas vivirá en nivel4/api.py.
import type { Estado, Profundidad } from './types'

export function estadoPorMm(mm: number | null | undefined): Estado | null {
  if (mm == null || Number.isNaN(mm)) return null
  if (mm < 1.6) return 'ilegal'
  if (mm < 3) return 'cambiar'
  if (mm <= 4) return 'planificar'
  return 'correcto'
}

export function minMm(p?: Profundidad): number | null {
  if (!p) return null
  const v = Object.values(p.profundidad_mm).filter((x): x is number => x != null)
  return v.length ? Math.min(...v) : null
}

export const COLOR: Record<Estado, string> = {
  ilegal: '#7a0019', cambiar: '#d62828', planificar: '#f4a300', correcto: '#2a9d4b',
}
export const TEXTO_ESTADO: Record<Estado, string> = {
  ilegal: 'Ilegal', cambiar: 'Cambiar', planificar: 'Planificar cambio', correcto: 'Correcto',
}

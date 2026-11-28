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

// Colores del semáforo de la presentación de Rodi (slide 8).
export const COLOR: Record<Estado, string> = {
  ilegal: '#e03c31', cambiar: '#ff7a30', planificar: '#f6d100', correcto: '#3daa5c',
}
export const COLOR_TEXTO: Record<Estado, string> = {
  ilegal: '#fff', cambiar: '#35363a', planificar: '#35363a', correcto: '#fff',
}
export const TEXTO_ESTADO: Record<Estado, string> = {
  ilegal: 'Ilegal', cambiar: 'Cambiar', planificar: 'Planificar', correcto: 'Correcto',
}

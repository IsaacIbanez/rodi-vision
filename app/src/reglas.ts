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

// Colores del semáforo de Rodi (slide 8), con el rojo y el verde oscurecidos para cumplir contraste AA
// con texto blanco. Son los mismos valores que los tokens de ui/tokens.css (docs/DISENO.md).
export const COLOR: Record<Estado, string> = {
  ilegal: '#c8281e', cambiar: '#f26a1b', planificar: '#f6d100', correcto: '#197a3e',
}
export const COLOR_TEXTO: Record<Estado, string> = {
  ilegal: '#fff', cambiar: '#1f2023', planificar: '#1f2023', correcto: '#fff',
}
export const TEXTO_ESTADO: Record<Estado, string> = {
  ilegal: 'Ilegal', cambiar: 'Cambiar', planificar: 'Planificar', correcto: 'Correcto',
}

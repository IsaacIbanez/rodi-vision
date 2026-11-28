// Presupuesto ORIENTATIVO para el cliente, a partir de las recomendaciones del N4.
// Precios de referencia aproximados (gama media, IVA incluido); el taller los ajusta.
import type { Informe, Posicion } from './types'

export interface LineaPresupuesto { concepto: string; cantidad: number; min: number; max: number }

// € por neumático según el diámetro de llanta (gama media)
function precioNeumatico(llanta?: number | null): [number, number] {
  if (!llanta || llanta <= 15) return [55, 90]
  if (llanta === 16) return [70, 115]
  if (llanta === 17) return [85, 140]
  if (llanta === 18) return [100, 170]
  return [130, 220]
}
const MONTAJE: [number, number] = [12, 18]      // montaje + equilibrado + válvula, por rueda
const ALINEACION: [number, number] = [40, 60]

export function presupuesto(inf: Informe, llantas: Partial<Record<Posicion, number | null>>, textos: {
  neumatico: (pos: string) => string; montaje: string; alineacion: string
}): LineaPresupuesto[] {
  const cambiar = new Set<Posicion>()
  for (const r of inf.recomendaciones) {
    if (r.codigo === 'cambiar_eje_delantero') { cambiar.add('DI'); cambiar.add('DD') }
    if (r.codigo === 'cambiar_eje_trasero') { cambiar.add('TI'); cambiar.add('TD') }
    const m = r.codigo.match(/^cambiar_edad_(DI|DD|TI|TD)$/)
    if (m) cambiar.add(m[1] as Posicion)
  }
  const lineas: LineaPresupuesto[] = []
  // Agrupa por tamaño de llanta para que la línea sea legible ("2 × neumático 16"")
  const grupos = new Map<number | null, number>()
  for (const p of cambiar) { const l = llantas[p] ?? null; grupos.set(l, (grupos.get(l) ?? 0) + 1) }
  for (const [llanta, n] of grupos) {
    const [a, b] = precioNeumatico(llanta)
    lineas.push({ concepto: textos.neumatico(llanta ? `${llanta}"` : ''), cantidad: n, min: a, max: b })
  }
  if (cambiar.size) lineas.push({ concepto: textos.montaje, cantidad: cambiar.size, min: MONTAJE[0], max: MONTAJE[1] })
  if (inf.recomendaciones.some(r => /alineacion|diferencia_eje/.test(r.codigo)))
    lineas.push({ concepto: textos.alineacion, cantidad: 1, min: ALINEACION[0], max: ALINEACION[1] })
  return lineas
}

export const total = (l: LineaPresupuesto[]) =>
  l.reduce(([a, b], x) => [a + x.min * x.cantidad, b + x.max * x.cantidad], [0, 0])

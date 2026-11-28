// Plan B de la demo (T-019): si falla la red o la IA, la app enseña un recorrido ya calculado con
// respuestas REALES del backend grabadas antes (grabado.ts). Se activa con ?demo=1 en la URL
// (o localStorage 'rodi-demo' = '1'; ?demo=0 lo apaga). Mismas firmas que api.ts para enchufarlo con
// una línea por función:  if (demo.ACTIVO) return demo.leerFlanco()
import type { DatosNeumatico, Informe, Posicion, Profundidad, RespuestaN5, Vehiculo } from '../types'
import { GRABADO } from './grabado'

const CLAVE = 'rodi-demo'

function leerActivo(): boolean {
  if (typeof window === 'undefined') return false
  const p = new URLSearchParams(window.location.search).get('demo')
  if (p === '1') localStorage.setItem(CLAVE, '1')
  if (p === '0') localStorage.removeItem(CLAVE)
  return localStorage.getItem(CLAVE) === '1'
}

/** true si la app está en modo demo sin red. */
export const ACTIVO = leerActivo()

const espera = (ms: number) => new Promise(r => setTimeout(r, ms))
let flancos = 0

/** N2: devuelve, por turnos, las lecturas reales grabadas de 4 flancos (local y local+barato). */
export async function leerFlanco(): Promise<DatosNeumatico> {
  const g = GRABADO.flancos as unknown as DatosNeumatico[]
  const d = g[flancos++ % g.length]
  await espera(Math.min(2500, (d.tiempo_s ?? 2) * 100))  // ritmo creíble sin hacer esperar en la demo
  return structuredClone(d)
}

/** N3: profundidad por zona de la posición pedida. */
export async function medir(_imagenes: File[], posicion: Posicion): Promise<Profundidad> {
  await espera(1200)
  const p = (GRABADO.profundidad as unknown as Record<Posicion, Profundidad>)[posicion]
  return structuredClone(p)
}

/** N4: informe real grabado (mismo vehículo de ejemplo), en el idioma pedido. */
export async function informe(v: Vehiculo): Promise<Informe> {
  await espera(600)
  const inf = GRABADO.informe as unknown as Record<'ca' | 'es', Informe>
  return structuredClone(inf[v.idioma === 'ca' ? 'ca' : 'es'])
}

/** N5: detección real grabada de un vídeo 360° de Rodi. */
export async function detectarDanos(): Promise<RespuestaN5> {
  await espera(2500)
  return structuredClone(GRABADO.n5 as unknown as RespuestaN5)
}

/** De dónde salen los datos grabados (para enseñarlo si preguntan). */
export const FUENTES = GRABADO.fuentes

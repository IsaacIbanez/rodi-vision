// Fichas de entrada guardadas en el navegador (sin base de datos) y comparación entrada/salida.
// La comparación usa /api/n5/comparar (nivel5.api.comparar) si existe; si no, una versión local
// con la misma regla: misma pieza (o aleta/puerta vecinas del mismo lado) y tipo compatible.
import type { DanoFicha } from './ficha'

const CLAVE = 'rodi-fichas'
const MAX_FICHAS = 20

export interface FichaEntrada { matricula: string; fecha: string; danos: DanoFicha[]; firma?: string }

export const normalizarMatricula = (m: string) => m.toUpperCase().replace(/[^0-9A-Z]/g, '')

function todas(): Record<string, FichaEntrada> {
  try { return JSON.parse(localStorage.getItem(CLAVE) || '{}') } catch { return {} }
}

export function guardarFicha(f: FichaEntrada) {
  const m = normalizarMatricula(f.matricula)
  if (!m) return
  const t = todas(); t[m] = { ...f, matricula: m }
  const orden = Object.values(t).sort((a, b) => b.fecha.localeCompare(a.fecha)).slice(0, MAX_FICHAS)
  const guardar = (lista: FichaEntrada[]) => localStorage.setItem(CLAVE, JSON.stringify(Object.fromEntries(lista.map(x => [x.matricula, x]))))
  try { guardar(orden) } catch {
    // Sin espacio: se guardan sin fotos
    guardar(orden.map(x => ({ ...x, danos: x.danos.map(({ miniatura: _, ...d }) => d) })))
  }
}

export const leerFicha = (m: string): FichaEntrada | undefined => todas()[normalizarMatricula(m)]
export const listarFichas = (): FichaEntrada[] => Object.values(todas()).sort((a, b) => b.fecha.localeCompare(a.fecha))

// ---------------------------------------------------------------- comparación
export type Marca = 'nuevo' | 'agravado' | 'ya'
export interface Comparacion { nuevos: DanoFicha[]; agravados: (DanoFicha & { gravedad_antes?: string })[]; ya_estaban: DanoFicha[]; avisos: string[] }

const GRAV: Record<string, number> = { leve: 1, media: 2, grave: 3 }
const lateral = (p: string) => /izquierd/.test(p) ? 'i' : /derech/.test(p) ? 'd' : ''
const raiz = (p: string) => p.replace(/_(izquierd|derech)[ao]$/, '').split('_')[0]

function mismoDano(a: DanoFicha, b: DanoFicha): boolean {
  const pa = a.pieza ?? 'otro', pb = b.pieza ?? 'otro'
  if (pa === 'otro' || pb === 'otro' || pa === 'otra' || pb === 'otra')
    // Daños añadidos a mano: mismo lado y descripción parecida
    return a.lado === b.lado && a.descripcion.trim().toLowerCase() === b.descripcion.trim().toLowerCase()
  if (pa !== pb && !(['aleta', 'puerta'].includes(raiz(pa)) && ['aleta', 'puerta'].includes(raiz(pb)) && lateral(pa) === lateral(pb)))
    return false
  return a.tipo === b.tipo || a.tipo === 'otro' || b.tipo === 'otro' || !a.tipo || !b.tipo
}

export function compararLocal(antes: DanoFicha[], despues: DanoFicha[]): Comparacion {
  const libres = [...antes]
  const r: Comparacion = { nuevos: [], agravados: [], ya_estaban: [], avisos: [] }
  for (const d of despues) {
    const par = libres.find(x => mismoDano(x, d))
    if (!par) { r.nuevos.push(d); continue }
    libres.splice(libres.indexOf(par), 1)
    if ((GRAV[d.gravedad ?? ''] ?? 0) > (GRAV[par.gravedad ?? ''] ?? 0)) r.agravados.push({ ...d, gravedad_antes: par.gravedad })
    else r.ya_estaban.push(d)
  }
  return r
}

/** Daños de la salida con su marca, numerados de nuevo (nuevos primero). */
export function marcar(c: Comparacion): (DanoFicha & { marca: Marca })[] {
  return [
    ...c.nuevos.map(d => ({ ...d, marca: 'nuevo' as const })),
    ...c.agravados.map(d => ({ ...d, marca: 'agravado' as const })),
    ...c.ya_estaban.map(d => ({ ...d, marca: 'ya' as const })),
  ].map((d, i) => ({ ...d, id: i + 1 }))
}

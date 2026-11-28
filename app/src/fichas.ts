// Entry sheets stored in the browser (no database) and entry/exit comparison.
// The comparison uses /api/n5/comparar (nivel5.api.comparar) when available; otherwise a local version
// with the same rule: same part (or neighbouring wing/door on the same side) and compatible type.
import type { DanoFicha } from './ficha'

const CLAVE = 'rodi-fichas'
const MAX_FICHAS = 20

export interface FichaEntrada { matricula: string; fecha: string; danos: DanoFicha[] }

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
    // Out of space: store without photos
    guardar(orden.map(x => ({ ...x, danos: x.danos.map(({ miniatura: _, ...d }) => d) })))
  }
}

export const leerFicha = (m: string): FichaEntrada | undefined => todas()[normalizarMatricula(m)]
export const listarFichas = (): FichaEntrada[] => Object.values(todas()).sort((a, b) => b.fecha.localeCompare(a.fecha))

// ---------------------------------------------------------------- comparison
export type Marca = 'nuevo' | 'agravado' | 'ya'
export interface Comparacion { nuevos: DanoFicha[]; agravados: (DanoFicha & { gravedad_antes?: string })[]; ya_estaban: DanoFicha[]; avisos: string[] }

const GRAV: Record<string, number> = { leve: 1, media: 2, grave: 3 }
const lateral = (p: string) => /izquierd/.test(p) ? 'i' : /derech/.test(p) ? 'd' : ''
const raiz = (p: string) => p.replace(/_(izquierd|derech)[ao]$/, '').split('_')[0]

// Same synonyms as nivel5/postproceso.canonical (T-108): an entry sheet saved before the renaming still pairs.
const SINONIMOS: [string, string][] = [['paragolpes', 'parachoques'], ['guardabarros', 'aleta'], ['espejo', 'retrovisor'],
  ['luna_delantera', 'parabrisas'], ['porton', 'maletero'], ['ventanilla', 'cristal'], ['rueda', 'llanta'],
  ['talonera', 'estribo'], ['tapa_maletero', 'maletero']]
export const piezaCanonica = (p?: string) =>
  SINONIMOS.reduce((x, [a, b]) => x.split(a).join(b), (p ?? 'otro').trim().toLowerCase().replace(/\s+/g, '_'))

function mismoDano(a: DanoFicha, b: DanoFicha): boolean {
  const pa = piezaCanonica(a.pieza), pb = piezaCanonica(b.pieza)
  if (pa === 'otro' || pb === 'otro' || pa === 'otra' || pb === 'otra')
    // Damages added by hand: same side and similar description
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

/** Exit damages with their mark, renumbered (new ones first). */
export function marcar(c: Comparacion): (DanoFicha & { marca: Marca })[] {
  return [
    ...c.nuevos.map(d => ({ ...d, marca: 'nuevo' as const })),
    ...c.agravados.map(d => ({ ...d, marca: 'agravado' as const })),
    ...c.ya_estaban.map(d => ({ ...d, marca: 'ya' as const })),
  ].map((d, i) => ({ ...d, id: i + 1 }))
}

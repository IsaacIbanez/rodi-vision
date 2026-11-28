// Único punto de acceso al backend (docs/CONTRATOS.md → "Backend").
// VITE_MOCK=1 → respuestas simuladas con los JSON de ejemplo del contrato.
// Sin VITE_API_URL usa rutas relativas (/api/...): en dev las pasa el proxy de Vite al backend :8000,
// y servida por el backend (app/dist) van al mismo origen.
// Campos multipart (CONTRATOS): n2 `imagen`, n3 `imagenes[]` (1-3) + `posicion`, n5 `video`.
import type { DatosNeumatico, Dano, Informe, Posicion, Profundidad, Vehiculo } from './types'
import { estadoPorMm, minMm } from './reglas'

const BASE = import.meta.env.VITE_API_URL ?? ''
export const MOCK = import.meta.env.VITE_MOCK === '1'

const espera = (ms: number) => new Promise(r => setTimeout(r, ms))

// Tiempo máximo por petición: si el backend no contesta, la app sigue (entrada manual).
const TIEMPO = { json: 30_000, foto: 90_000, video: 240_000 }

async function enviar<T>(ruta: string, init: RequestInit, ms: number): Promise<T> {
  let r: Response
  try { r = await fetch(BASE + ruta, { ...init, method: 'POST', signal: AbortSignal.timeout(ms) }) }
  catch (e) { throw new Error((e as Error).name === 'TimeoutError' ? 'timeout' : 'red') }
  if (r.status === 413) throw new Error('grande')
  if (!r.ok) throw new Error(`http ${r.status}`)
  return r.json()
}
const postJson = <T>(ruta: string, body: unknown) =>
  enviar<T>(ruta, { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }, TIEMPO.json)
const postForm = <T>(ruta: string, fd: FormData, ms = TIEMPO.foto) => enviar<T>(ruta, { body: fd }, ms)

/** El túnel gratuito de Cloudflare corta las peticiones de más de 100 MB. */
export const MAX_VIDEO_MB = 90

// ---------- mock ----------
const DATOS_EJEMPLO: DatosNeumatico = {
  ancho_mm: 205, perfil_pct: 55, construccion: 'R', llanta_pulgadas: 16,
  indice_carga: 91, carga_kg: 615, codigo_velocidad: 'V', velocidad_kmh: 240,
  dot: { semana: 34, anyo: 2023, edad_anyos: 3 },
  texto_leido: '205/55 R16 91V DOT 3423', confianza: 0.93, origen: 'auto', avisos: [],
}
const MM_EJEMPLO: Record<Posicion, [number, number, number]> = {
  DI: [4.6, 4.9, 4.7], DD: [4.4, 4.8, 4.5], TI: [2.1, 3.4, 3.2], TD: [2.6, 3.5, 3.3],
}

function mockInterpretar(texto: string): DatosNeumatico {
  const m = texto.toUpperCase().match(/(\d{3})\s*\/\s*(\d{2})\s*Z?(R|D|B)?\s*(\d{2})\s*(\d{2,3})?\s*([A-Z])?/)
  const dot = texto.match(/DOT.*?(\d{2})(\d{2})\b/i)
  if (!m) return { ...DATOS_EJEMPLO, ancho_mm: null, perfil_pct: null, llanta_pulgadas: null, indice_carga: null,
    codigo_velocidad: null, construccion: null, dot: null, texto_leido: texto, confianza: 0.1, origen: 'manual',
    avisos: ['No entiendo la medida: escríbela como 205/55 R16 91V'] }
  const anyo = dot ? 2000 + +dot[2] : null
  return {
    ancho_mm: +m[1], perfil_pct: +m[2], construccion: m[3] ?? 'R', llanta_pulgadas: +m[4],
    indice_carga: m[5] ? +m[5] : null, codigo_velocidad: m[6] ?? null,
    dot: dot ? { semana: +dot[1], anyo, edad_anyos: anyo ? new Date().getFullYear() - anyo : null } : null,
    texto_leido: texto, confianza: 0.9, origen: 'manual', avisos: [],
  }
}

function mockInforme(v: Vehiculo): Informe {
  const inf: Informe = { neumaticos: {}, recomendaciones: [], resumen_cliente: '' }
  for (const [pos, n] of Object.entries(v.neumaticos) as [Posicion, Vehiculo['neumaticos'][Posicion]][]) {
    const mm = minMm(n?.profundidad)
    const edad = n?.datos?.dot?.edad_anyos ?? null
    const avisos: string[] = []
    if (edad != null && edad > 10) avisos.push('Más de 10 años: cambiar')
    else if (edad != null && edad > 5) avisos.push('Más de 5 años: revisar')
    inf.neumaticos[pos] = { min_mm: mm, estado: estadoPorMm(mm), edad_anyos: edad, avisos }
  }
  const malos = Object.entries(inf.neumaticos).filter(([, n]) => n?.estado === 'cambiar' || n?.estado === 'ilegal').map(([p]) => p)
  const tras = malos.filter(p => p.startsWith('T')).length, del = malos.filter(p => p.startsWith('D')).length
  if (tras) inf.recomendaciones.push({ prioridad: 'alta', codigo: 'cambiar_eje_trasero', texto: 'Cambiar los dos neumáticos traseros' })
  if (del) inf.recomendaciones.push({ prioridad: 'alta', codigo: 'cambiar_eje_delantero', texto: 'Cambiar los dos neumáticos delanteros' })
  const medidos = Object.values(inf.neumaticos).filter(n => n?.min_mm != null).length
  if (!malos.length && medidos === 4) inf.recomendaciones.push({ prioridad: 'baja', codigo: 'ok', texto: 'Neumáticos en buen estado. Próxima revisión en 10.000 km' })
  inf.resumen_cliente = `Hemos revisado ${medidos} de sus 4 neumáticos. ` + (malos.length
    ? `${malos.length} tienen poco dibujo y conviene cambiarlos pronto por seguridad.`
    : medidos ? 'Están en buen estado.' : '')
  return inf
}

// ---------- API pública ----------
// Sin conexión: el N1 y el N4 tienen un respaldo local (simplificado) para no bloquear la recepción.
const sinRed = (e: unknown) => ['red', 'timeout'].includes((e as Error)?.message)

export async function interpretar(texto: string): Promise<DatosNeumatico> {
  if (MOCK) { await espera(300); return mockInterpretar(texto) }
  try { return await postJson('/api/n1', { texto }) }
  catch (e) { if (!sinRed(e)) throw e; const r = mockInterpretar(texto); return { ...r, avisos: [...r.avisos, 'Validado sin conexión'] } }
}

export type MotorN2 = 'local' | 'barato' | 'auto'
export const motorN2 = (): MotorN2 => (localStorage.getItem('rodi-motorN2') as MotorN2) || 'auto'
export const setMotorN2 = (m: MotorN2) => localStorage.setItem('rodi-motorN2', m)

export async function leerFlanco(imagen: File): Promise<DatosNeumatico> {
  if (MOCK) { await espera(1200); return { ...DATOS_EJEMPLO, motor_usado: motorN2() === 'barato' ? 'barato' : 'local', coste_estimado_eur: motorN2() === 'barato' ? 0.0002 : 0 } }
  const fd = new FormData(); fd.append('imagen', imagen); fd.append('motor', motorN2())
  return postForm('/api/n2', fd)
}

export async function medir(imagenes: File[], posicion: Posicion): Promise<Profundidad> {
  if (MOCK) {
    await espera(1200)
    const [i, c, e] = MM_EJEMPLO[posicion]
    return { posicion, profundidad_mm: { interior: i, centro: c, exterior: e }, confianza: 0.8, origen: 'auto', avisos: [] }
  }
  const fd = new FormData(); imagenes.slice(-3).forEach(f => fd.append('imagenes[]', f)); fd.append('posicion', posicion)
  return postForm('/api/n3', fd)
}

export async function informe(v: Vehiculo): Promise<Informe> {
  if (MOCK) { await espera(800); return mockInforme(v) }
  try { return await postJson('/api/n4', v) }
  catch (e) { if (!sinRed(e)) throw e; return mockInforme(v) }
}

let videosMock = 0

export async function detectarDanos(video: File): Promise<{ danos: Dano[]; avisos?: string[] }> {
  if (MOCK) {
    await espera(1500)
    const base: Dano[] = [
      { id: 1, pieza: 'parachoques_delantero', lado: 'delante', tipo: 'rayon', gravedad: 'leve', descripcion: 'Rayón en el parachoques delantero', timestamp_s: 3.4, confianza: 0.7 },
      { id: 2, pieza: 'puerta_trasera_derecha', lado: 'derecha', tipo: 'golpe', gravedad: 'media', descripcion: 'Golpe en la puerta trasera derecha', timestamp_s: 9.1, confianza: 0.6 },
      { id: 3, pieza: 'llanta_trasera_derecha', lado: 'derecha', tipo: 'llanta_rascada', gravedad: 'leve', descripcion: 'Llanta trasera derecha rascada', timestamp_s: 15.0, confianza: 0.5 },
    ]
    // A partir del 2º vídeo (salida), un daño nuevo y uno agravado para poder enseñar la comparación
    if (++videosMock > 1) {
      base[1] = { ...base[1], gravedad: 'grave' }
      base.push({ id: 4, pieza: 'puerta_delantera_izquierda', lado: 'izquierda', tipo: 'rayon', gravedad: 'media', descripcion: 'Rayón en la puerta delantera izquierda', timestamp_s: 21.0, confianza: 0.8 })
    }
    return { danos: base }
  }
  const fd = new FormData(); fd.append('video', video)
  return postForm('/api/n5', fd, TIEMPO.video)
}

/** Comparación entrada/salida en el backend (nivel5.api.comparar). Lanza 'noexiste' si no hay endpoint. */
export async function compararDanos<T>(antes: { danos: unknown[] }, despues: { danos: unknown[] }): Promise<T> {
  if (MOCK) throw new Error('noexiste')
  try { return await postJson<T>('/api/n5/comparar', { antes, despues }) }
  catch (e) { if (/http (404|405)/.test((e as Error).message)) throw new Error('noexiste'); throw e }
}

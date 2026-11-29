// Single access point to the backend (docs/CONTRATOS.md → "Backend").
// VITE_MOCK=1 → simulated answers with the contract's example JSON.
// Without VITE_API_URL it uses relative paths (/api/...): in dev Vite's proxy forwards them to the backend :8000,
// and when served by the backend (app/dist) they go to the same origin.
// Multipart fields (CONTRATOS): n2 `imagen`, n3 `imagenes[]` (1-3) + `posicion`, n5 `video`.
import type { DatosNeumatico, Dano, Informe, Posicion, Profundidad, RespuestaN5, Vehiculo, Zona } from './types'
import { estadoPorMm, minMm } from './reglas'
import * as demo from './demo'   // offline plan B (T-019): ?demo=1
import { anotar } from './jsonVista'   // T-210: every server answer is kept for the JSON sheets

const BASE = import.meta.env.VITE_API_URL ?? ''
export const MOCK = import.meta.env.VITE_MOCK === '1'

const espera = (ms: number) => new Promise(r => setTimeout(r, ms))

// Max time per request: if the backend does not answer, the app carries on (manual entry).
const TIEMPO = { json: 30_000, foto: 90_000, video: 240_000 }

async function enviar<T>(ruta: string, init: RequestInit, ms: number): Promise<T> {
  let r: Response
  try { r = await fetch(BASE + ruta, { ...init, method: 'POST', signal: AbortSignal.timeout(ms) }) }
  catch (e) { throw new Error((e as Error).name === 'TimeoutError' ? 'timeout' : 'red') }
  if (r.status === 413) throw new Error('grande')
  if (!r.ok) throw new Error(`http ${r.status}`)
  const datos = await r.json()
  anotar(ruta, datos)
  return datos
}
const postJson = <T>(ruta: string, body: unknown) =>
  enviar<T>(ruta, { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }, TIEMPO.json)
const postForm = <T>(ruta: string, fd: FormData, ms = TIEMPO.foto) => enviar<T>(ruta, { body: fd }, ms)

// T-159: photos and videos go as background jobs (D-017: `asincrono=1` → 202 {id}, then GET /api/trabajo/{id}).
// Since T-144 the server runs the heavy levels one at a time, so the 4th sidewall of a reception may wait in the
// queue; a synchronous request would then exceed the app timeout or the tunnel's ~100 s limit (524) although the
// server is fine. With a job every HTTP call is short: the upload, then a poll every 1.5 s.
const SONDEO_MS = 1_500
const ESPERA_TRABAJO_MS = 10 * 60_000   // queue + compute; the reception never waits on it (D-017)

type Trabajo<T> = { id?: string; estado?: 'pendiente' | 'hecho' | 'error'; codigo?: number; resultado?: T }

async function postTrabajo<T>(ruta: string, fd: FormData, subidaMs: number): Promise<T> {
  fd.append('asincrono', '1')
  let r: Response
  try { r = await fetch(BASE + ruta, { method: 'POST', body: fd, signal: AbortSignal.timeout(subidaMs) }) }
  catch (e) { throw new Error((e as Error).name === 'TimeoutError' ? 'timeout' : 'red') }
  if (r.status === 413) throw new Error('grande')
  if (!r.ok) throw new Error(`http ${r.status}`)
  const primera = await r.json() as T & Trabajo<T>
  if (r.status !== 202 || !primera.id) { anotar(ruta, primera); return primera }   // a server without jobs answered directly
  const fin = Date.now() + ESPERA_TRABAJO_MS
  let fallos = 0
  while (Date.now() < fin) {
    await espera(SONDEO_MS)
    let j: Trabajo<T>
    try {
      const g = await fetch(`${BASE}/api/trabajo/${primera.id}`, { signal: AbortSignal.timeout(15_000) })
      if (g.status === 404) throw new Error('red')   // server restarted: the job is gone
      if (!g.ok) throw new Error(`http ${g.status}`)
      j = await g.json()
      fallos = 0
    } catch (e) {
      if ((e as Error).message === 'red' || ++fallos >= 8) throw new Error('red')  // ~12 s without the server
      continue
    }
    if (j.estado === 'hecho' && j.resultado) { anotar(ruta, j.resultado); return j.resultado }
    if (j.estado === 'error') throw new Error(`http ${j.codigo ?? 500}`)
  }
  throw new Error('timeout')
}

/** The free Cloudflare tunnel cuts requests larger than 100 MB. */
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

// ---------- public API ----------
// Offline: N1 and N4 have a (simplified) local fallback so the reception is never blocked.
const sinRed = (e: unknown) => ['red', 'timeout'].includes((e as Error)?.message)

export async function interpretar(texto: string): Promise<DatosNeumatico> {
  if (MOCK) { await espera(300); return mockInterpretar(texto) }
  try { return await postJson('/api/n1', { texto }) }
  catch (e) { if (!sinRed(e)) throw e; const r = mockInterpretar(texto); return { ...r, avisos: [...r.avisos, 'Validado sin conexión'] } }
}

export type MotorN2 = 'local' | 'barato' | 'auto' | 'completo'  // completo = Gemini Flash (more accurate, more expensive)
export const motorN2 = (): MotorN2 => (localStorage.getItem('rodi-motorN2') as MotorN2) || 'auto'
export const setMotorN2 = (m: MotorN2) => localStorage.setItem('rodi-motorN2', m)

// N2 mock with the real shape of nivel2.api.leer_flanco (D-014): times and costs measured on the
// synthetic bench (local ~3 s / €0, cheap ~7 s / €0.0004, auto ~5.5 s).
let flancosMock = 0
function mockFlanco(): DatosNeumatico {
  const m = motorN2()
  const n = flancosMock++
  const usado = m === 'auto' ? (n % 3 === 0 ? 'local' : 'local+barato') : m
  const base: DatosNeumatico = {
    ...DATOS_EJEMPLO,
    texto_leido: '205/55 R16 91V · DOT EJ8J 3RT1 3423 · fecha 3423',
    dot_completo: 'DOT EJ8J 3RT1 3423', dot_fecha: '3423', lecturas: usado === 'local' ? 1 : 2,
    acuerdo: { medida: 'unanime', servicio: 'unanime', dot: 'unanime' },
    motor_usado: usado,
    coste_estimado_eur: usado === 'local' ? 0 : usado === 'completo' ? 0.0016 : 0.0004,
    tiempo_s: usado === 'local' ? 3.2 : usado === 'local+barato' ? 8.1 : 6.9,
    modelo_ia: usado === 'local' ? undefined : 'gemini:gemini-3.5-flash-lite',
  }
  // Every 4th sidewall returns a doubtful read, to design the "check by hand" case.
  if (n % 4 === 3) return { ...base, dot: null, dot_fecha: null, confianza: 0.55,
    acuerdo: { medida: 'unanime', servicio: 'unanime', dot: 'nada' },
    avisos: ['No se ha podido leer la fecha DOT: introdúcelo a mano'] }
  return base
}

export async function leerFlanco(imagen: File): Promise<DatosNeumatico> {
  if (demo.ACTIVO) return demo.leerFlanco()
  if (MOCK) { const d = mockFlanco(); await espera((d.tiempo_s ?? 1) * 300); return d }
  const fd = new FormData(); fd.append('imagen', imagen); fd.append('motor', motorN2())
  return postTrabajo('/api/n2', fd, TIEMPO.foto)
}

/** N3 response plus the optional wear-indicator check (D-024/D-025). */
export type ProfundidadTestigo = Profundidad & { testigo_mm?: number | null; dibujo_util_mm?: number | null }

/** `escaneo` = depth scan. A File (T-122: the RodiDepth iPhone app's Face ID scan `.json.zz`, or `.ply/.obj/.xyz`)
 *  is sent as the `escaneo` form field (backend T-099); an object (JSON of escaneo.html / EscaneoToF, T-064/T-083)
 *  is sent as `capturas_xr`. Photos are optional with a scan; the wear-indicator photo is the fallback. */
/** Face ID scan made by the RodiDepth app opened from the web (`rodidepth://`): it uploads to the drop box
 *  /api/escaneo/<token> and the web app polls it here. */
export type EscaneoRemoto = { remoto: string }
export const esRemoto = (x: unknown): x is EscaneoRemoto => !!x && typeof (x as EscaneoRemoto).remoto === 'string'

export function nuevoTokenEscaneo(): string {
  const r = (globalThis.crypto as Crypto | undefined)?.randomUUID?.() ?? Math.random().toString(36).slice(2) + Date.now().toString(36)
  return r.replace(/[^A-Za-z0-9-]/g, '').slice(0, 32)
}

/** RodiDepth is tuned WITHOUT reinstalling it (D-048.3: only a few installs are left): every gate, count and
 *  timeout of the scan can be set in the link — names and defaults in tof-ios/Sources/Config.swift (min, max,
 *  paso, vistas, fotogramas, pausa, total, quieto, modo, volver…). `RODIDEPTH_AJUSTES` ships with the web build;
 *  `localStorage.rodidepth` (e.g. "vistas=4&paso=2.5") overrides it on one phone without a deploy. */
export const RODIDEPTH_AJUSTES = ''

// One phone, no deploy: opening the app as  https://<server>/?rodidepth=min%3D140%26max%3D185  stores those values
// for the next scans of this browser (they stay until  ?rodidepth=  with nothing clears them).
try {
  const pedido = new URLSearchParams(location.search).get('rodidepth')
  if (pedido !== null) {
    if (pedido.trim()) localStorage.setItem('rodidepth', pedido.trim())
    else localStorage.removeItem('rodidepth')
  }
} catch { /* storage blocked: the build's values */ }

/** Link that opens RodiDepth on the iPhone: it captures the wheel and POSTs the .json.zz to this server's drop box. */
export function enlaceRodiDepth(token: string, rueda: string): string {
  const origen = BASE || location.origin
  const ajustes = new URLSearchParams(RODIDEPTH_AJUSTES)
  try {
    new URLSearchParams(localStorage.getItem('rodidepth') ?? '').forEach((v, k) => ajustes.set(k, v))
  } catch { /* storage blocked: the build's values */ }
  const lang = document.documentElement.lang
  if (!ajustes.has('idioma') && (lang === 'ca' || lang === 'es')) ajustes.set('idioma', lang)
  ajustes.delete('rueda')
  ajustes.delete('subir')
  const extra = ajustes.toString()
  return `rodidepth://capturar?rueda=${encodeURIComponent(rueda)}&subir=${encodeURIComponent(`${origen}/api/escaneo/${token}`)}${extra ? `&${extra}` : ''}`
}

const ESPERA_ESCANEO_MS = 5 * 60_000   // the mechanic captures (~10 s) and comes back to Safari

async function esperarEscaneo(token: string): Promise<ProfundidadTestigo> {
  const fin = Date.now() + ESPERA_ESCANEO_MS
  let fallos = 0
  while (Date.now() < fin) {
    await espera(SONDEO_MS)
    try {
      const g = await fetch(`${BASE}/api/escaneo/${token}`, { signal: AbortSignal.timeout(15_000) })
      if (!g.ok) throw new Error(`http ${g.status}`)
      const j = await g.json() as Trabajo<ProfundidadTestigo> & { estado: string }
      fallos = 0
      if (j.estado === 'hecho' && j.resultado) { anotar('/api/escaneo', j.resultado); return j.resultado }
      if (j.estado === 'error') throw new Error(`http ${j.codigo ?? 500}`)
    } catch (e) {
      if ((e as Error).message.startsWith('http')) throw e
      if (++fallos >= 8) throw new Error('red')
    }
  }
  throw new Error('timeout')
}

export async function medir(imagenes: File[], posicion: Posicion, testigo?: File, testigoEstria?: Zona, escaneo?: object | File, apoyado?: boolean): Promise<ProfundidadTestigo> {
  if (demo.ACTIVO) return demo.medir(imagenes, posicion)
  if (esRemoto(escaneo)) return esperarEscaneo(escaneo.remoto)
  if (MOCK) {
    await espera(1200)
    const [i, c, e] = MM_EJEMPLO[posicion]
    return { posicion, profundidad_mm: { interior: i, centro: c, exterior: e }, confianza: 0.8, origen: 'auto', avisos: [] }
  }
  const fd = new FormData(); imagenes.slice(-3).forEach(f => fd.append('imagenes[]', f)); fd.append('posicion', posicion)
  if (testigo) fd.append('testigo', testigo)  // optional side photo of the wear indicator (TWI)
  if (testigo && testigoEstria) fd.append('testigo_estria', testigoEstria)  // which groove that photo shows
  if (testigo && apoyado) fd.append('apoyado', '1')  // TWI photo taken with the phone resting on the tread (T-084)
  if (escaneo instanceof File) fd.append('escaneo', escaneo, escaneo.name)
  else if (escaneo) fd.append('capturas_xr', new Blob([JSON.stringify(escaneo)], { type: 'application/json' }), 'escaneo.json')
  return postTrabajo('/api/n3', fd, TIEMPO.foto)
}

export async function informe(v: Vehiculo): Promise<Informe> {
  if (demo.ACTIVO) return demo.informe(v)
  if (MOCK) { await espera(800); return mockInforme(v) }
  try { return await postJson('/api/n4', v) }
  catch (e) { if (!sinRed(e)) throw e; return mockInforme(v) }
}

let videosMock = 0

export async function detectarDanos(video: File): Promise<RespuestaN5> {
  if (demo.ACTIVO) return demo.detectarDanos()
  if (MOCK) {
    await espera(1500)
    // Real shape of nivel5.api.detectar with Rodi's sheet fields (D-012).
    const base: Dano[] = [
      { id: 1, pieza: 'parachoques_delantero', lado: 'delante', tipo: 'rayon', gravedad: 'leve', descripcion: 'Rozaduras claras bajo el faro, hacia el paso de rueda',
        zona: 'Paragolpes delantero, esquina izquierda', seguridad: 'media', t_ini: 10, t_fin: 13, donde_se_ve: '0:10-0:13', timestamp_s: 11.5, confianza: 0.6 },
      { id: 2, pieza: 'puerta_trasera_derecha', lado: 'derecha', tipo: 'golpe', gravedad: 'media', descripcion: 'Golpe con la chapa hundida junto a la maneta',
        zona: 'Puerta trasera derecha, zona central', seguridad: 'media-alta', t_ini: 22, t_fin: 24, donde_se_ve: '0:22-0:24', timestamp_s: 23, confianza: 0.75 },
      { id: 3, pieza: 'llanta_trasera_derecha', lado: 'derecha', tipo: 'llanta_rascada', gravedad: 'leve', descripcion: 'Rascadas en el borde de la llanta',
        zona: 'Llanta trasera derecha', seguridad: 'alta', t_ini: 26, t_fin: 28, donde_se_ve: '0:26-0:28', timestamp_s: 27, confianza: 0.9 },
      { id: 4, pieza: 'capo', lado: 'delante', tipo: 'picotazo', gravedad: 'leve', descripcion: 'Pequeños impactos de piedra repartidos por el capó',
        zona: 'Capó', seguridad: 'baja', t_ini: 14, t_fin: 18, donde_se_ve: '0:14-0:18', timestamp_s: 16, confianza: 0.25 },
    ]
    // From the 2nd video on (exit), one new and one worse damage, to show the entry/exit comparison
    if (++videosMock > 1) {
      base[1] = { ...base[1], gravedad: 'grave' }
      base.push({ id: 5, pieza: 'puerta_delantera_izquierda', lado: 'izquierda', tipo: 'rayon', gravedad: 'media', descripcion: 'Rayón en la puerta delantera izquierda',
        zona: 'Puerta delantera izquierda', seguridad: 'media-alta', donde_se_ve: '0:05-0:07', timestamp_s: 6, confianza: 0.8 })
    }
    return {
      danos: base, matricula: '1543 LBN', vehiculo: 'Renault Clio V (azul)',
      recorrido: [{ vista: 'trasera', t_ini: 0, t_fin: 3 }, { vista: 'lateral_izquierdo', t_ini: 3, t_fin: 10 },
        { vista: 'frontal', t_ini: 10, t_fin: 18 }, { vista: 'lateral_derecho', t_ini: 18, t_fin: 28 }],
      avisos: ['Daño en puerta_trasera_derecha visto durante el lateral izquierdo: comprobar el lado'],
    }
  }
  const fd = new FormData(); fd.append('video', video)
  return postTrabajo('/api/n5', fd, TIEMPO.video)
}

/** Entry/exit comparison in the backend (nivel5.api.comparar). Throws 'noexiste' if the endpoint is missing. */
export async function compararDanos<T>(antes: { danos: unknown[] }, despues: { danos: unknown[] }): Promise<T> {
  if (MOCK) throw new Error('noexiste')
  try { return await postJson<T>('/api/n5/comparar', { antes, despues }) }
  catch (e) { if (/http (404|405)/.test((e as Error).message)) throw new Error('noexiste'); throw e }
}

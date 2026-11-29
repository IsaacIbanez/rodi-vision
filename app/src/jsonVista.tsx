// T-210 (the challenge asks for the JSON of every element): a "{ } JSON" button on each result opening a sheet with
// the API answer of that element as the server returned it (pretty, copy, download, share), and a "Dades (JSON)"
// section in the report with every answer of this session + all in one file. Frontend only: api.ts calls
// `anotar(ruta, datos)` on every answer; nothing else changes.
import { useEffect, useState } from 'react'
import { idioma } from './i18n'

type Entrada = { ruta: string; hora: string; datos: unknown }
const registro: Entrada[] = []
const oyentes = new Set<() => void>()

/** Called by api.ts with every answer of the server (best effort, never throws). */
export function anotar(ruta: string, datos: unknown) {
  try {
    registro.push({ ruta, hora: new Date().toISOString(), datos })
    if (registro.length > 60) registro.shift()
    oyentes.forEach(f => f())
  } catch { /* never break a request for this */ }
}

const TXT = {
  ca: { json: 'JSON', copiar: 'Copiar', copiat: 'Copiat', baixar: 'Descarregar', compartir: 'Compartir', tancar: 'Tancar',
    dades: 'Dades (JSON)', tot: 'Tot en un fitxer', cap: 'Encara no hi ha respostes del servidor en aquesta sessió.',
    ayuda: "Resposta de l'API tal com l'ha retornada el servidor." },
  es: { json: 'JSON', copiar: 'Copiar', copiat: 'Copiado', baixar: 'Descargar', compartir: 'Compartir', tancar: 'Cerrar',
    dades: 'Datos (JSON)', tot: 'Todo en un archivo', cap: 'Aún no hay respuestas del servidor en esta sesión.',
    ayuda: 'Respuesta de la API tal como la ha devuelto el servidor.' },
}
const txt = () => (TXT as Record<string, typeof TXT.es>)[idioma()] ?? TXT.es

const NOMBRES: Record<string, string> = {
  '/api/n2': 'Nivell 2 · flanc', '/api/n3': 'Nivell 3 · profunditat', '/api/n4': 'Nivell 4 · informe',
  '/api/n5': 'Nivell 5 · vídeo 360°', '/api/n5/comparar': 'Nivell 5 · comparació entrada/sortida',
}
const NOMBRES_ES: Record<string, string> = {
  '/api/n2': 'Nivel 2 · flanco', '/api/n3': 'Nivel 3 · profundidad', '/api/n4': 'Nivel 4 · informe',
  '/api/n5': 'Nivel 5 · vídeo 360°', '/api/n5/comparar': 'Nivel 5 · comparación entrada/salida',
}
const nombre = (ruta: string) => (idioma() === 'ca' ? NOMBRES : NOMBRES_ES)[ruta]
  ?? (ruta.startsWith('/api/escaneo') ? (idioma() === 'ca' ? 'Nivell 3 · escaneig Face ID' : 'Nivel 3 · escaneo Face ID') : ruta)
const archivo = (titulo: string) => titulo.toLowerCase().normalize('NFD').replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '') + '.json'

function descargar(texto: string, fichero: string) {
  const url = URL.createObjectURL(new Blob([texto], { type: 'application/json' }))
  const a = document.createElement('a'); a.href = url; a.download = fichero; document.body.appendChild(a); a.click(); a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 2000)
}

function Hoja({ titulo, datos, onCerrar }: { titulo: string; datos: unknown; onCerrar: () => void }) {
  const x = txt()
  const texto = JSON.stringify(datos, null, 2)
  const [copiado, setCopiado] = useState(false)
  const fichero = archivo(titulo)
  const puedeCompartir = typeof navigator !== 'undefined' && !!navigator.share
  const compartir = async () => {
    try {
      const f = new File([texto], fichero, { type: 'application/json' })
      if (navigator.canShare?.({ files: [f] })) await navigator.share({ files: [f], title: titulo })
      else await navigator.share({ title: titulo, text: texto })
    } catch { /* cancelled */ }
  }
  return (
    <div className="rv-aviso" role="dialog" aria-label={titulo} onClick={e => { e.stopPropagation(); onCerrar() }}
      style={{ position: 'fixed', inset: 0, zIndex: 50, background: 'rgba(0,0,0,.45)', display: 'flex', alignItems: 'flex-end', margin: 0, borderRadius: 0 }}>
      <div onClick={e => e.stopPropagation()} style={{ background: 'var(--rv-superficie, #fff)', color: 'inherit', width: '100%',
        maxHeight: '85vh', display: 'flex', flexDirection: 'column', borderRadius: '16px 16px 0 0', padding: 12, boxSizing: 'border-box' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <b style={{ flex: 1 }}>{titulo}</b>
          <button className="rv-boton secundario" style={{ width: "auto", flex: "none", padding: "6px 14px" }} onClick={onCerrar}>{x.tancar}</button>
        </div>
        <p className="rv-ayuda" style={{ margin: '4px 0 8px' }}>{x.ayuda}</p>
        <pre style={{ flex: 1, overflow: 'auto', margin: 0, padding: 10, fontSize: 12, lineHeight: 1.35, background: '#0f1720', color: '#d6e2f0',
          borderRadius: 8, whiteSpace: 'pre-wrap', wordBreak: 'break-word', WebkitUserSelect: 'text', userSelect: 'text' }}>{texto}</pre>
        <div style={{ display: 'flex', gap: 8, marginTop: 10, flexWrap: 'wrap' }}>
          <button className="rv-boton" onClick={() => { navigator.clipboard?.writeText(texto).then(() => setCopiado(true), () => undefined) }}>{copiado ? x.copiat : x.copiar}</button>
          <button className="rv-boton secundario" onClick={() => descargar(texto, fichero)}>{x.baixar}</button>
          {puedeCompartir && <button className="rv-boton secundario" onClick={compartir}>{x.compartir}</button>}
        </div>
      </div>
    </div>
  )
}

const ultimo = (ruta: string) => [...registro].reverse().find(e => e.ruta === ruta)?.datos

/** "{ } JSON" button. `datos` = the answer object kept by the screen; or `ruta` = the latest answer of that endpoint. */
export function BotonJson({ datos, ruta, titulo }: { datos?: unknown; ruta?: string; titulo?: string }) {
  const [abierto, setAbierto] = useState(false)
  const [, refrescar] = useState(0)
  useEffect(() => { const f = () => refrescar(n => n + 1); oyentes.add(f); return () => { oyentes.delete(f) } }, [])
  const d = datos ?? (ruta ? ultimo(ruta) : undefined)
  if (d == null) return null
  const tit = titulo ?? (ruta ? nombre(ruta) : 'JSON')
  return <>
    <button type="button" className="rv-chip no-print" style={{ cursor: 'pointer', fontFamily: 'ui-monospace, monospace' }}
      onClick={e => { e.stopPropagation(); setAbierto(true) }} aria-label={`${tit} JSON`}>{'{ }'} {txt().json}</button>
    {abierto && <Hoja titulo={tit} datos={d} onCerrar={() => setAbierto(false)} />}
  </>
}

/** Report section: every answer of this session, one button each, plus all of them in one file. */
export function SeccionJson({ extra }: { extra?: Record<string, unknown> }) {
  const x = txt()
  const [, refrescar] = useState(0)
  useEffect(() => { const f = () => refrescar(n => n + 1); oyentes.add(f); return () => { oyentes.delete(f) } }, [])
  const todo = { generado: new Date().toISOString(), ...(extra ?? {}), respuestas: registro.map(e => ({ elemento: nombre(e.ruta), ruta: e.ruta, hora: e.hora, respuesta: e.datos })) }
  return (
    <section className="rv-seccion no-print">
      <h3 className="rv-subtitulo">{x.dades}</h3>
      {registro.length === 0 && !extra ? <p className="rv-ayuda">{x.cap}</p> :
        <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
          {registro.map((e, i) => <div key={i} className="rv-linea" style={{ justifyContent: 'space-between' }}>
            <span>{nombre(e.ruta)} <small className="rv-ayuda">{e.hora.slice(11, 19)}</small></span>
            <BotonJson datos={e.datos} titulo={`${nombre(e.ruta)} ${e.hora.slice(11, 19)}`} />
          </div>)}
          <div><button className="rv-boton secundario" onClick={() => descargar(JSON.stringify(todo, null, 2), 'rodi_vision_resultats.json')}>{x.tot}</button></div>
        </div>}
    </section>
  )
}

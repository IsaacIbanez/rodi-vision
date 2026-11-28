import { useEffect, useState } from 'react'
import * as api from './api'
import { COLOR, TEXTO_ESTADO, estadoPorMm, minMm } from './reglas'
import { NOMBRE_POS, POSICIONES, ZONAS } from './types'
import type { DatosNeumatico, Dano, Informe, Posicion, Profundidad, Vehiculo } from './types'
import './styles.css'

type Paso =
  | { k: 'inicio' }
  | { k: 'flanco'; pos: Posicion }
  | { k: 'banda'; pos: Posicion }
  | { k: 'video' }
  | { k: 'informe' }

function siguiente(p: Paso): Paso {
  if (p.k === 'inicio') return { k: 'flanco', pos: 'DI' }
  if (p.k === 'flanco') return { k: 'banda', pos: p.pos }
  if (p.k === 'banda') {
    const i = POSICIONES.indexOf(p.pos)
    return i < 3 ? { k: 'flanco', pos: POSICIONES[i + 1] } : { k: 'video' }
  }
  return { k: 'informe' }
}
function numPaso(p: Paso) {
  if (p.k === 'inicio') return 0
  if (p.k === 'flanco' || p.k === 'banda') return 1 + POSICIONES.indexOf(p.pos)
  return p.k === 'video' ? 5 : 6
}

export default function App() {
  const [paso, setPaso] = useState<Paso>({ k: 'inicio' })
  const [inicio, setInicio] = useState<number>()
  const [ahora, setAhora] = useState(Date.now())
  const [fin, setFin] = useState<number>()
  const [veh, setVeh] = useState<Vehiculo>({ matricula: '', neumaticos: {} })
  const [danos, setDanos] = useState<Dano[]>([])

  useEffect(() => { const t = setInterval(() => setAhora(Date.now()), 500); return () => clearInterval(t) }, [])
  const seg = inicio ? Math.floor(((fin ?? ahora) - inicio) / 1000) : 0
  const avanzar = () => { const s = siguiente(paso); if (s.k === 'informe') setFin(Date.now()); setPaso(s) }
  const setNeum = (pos: Posicion, parte: 'datos' | 'profundidad', v: DatosNeumatico | Profundidad) =>
    setVeh(x => ({ ...x, neumaticos: { ...x.neumaticos, [pos]: { ...x.neumaticos[pos], [parte]: v } } }))

  return (
    <div className="app">
      <header>
        <b>Rodi Vision</b>
        {api.MOCK && <span className="mock">MOCK</span>}
        <span className={'crono ' + (seg > 180 ? 'tarde' : '')}>⏱ {Math.floor(seg / 60)}:{String(seg % 60).padStart(2, '0')}</span>
      </header>
      <div className="progreso">{['Inicio', 'DI', 'DD', 'TI', 'TD', '360°', 'Informe'].map((n, i) =>
        <span key={n} className={i < numPaso(paso) ? 'hecho' : i === numPaso(paso) ? 'actual' : ''}>{n}</span>)}</div>

      {paso.k === 'inicio' && (
        <section>
          <h2>Nueva revisión</h2>
          <label>Matrícula<input value={veh.matricula} placeholder="1234ABC" autoCapitalize="characters"
            onChange={e => setVeh({ ...veh, matricula: e.target.value.toUpperCase() })} /></label>
          <button className="principal" onClick={() => { setInicio(Date.now()); avanzar() }}>Empezar</button>
        </section>
      )}
      {paso.k === 'flanco' && <PasoFlanco key={'f' + paso.pos} pos={paso.pos} valor={veh.neumaticos[paso.pos]?.datos}
        anterior={veh.neumaticos[POSICIONES[POSICIONES.indexOf(paso.pos) - 1]]?.datos}
        onOk={d => { setNeum(paso.pos, 'datos', d); avanzar() }} />}
      {paso.k === 'banda' && <PasoBanda key={'b' + paso.pos} pos={paso.pos}
        onOk={p => { setNeum(paso.pos, 'profundidad', p); avanzar() }} />}
      {paso.k === 'video' && <PasoVideo onOk={d => { setDanos(d); avanzar() }} />}
      {paso.k === 'informe' && <PasoInforme veh={veh} danos={danos} seg={seg}
        onNueva={() => { setVeh({ matricula: '', neumaticos: {} }); setDanos([]); setInicio(undefined); setFin(undefined); setPaso({ k: 'inicio' }) }} />}
    </div>
  )
}

function Confianza({ c, origen }: { c: number; origen: string }) {
  const nivel = c >= 0.8 ? 'alta' : c >= 0.5 ? 'media' : 'baja'
  return <span className={'conf ' + nivel}>{origen === 'manual' ? '✍ manual' : `🤖 ${Math.round(c * 100)}%`}</span>
}
function Avisos({ a }: { a: string[] }) {
  return a.length ? <ul className="avisos">{a.map(x => <li key={x}>⚠ {x}</li>)}</ul> : null
}
function Foto({ texto, onFoto, video }: { texto: string; onFoto: (f: File) => void; video?: boolean }) {
  return (
    <label className="foto">{texto}
      <input type="file" accept={video ? 'video/*' : 'image/*'} capture="environment" hidden
        onChange={e => { const f = e.target.files?.[0]; if (f) onFoto(f); e.target.value = '' }} />
    </label>
  )
}

const medidaTexto = (d: DatosNeumatico) =>
  d.ancho_mm ? `${d.ancho_mm}/${d.perfil_pct} ${d.construccion ?? 'R'}${d.llanta_pulgadas} ${d.indice_carga ?? ''}${d.codigo_velocidad ?? ''}`.trim() : ''
const dotTexto = (d: DatosNeumatico) =>
  d.dot?.semana && d.dot.anyo ? `${String(d.dot.semana).padStart(2, '0')}${String(d.dot.anyo % 100).padStart(2, '0')}` : ''

function PasoFlanco({ pos, valor, anterior, onOk }: { pos: Posicion; valor?: DatosNeumatico; anterior?: DatosNeumatico; onOk: (d: DatosNeumatico) => void }) {
  const [d, setD] = useState<DatosNeumatico | undefined>(valor)
  const [img, setImg] = useState<string>()
  const [cargando, setCargando] = useState(false)
  const [medida, setMedida] = useState(valor ? medidaTexto(valor) : '')
  const [dot, setDot] = useState(valor ? dotTexto(valor) : '')

  const foto = async (f: File) => {
    setImg(URL.createObjectURL(f)); setCargando(true)
    try { const r = await api.leerFlanco(f); setD(r); setMedida(medidaTexto(r)); setDot(dotTexto(r)) }
    catch (e) { setD(undefined); alertaError(e) } finally { setCargando(false) }
  }
  const confirmar = async () => {
    const auto = d && medida === medidaTexto(d) && dot === dotTexto(d)
    if (auto) return onOk(d!)
    setCargando(true)
    try { onOk({ ...(await api.interpretar(`${medida} DOT ${dot}`)), origen: 'manual' }) }
    catch (e) { alertaError(e) } finally { setCargando(false) }
  }

  return (
    <section>
      <h2>{NOMBRE_POS[pos]} · flanco</h2>
      <p className="ayuda">Haz una foto del lateral del neumático donde se lee la medida (ej. 205/55 R16) y el DOT.</p>
      <Foto texto={img ? '📷 Repetir foto' : '📷 Foto del flanco'} onFoto={foto} />
      {img && <img className="previa" src={img} />}
      {cargando && <p className="cargando">Leyendo…</p>}
      {d && <div className="lectura">Leído: <code>{d.texto_leido ?? '—'}</code> <Confianza c={d.confianza} origen={d.origen} /><Avisos a={d.avisos} /></div>}
      <label>Medida<input value={medida} placeholder="205/55 R16 91V" onChange={e => setMedida(e.target.value)} /></label>
      <label>DOT (semana+año, 4 cifras)<input value={dot} placeholder="3423" inputMode="numeric" maxLength={4} onChange={e => setDot(e.target.value)} /></label>
      {anterior && !medida && <button className="secundario" onClick={() => { setMedida(medidaTexto(anterior)); setDot(dotTexto(anterior)) }}>Igual que el anterior</button>}
      <button className="principal" disabled={cargando || !medida} onClick={confirmar}>Confirmar</button>
    </section>
  )
}

function PasoBanda({ pos, onOk }: { pos: Posicion; onOk: (p: Profundidad) => void }) {
  const [fotos, setFotos] = useState<File[]>([])
  const [p, setP] = useState<Profundidad>()
  const [mm, setMm] = useState<Record<string, string>>({ interior: '', centro: '', exterior: '' })
  const [cargando, setCargando] = useState(false)

  const medir = async (fs: File[]) => {
    setCargando(true)
    try {
      const r = await api.medir(fs, pos); setP(r)
      setMm(Object.fromEntries(ZONAS.map(z => [z, r.profundidad_mm[z]?.toFixed(1) ?? ''])))
    } catch (e) { alertaError(e) } finally { setCargando(false) }
  }
  const num = (s: string) => (s.trim() === '' ? null : Number(s.replace(',', '.')))
  const manual = !p || ZONAS.some(z => num(mm[z]) !== p.profundidad_mm[z])
  const final: Profundidad = {
    posicion: pos, profundidad_mm: { interior: num(mm.interior), centro: num(mm.centro), exterior: num(mm.exterior) },
    confianza: manual ? 1 : p!.confianza, origen: manual ? 'manual' : 'auto', avisos: p?.avisos ?? [],
  }
  const est = estadoPorMm(minMm(final))

  return (
    <section>
      <h2>{NOMBRE_POS[pos]} · dibujo</h2>
      <p className="ayuda">Foto de la banda de rodadura (de frente al dibujo). Puedes hacer varias.</p>
      <Foto texto={`📷 Foto de la banda${fotos.length ? ` (${fotos.length})` : ''}`} onFoto={f => { const n = [...fotos, f]; setFotos(n); medir(n) }} />
      <div className="miniaturas">{fotos.map((f, i) => <img key={i} src={URL.createObjectURL(f)} />)}</div>
      {cargando && <p className="cargando">Midiendo…</p>}
      {p && <div className="lectura">Medido <Confianza c={p.confianza} origen={p.origen} /><Avisos a={p.avisos} /></div>}
      <div className="zonas">{ZONAS.map(z => (
        <label key={z}>{z}<input inputMode="decimal" value={mm[z]} placeholder="mm"
          onChange={e => setMm({ ...mm, [z]: e.target.value })} /></label>))}</div>
      {est && <div className="semaforo" style={{ background: COLOR[est] }}>{TEXTO_ESTADO[est]} · {minMm(final)?.toFixed(1)} mm</div>}
      <button className="principal" disabled={cargando || !est} onClick={() => onOk(final)}>Confirmar</button>
    </section>
  )
}

function PasoVideo({ onOk }: { onOk: (d: Dano[]) => void }) {
  const [danos, setDanos] = useState<Dano[]>()
  const [cargando, setCargando] = useState(false)
  const [nuevo, setNuevo] = useState('')
  const video = async (f: File) => {
    setCargando(true)
    try { setDanos((await api.detectarDanos(f)).danos) } catch (e) { alertaError(e) } finally { setCargando(false) }
  }
  const lista = danos ?? []
  return (
    <section>
      <h2>Vuelta 360°</h2>
      <p className="ayuda">Graba un vídeo dando una vuelta completa al coche, despacio.</p>
      <Foto video texto="🎥 Grabar vídeo" onFoto={video} />
      {cargando && <p className="cargando">Buscando daños…</p>}
      <ul className="danos">{lista.map(d => (
        <li key={d.id}><b>#{d.id}</b> {d.pieza.replace(/_/g, ' ')} · {d.tipo} ({d.gravedad}) — {d.descripcion}
          <button className="x" onClick={() => setDanos(lista.filter(x => x.id !== d.id))}>✕</button></li>))}</ul>
      <div className="fila">
        <input value={nuevo} placeholder="Añadir daño a mano (ej. rayón puerta izq.)" onChange={e => setNuevo(e.target.value)} />
        <button className="secundario" disabled={!nuevo} onClick={() => {
          setDanos([...lista, { id: Math.max(0, ...lista.map(x => x.id)) + 1, pieza: 'otra', lado: 'delante', tipo: 'otro', gravedad: 'leve', descripcion: nuevo, confianza: 1 }]); setNuevo('')
        }}>+</button>
      </div>
      <button className="principal" disabled={cargando} onClick={() => onOk(lista)}>{danos ? 'Ver informe' : 'Saltar y ver informe'}</button>
    </section>
  )
}

function PasoInforme({ veh, danos, seg, onNueva }: { veh: Vehiculo; danos: Dano[]; seg: number; onNueva: () => void }) {
  const [inf, setInf] = useState<Informe>()
  const [error, setError] = useState<string>()
  useEffect(() => { api.informe(veh).then(setInf, e => setError(String(e))) }, [veh])
  if (error) return <section><p className="avisos">Error: {error}</p></section>
  if (!inf) return <section><p className="cargando">Preparando informe…</p></section>
  return (
    <section className="informe">
      <h2>Informe · {veh.matricula || 'sin matrícula'}</h2>
      <p className="ayuda">Revisión hecha en {Math.floor(seg / 60)} min {seg % 60} s</p>
      <p className="resumen">{inf.resumen_cliente}</p>
      <table>
        <thead><tr><th></th><th>Medida</th><th>Dibujo</th><th>Edad</th><th>Estado</th></tr></thead>
        <tbody>{POSICIONES.map(p => {
          const n = inf.neumaticos[p], d = veh.neumaticos[p]?.datos
          return (
            <tr key={p}>
              <td><b>{p}</b></td>
              <td>{d ? medidaTexto(d) : '—'}</td>
              <td>{n?.min_mm?.toFixed(1) ?? '—'} mm</td>
              <td>{n?.edad_anyos ?? '—'} a</td>
              <td>{n?.estado ? <span className="pill" style={{ background: COLOR[n.estado] }}>{TEXTO_ESTADO[n.estado]}</span> : '—'}</td>
            </tr>)
        })}</tbody>
      </table>
      <h3>Recomendaciones</h3>
      <ul>{inf.recomendaciones.map(r => <li key={r.codigo} className={'prio-' + r.prioridad}>{r.texto}</li>)}</ul>
      {danos.length > 0 && <><h3>Daños en la carrocería</h3><ul>{danos.map(d => <li key={d.id}>#{d.id} {d.descripcion}</li>)}</ul></>}
      <div className="no-print">
        <button className="secundario" onClick={() => window.print()}>🖨 Imprimir</button>
        <button className="principal" onClick={onNueva}>Nueva revisión</button>
      </div>
    </section>
  )
}

function alertaError(e: unknown) { console.error(e) }

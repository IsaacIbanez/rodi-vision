import { useEffect, useState } from 'react'
import * as api from './api'
import { COLOR, COLOR_TEXTO, estadoPorMm, minMm } from './reglas'
import { POSICIONES, ZONAS } from './types'
import { idioma, nombrePos, setIdioma, t, textoEstado } from './i18n'
import type { DatosNeumatico, Dano, Informe, Posicion, Profundidad, Vehiculo } from './types'
import { analizarSeguro, type Calidad } from './calidad'
import QRCode from 'qrcode'
import { crearEnlace, leerEnlace, type InformeCompartido } from './enlace'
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
  const [compartido, setCompartido] = useState<InformeCompartido | null>()
  useEffect(() => { leerEnlace().then(setCompartido) }, [])
  if (compartido === undefined) return null
  if (compartido) return (
    <div className="app"><header><span className="marca"><b>RODI</b> VISION</span></header>
      <VistaInforme x={compartido} />
      <section className="no-print"><button className="secundario" onClick={() => window.print()}>{t('imprimir')}</button></section>
    </div>)
  return <Asistente />
}

function Asistente() {
  const [paso, setPaso] = useState<Paso>({ k: 'inicio' })
  const [inicio, setInicio] = useState<number>()
  const [ahora, setAhora] = useState(Date.now())
  const [fin, setFin] = useState<number>()
  const [veh, setVeh] = useState<Vehiculo>({ matricula: '', neumaticos: {} })
  const [danos, setDanos] = useState<Dano[]>([])
  const [, setLang] = useState(idioma())

  useEffect(() => { const t = setInterval(() => setAhora(Date.now()), 500); return () => clearInterval(t) }, [])
  const seg = inicio ? Math.floor(((fin ?? ahora) - inicio) / 1000) : 0
  const avanzar = () => { const s = siguiente(paso); if (s.k === 'informe') setFin(Date.now()); setPaso(s) }
  const setNeum = (pos: Posicion, parte: 'datos' | 'profundidad', v: DatosNeumatico | Profundidad) =>
    setVeh(x => ({ ...x, neumaticos: { ...x.neumaticos, [pos]: { ...x.neumaticos[pos], [parte]: v } } }))

  return (
    <div className="app">
      <header>
        <span className="marca"><b>RODI</b> VISION</span>
        {api.MOCK && <span className="mock">MOCK</span>}
        <button className="idioma" onClick={() => { const n = idioma() === 'ca' ? 'es' : 'ca'; setIdioma(n); setLang(n) }}>{idioma() === 'ca' ? 'ES' : 'CA'}</button>
        <span className={'crono ' + (seg > 180 ? 'tarde' : '')}>⏱ {Math.floor(seg / 60)}:{String(seg % 60).padStart(2, '0')}</span>
      </header>
      <div className="progreso">{[t('inicio'), 'DI', 'DD', 'TI', 'TD', '360°', t('informe')].map((n, i) =>
        <span key={n} className={i < numPaso(paso) ? 'hecho' : i === numPaso(paso) ? 'actual' : ''}>{n}</span>)}</div>

      {paso.k === 'inicio' && (
        <section>
          <span className="etiqueta">{t('recepcion')}</span>
          <h2>{t('nueva')}</h2>
          <p className="ayuda">{t('intro')}</p>
          <label>{t('matricula')}<input value={veh.matricula} placeholder="1234ABC" autoCapitalize="characters"
            onChange={e => setVeh({ ...veh, matricula: e.target.value.toUpperCase() })} /></label>
          <button className="principal" onClick={() => { setInicio(Date.now()); avanzar() }}>{t('empezar')}</button>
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
  return <span className={'conf ' + nivel}>{origen === 'manual' ? '✍ ' + t('manual') : `🤖 ${Math.round(c * 100)}%`}</span>
}
function Avisos({ a }: { a: string[] }) {
  return a.length ? <ul className="avisos">{a.map(x => <li key={x}>⚠ {x}</li>)}</ul> : null
}
function Foto({ texto, onFoto, video }: { texto: string; onFoto: (f: File) => void; video?: boolean }) {
  const [revision, setRevision] = useState<{ f: File; c?: Calidad }>()
  const elegir = async (f: File) => {
    if (video) return onFoto(f)
    setRevision({ f })
    const c = await analizarSeguro(f)
    if (c.ok) { setRevision(undefined); onFoto(f) } else setRevision({ f, c })
  }
  const entrada = (txt: string, cls: string) => (
    <label className={cls}>{txt}
      <input type="file" accept={video ? 'video/*' : 'image/*'} capture="environment" hidden
        onChange={e => { const f = e.target.files?.[0]; if (f) elegir(f); e.target.value = '' }} />
    </label>
  )
  if (revision && !revision.c) return <p className="cargando">{t('analizando')}</p>
  if (revision?.c?.problema) return (
    <div className="calidad">
      <img className="previa" src={URL.createObjectURL(revision.f)} />
      <p>⚠ {t(revision.c.problema)} <small className="ayuda">(luz {revision.c.brillo} · nitidez {revision.c.nitidez})</small></p>
      {entrada(t('repetir'), 'foto')}
      <button className="secundario" onClick={() => { const f = revision.f; setRevision(undefined); onFoto(f) }}>{t('usarIgual')}</button>
    </div>
  )
  return entrada(texto, 'foto')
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
  const [error, setError] = useState<string>()

  const foto = async (f: File) => {
    setImg(URL.createObjectURL(f)); setCargando(true); setError(undefined)
    try { const r = await api.leerFlanco(f); setD(r); setMedida(medidaTexto(r)); setDot(dotTexto(r)) }
    catch (e) { setD(undefined); setError(textoError(e)) } finally { setCargando(false) }
  }
  // Entrada manual: se valida con el N1 mientras se escribe (con 400 ms de espera).
  const auto = !!d && medida === medidaTexto(d) && dot === dotTexto(d)
  const [manual, setManual] = useState<DatosNeumatico>()
  useEffect(() => {
    setManual(undefined)
    if (auto || !medida.trim()) return
    let vivo = true
    const tm = setTimeout(() => {
      api.interpretar(`${medida}${dot.trim() ? ' DOT ' + dot.trim() : ''}`)
        .then(r => { if (vivo) setManual({ ...r, origen: 'manual' }) }, alertaError)
    }, 400)
    return () => { vivo = false; clearTimeout(tm) }
  }, [medida, dot, auto])
  const confirmar = () => { if (auto) onOk(d!); else if (manual) onOk(manual) }

  return (
    <section>
      <span className="etiqueta">{pos} · 1/2 {t('flanco')}</span>
      <h2>{nombrePos(pos)}</h2>
      <p className="ayuda">{t('ayudaFlanco')}</p>
      <Foto texto={img ? t('repetirFoto') : t('fotoFlanco')} onFoto={foto} />
      {img && <img className="previa" src={img} />}
      {cargando && <p className="cargando">{t('leyendo')}</p>}
      {error && <p className="error">⚠ {error}</p>}
      {d && <div className="lectura">{t('leido')} <code>{d.texto_leido ?? '—'}</code> <Confianza c={d.confianza} origen={d.origen} /><Avisos a={d.avisos} /></div>}
      <label>{t('medida')}<input value={medida} placeholder="205/55 R16 91V" onChange={e => setMedida(e.target.value)} /></label>
      <label>{t('dotLabel')}<input value={dot} placeholder="3423" inputMode="numeric" maxLength={4} onChange={e => setDot(e.target.value)} /></label>
      {anterior && !medida && <button className="secundario" onClick={() => { setMedida(medidaTexto(anterior)); setDot(dotTexto(anterior)) }}>{t('igualAnterior')}</button>}
      {!auto && manual && <Entendido d={manual} />}
      <button className="principal" disabled={cargando || !(auto || manual)} onClick={confirmar}>{t('confirmar')}</button>
    </section>
  )
}

function Entendido({ d }: { d: DatosNeumatico }) {
  const partes = [
    medidaTexto(d),
    d.carga_kg && `${d.carga_kg} kg`,
    d.velocidad_kmh && `${d.velocidad_kmh} km/h`,
    d.dot?.anyo && `${t('fabricado')} ${d.dot.anyo}`,
  ].filter(Boolean)
  return (
    <div className={'lectura ' + (d.avisos.length ? 'dudoso' : 'valido')}>
      {partes.length ? '✓ ' + partes.join(' · ') : '—'}
      <Avisos a={d.avisos} />
    </div>
  )
}

function PasoBanda({ pos, onOk }: { pos: Posicion; onOk: (p: Profundidad) => void }) {
  const [fotos, setFotos] = useState<File[]>([])
  const [p, setP] = useState<Profundidad>()
  const [mm, setMm] = useState<Record<string, string>>({ interior: '', centro: '', exterior: '' })
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState<string>()

  const medir = async (fs: File[]) => {
    setCargando(true); setError(undefined)
    try {
      const r = await api.medir(fs, pos); setP(r)
      setMm(Object.fromEntries(ZONAS.map(z => [z, r.profundidad_mm[z]?.toFixed(1) ?? ''])))
    } catch (e) { setError(textoError(e)) } finally { setCargando(false) }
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
      <span className="etiqueta">{pos} · 2/2 {t('dibujo')}</span>
      <h2>{nombrePos(pos)}</h2>
      <p className="ayuda">{t('ayudaBanda')}</p>
      <Foto texto={`${t('fotoBanda')}${fotos.length ? ` (${fotos.length})` : ''}`} onFoto={f => { const n = [...fotos, f]; setFotos(n); medir(n) }} />
      <div className="miniaturas">{fotos.map((f, i) => <img key={i} src={URL.createObjectURL(f)} />)}</div>
      {cargando && <p className="cargando">{t('midiendo')}</p>}
      {error && <p className="error">⚠ {error}</p>}
      {p && <div className="lectura">{t('medido')} <Confianza c={p.confianza} origen={p.origen} /><Avisos a={p.avisos} /></div>}
      <div className="zonas">{ZONAS.map(z => (
        <label key={z}>{t(z)}<input inputMode="decimal" value={mm[z]} placeholder="mm"
          onChange={e => setMm({ ...mm, [z]: e.target.value })} /></label>))}</div>
      {est && <div className="semaforo" style={{ background: COLOR[est], color: COLOR_TEXTO[est] }}>{textoEstado(est)} · {minMm(final)?.toFixed(1)} mm</div>}
      <button className="principal" disabled={cargando || !est} onClick={() => onOk(final)}>{t('confirmar')}</button>
    </section>
  )
}

function PasoVideo({ onOk }: { onOk: (d: Dano[]) => void }) {
  const [danos, setDanos] = useState<Dano[]>()
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState<string>()
  const [nuevo, setNuevo] = useState('')
  const video = async (f: File) => {
    setError(undefined)
    const mb = f.size / 1e6
    if (mb > api.MAX_VIDEO_MB) { setError(t('videoGrande').replace('{mb}', mb.toFixed(0))); return }
    setCargando(true)
    try { setDanos((await api.detectarDanos(f)).danos) } catch (e) { setError(textoError(e)) } finally { setCargando(false) }
  }
  const lista = danos ?? []
  return (
    <section>
      <span className="etiqueta">{t('carroceria')}</span>
      <h2>{t('vuelta')}</h2>
      <p className="ayuda">{t('ayudaVideo')}</p>
      <Foto video texto={t('grabar')} onFoto={video} />
      {cargando && <p className="cargando">{t('buscando')}</p>}
      {error && <p className="error">⚠ {error}</p>}
      <ul className="danos">{lista.map(d => (
        <li key={d.id}><span className="num">{d.id}</span><span>{d.descripcion} <small className="ayuda">· {d.pieza.replace(/_/g, ' ')} · {d.gravedad}</small></span>
          <button className="x" onClick={() => setDanos(lista.filter(x => x.id !== d.id))}>✕</button></li>))}</ul>
      <div className="fila">
        <input value={nuevo} placeholder={t('anadirDano')} onChange={e => setNuevo(e.target.value)} />
        <button className="secundario" disabled={!nuevo} onClick={() => {
          setDanos([...lista, { id: Math.max(0, ...lista.map(x => x.id)) + 1, pieza: 'otra', lado: 'delante', tipo: 'otro', gravedad: 'leve', descripcion: nuevo, confianza: 1 }]); setNuevo('')
        }}>+</button>
      </div>
      <button className="principal" onClick={() => onOk(lista)}>{cargando ? t('sinEsperar') : danos ? t('verInforme') : t('saltar')}</button>
    </section>
  )
}

function textoError(e: unknown): string {
  const m = (e as Error)?.message
  console.error(e)
  return m === 'timeout' ? t('errTimeout') : m === 'grande' ? t('errGrande') : t('errorRed')
}

function PasoInforme({ veh, danos, seg, onNueva }: { veh: Vehiculo; danos: Dano[]; seg: number; onNueva: () => void }) {
  const [inf, setInf] = useState<Informe>()
  const [error, setError] = useState<string>()
  const [qr, setQr] = useState<{ url: string; img: string }>()
  const lang = idioma()
  useEffect(() => { setQr(undefined); api.informe({ ...veh, idioma: lang }).then(setInf, e => setError(textoError(e))) }, [veh, lang])
  if (error) return <section><p className="error">⚠ {error}</p><button className="principal" onClick={() => { setError(undefined); api.informe({ ...veh, idioma: lang }).then(setInf, e => setError(textoError(e))) }}>{t('reintentar')}</button></section>
  if (!inf) return <section><p className="cargando">{t('preparando')}</p></section>
  const datos: InformeCompartido = {
    matricula: veh.matricula, fecha: new Date().toISOString(), seg,
    medidas: Object.fromEntries(POSICIONES.map(p => [p, veh.neumaticos[p]?.datos ? medidaTexto(veh.neumaticos[p]!.datos!) : ''])),
    inf, danos: danos.map(({ id, lado, descripcion }) => ({ id, lado, descripcion })),
  }
  const generarQr = async () => {
    const url = await crearEnlace(datos)
    setQr({ url, img: await QRCode.toDataURL(url, { errorCorrectionLevel: 'L', margin: 1, width: 320 }) })
  }
  return (
    <>
      <VistaInforme x={datos} />
      <section className="no-print" style={{ paddingTop: 0 }}>
        {qr && <div className="qr"><img src={qr.img} /><p className="ayuda">{t('qrAyuda')}</p>
          <a href={qr.url} target="_blank">{t('abrirEnlace')}</a></div>}
        {!qr && <button className="secundario" onClick={generarQr}>{t('qr')}</button>}
        <button className="secundario" onClick={() => window.print()}>{t('imprimir')}</button>
        <button className="principal" onClick={onNueva}>{t('nueva')}</button>
      </section>
    </>
  )
}

export function VistaInforme({ x }: { x: InformeCompartido }) {
  const { inf } = x
  const recs = [...inf.recomendaciones].sort((a, b) => 'abm'.indexOf(a.prioridad[0]) - 'abm'.indexOf(b.prioridad[0]))
  return (
    <section className="informe">
      <span className="etiqueta">{t('informeCliente')}</span>
      <h2>{x.matricula || t('sinMatricula')}</h2>
      <p className="ayuda">{new Date(x.fecha).toLocaleDateString(idioma() === 'ca' ? 'ca-ES' : 'es-ES')} · {t('revisionEn')} {Math.floor(x.seg / 60)} min {x.seg % 60} s</p>
      <p className="resumen">{inf.resumen_cliente}</p>
      <div className="tarjeta">{POSICIONES.map(p => {
        const n = inf.neumaticos[p]
        const extra = [x.medidas[p], n?.edad_anyos != null && `${Math.floor(n.edad_anyos)} ${t('anyos')}`, n?.estado && textoEstado(n.estado)].filter(Boolean).join(' · ')
        return (
          <div className="neum" key={p}>
            <span className="punto" style={{ background: n?.estado ? COLOR[n.estado] : '#ccc' }} />
            <span className="nombre">{nombrePos(p)}<small>{extra}</small>{n?.avisos?.length ? <Avisos a={n.avisos} /> : null}</span>
            <span className="mm">{n?.min_mm != null ? n.min_mm.toFixed(1).replace('.', ',') + ' mm' : '—'}</span>
          </div>)
      })}</div>
      <div className="recomendacion">{recs.map(r =>
        <p key={r.codigo} className={r.prioridad}>{t('recomendacion')} {r.texto}</p>)}</div>
      {x.danos.length > 0 && <>
        <h3>{t('ficha')}</h3>
        <Coche danos={x.danos} />
        <ul className="danos">{x.danos.map(d => <li key={d.id}><span className="num">{d.id}</span>{d.descripcion}</li>)}</ul>
      </>}
    </section>
  )
}

// Silueta desde arriba (como el slide 9 de Rodi): el frontal a la derecha.
const POS_LADO: Record<string, [number, number][]> = {
  delante: [[285, 60], [285, 100], [270, 35]], detras: [[15, 60], [15, 100], [30, 125]],
  izquierda: [[110, 18], [190, 18], [150, 18]], derecha: [[110, 142], [190, 142], [150, 142]],
}
function Coche({ danos }: { danos: Pick<Dano, 'id' | 'lado'>[] }) {
  const usados: Record<string, number> = {}
  return (
    <svg className="coche" viewBox="-10 -10 320 180">
      <rect x="55" y="-2" width="45" height="14" rx="3" fill="#35363a" /><rect x="205" y="-2" width="45" height="14" rx="3" fill="#35363a" />
      <rect x="55" y="148" width="45" height="14" rx="3" fill="#35363a" /><rect x="205" y="148" width="45" height="14" rx="3" fill="#35363a" />
      <rect x="0" y="8" width="300" height="144" rx="40" fill="#f2f2f2" stroke="#999" strokeWidth="2" />
      <rect x="90" y="35" width="120" height="90" rx="18" fill="none" stroke="#999" strokeWidth="2" />
      <text x="306" y="84" fontSize="12" fill="#8a8a8a" transform="rotate(90 306 84)" textAnchor="middle">{t('delante')}</text>
      {danos.map(d => {
        const k = POS_LADO[d.lado] ? d.lado : 'delante'; const i = (usados[k] = (usados[k] ?? -1) + 1)
        const [x, y] = POS_LADO[k][i % 3]
        return <g key={d.id}><circle cx={x} cy={y} r="14" fill="#e03c31" stroke="#fff" strokeWidth="3" />
          <text x={x} y={y + 5} fontSize="14" fontWeight="800" fill="#fff" textAnchor="middle">{d.id}</text></g>
      })}
    </svg>
  )
}

function alertaError(e: unknown) { console.error(e) }

import { useEffect, useRef, useState } from 'react'
import * as api from './api'
import { COLOR, COLOR_TEXTO, estadoPorMm, minMm } from './reglas'
import { POSICIONES, ZONAS } from './types'
import { idioma, nombrePos, setIdioma, t, textoEstado } from './i18n'
import type { DatosNeumatico, Informe, Posicion, Profundidad, Vehiculo } from './types'
import { analizarSeguro, type Calidad } from './calidad'
import QRCode from 'qrcode'
import { crearEnlace, leerEnlace, type InformeCompartido } from './enlace'
import { Coche, ListaDanos, fotograma, type DanoFicha } from './ficha'
import { Grabadora, puedeGrabar } from './grabadora'
import { guardarFicha } from './fichas'
import { Salida } from './salida'
import { CapturaN3 } from './capturaN3'
import { MedidaN3 } from './medidaN3'
import { borrarSesion, cargar, guardar } from './sesion'
import './styles.css'

// Flujo rápido (< 3 min): una pantalla por neumático con las dos fotos; la IA trabaja en
// segundo plano mientras el recepcionista sigue, y al final se revisa todo en una pantalla.
type Paso =
  | { k: 'inicio' }
  | { k: 'captura'; pos: Posicion }
  | { k: 'revision' }
  | { k: 'video' }
  | { k: 'informe' }

type Proc = 'pend' | 'ok' | 'error'
export interface Neum {
  datos?: DatosNeumatico; prof?: Profundidad
  procDatos?: Proc; procProf?: Proc
  fotoFlanco?: string; fotosBanda: number
}
type Neums = Record<Posicion, Neum>
const neumsVacios = (): Neums => ({ DI: { fotosBanda: 0 }, DD: { fotosBanda: 0 }, TI: { fotosBanda: 0 }, TD: { fotosBanda: 0 } })

function siguiente(p: Paso): Paso {
  if (p.k === 'inicio') return { k: 'captura', pos: 'DI' }
  if (p.k === 'captura') {
    const i = POSICIONES.indexOf(p.pos)
    return i < 3 ? { k: 'captura', pos: POSICIONES[i + 1] } : { k: 'revision' }
  }
  if (p.k === 'revision') return { k: 'video' }
  return { k: 'informe' }
}
function numPaso(p: Paso) {
  if (p.k === 'inicio') return 0
  if (p.k === 'captura') return 1 + POSICIONES.indexOf(p.pos)
  return { revision: 5, video: 6, informe: 7 }[p.k]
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

// Al recargar (Android descarta la pestaña al abrir la cámara), las peticiones que estaban en
// marcha se han perdido: ese neumático se marca para repetir la foto.
function restaurarNeums(n: Neums): Neums {
  return Object.fromEntries(POSICIONES.map(p => {
    const x = { ...n[p] }
    if (x.procDatos === 'pend') { x.procDatos = undefined; x.fotoFlanco = undefined }
    else if (x.fotoFlanco?.startsWith('blob:')) x.fotoFlanco = 'restaurada'
    if (x.procProf === 'pend') { x.procProf = undefined; x.fotosBanda = 0 }
    return [p, x]
  })) as Neums
}

function Asistente() {
  const s0 = useRef(cargar<{ paso?: Paso; inicio?: number; fin?: number; matricula?: string; neums?: Neums; danos?: DanoFicha[]; modoSalida?: boolean }>('asistente', {})).current
  const [paso, setPaso] = useState<Paso>(s0.paso ?? { k: 'inicio' })
  const [inicio, setInicio] = useState<number | undefined>(s0.inicio)
  const [ahora, setAhora] = useState(Date.now())
  const [fin, setFin] = useState<number | undefined>(s0.fin)
  const [matricula, setMatricula] = useState(s0.matricula ?? '')
  const [neums, setNeums] = useState<Neums>(() => s0.neums ? restaurarNeums(s0.neums) : neumsVacios())
  const [danos, setDanos] = useState<DanoFicha[]>(s0.danos ?? [])
  const [, setLang] = useState(idioma())
  const [modoSalida, setModoSalida] = useState(s0.modoSalida ?? false)
  const [modoN3, setModoN3] = useState(false)
  const [motor, setMotor] = useState(api.motorN2())
  useEffect(() => { guardar('asistente', { paso, inicio, fin, matricula, neums, danos, modoSalida }) },
    [paso, inicio, fin, matricula, neums, danos, modoSalida])

  // Botón «atrás» del móvil: cada pantalla es una entrada del historial, así que atrás vuelve a la
  // pantalla anterior en vez de salir de la web.
  const restaurando = useRef(false)
  const vistaActual = useRef('')
  useEffect(() => {
    const vista = { paso, modoSalida, modoN3 }
    vistaActual.current = JSON.stringify(vista)
    if (restaurando.current) { restaurando.current = false; return }
    const previa = history.state?.vista
    if (JSON.stringify(previa) === JSON.stringify(vista)) return
    if (previa) history.pushState({ vista }, '')
    else history.replaceState({ vista }, '')
  }, [paso, modoSalida, modoN3])
  useEffect(() => {
    const alVolver = (e: PopStateEvent) => {
      const v = e.state?.vista
      if (!v || JSON.stringify(v) === vistaActual.current) return
      restaurando.current = true
      setPaso(v.paso); setModoSalida(v.modoSalida); setModoN3(v.modoN3)
    }
    addEventListener('popstate', alVolver)
    return () => removeEventListener('popstate', alVolver)
  }, [])

  useEffect(() => { const i = setInterval(() => setAhora(Date.now()), 500); return () => clearInterval(i) }, [])
  const seg = inicio ? Math.max(0, Math.floor(((fin ?? ahora) - inicio) / 1000)) : 0
  const avanzar = () => setPaso(p => { const s = siguiente(p); if (s.k === 'informe') setFin(Date.now()); return s })
  const cambiar = (pos: Posicion, c: Partial<Neum>) => setNeums(n => ({ ...n, [pos]: { ...n[pos], ...c } }))

  // Llamadas a la IA en segundo plano
  const lanzarFlanco = (pos: Posicion, f: File) => {
    cambiar(pos, { fotoFlanco: URL.createObjectURL(f), procDatos: 'pend' })
    api.leerFlanco(f).then(
      r => cambiar(pos, { datos: r, procDatos: 'ok' }),
      e => { console.error(e); cambiar(pos, { procDatos: 'error' }) })
  }
  const fotosBanda = useRef<Partial<Record<Posicion, File[]>>>({}).current
  const lanzarBanda = (pos: Posicion, fs: File[]) => {
    fotosBanda[pos] = fs
    cambiar(pos, { fotosBanda: fs.length, procProf: 'pend' })
    api.medir(fs, pos).then(
      r => cambiar(pos, { prof: r, procProf: 'ok' }),
      e => { console.error(e); cambiar(pos, { procProf: 'error' }) })
  }

  const veh: Vehiculo = {
    matricula,
    neumaticos: Object.fromEntries(POSICIONES.map(p => [p, { datos: neums[p].datos, profundidad: neums[p].prof }])),
  }
  const nueva = () => {
    setMatricula(''); setNeums(neumsVacios()); setDanos([]); POSICIONES.forEach(p => delete fotosBanda[p])
    setInicio(undefined); setFin(undefined); setPaso({ k: 'inicio' }); setModoSalida(false); setModoN3(false)
    borrarSesion()
  }

  return (
    <div className="app">
      <header>
        <button className="marca" style={{ background: 'none', color: 'inherit', padding: 0, fontSize: 18, fontWeight: 900 }} title={t('irInicio')} onClick={() => { setPaso({ k: 'inicio' }); setModoSalida(false); setModoN3(false) }}><b>RODI</b> VISION</button>
        {api.MOCK && <span className="mock">MOCK</span>}
        <button className="idioma" onClick={() => { const n = idioma() === 'ca' ? 'es' : 'ca'; setIdioma(n); setLang(n) }}>{idioma() === 'ca' ? 'ES' : 'CA'}</button>
        <span className={'crono ' + (seg > 180 ? 'tarde' : '')}>⏱ {Math.floor(seg / 60)}:{String(seg % 60).padStart(2, '0')}</span>
        <button className="reiniciar" style={{ background: 'none', color: '#fff', padding: '0 4px', fontSize: 22 }} title={t('reiniciar')} aria-label={t('reiniciar')} onClick={() => { if (confirm(t('confirmReiniciar'))) nueva() }}>↺</button>
      </header>
      {!modoSalida && !modoN3 && <div className="progreso">{[t('inicio'), 'DI', 'DD', 'TI', 'TD', '✓', '360°', t('informe')].map((n, i) => {
        const pos = POSICIONES[i - 1]; const est = pos ? estadoNeum(neums[pos]) : undefined
        return <span key={n} className={i < numPaso(paso) ? 'hecho' : i === numPaso(paso) ? 'actual' : ''}
          style={est && i < numPaso(paso) ? { boxShadow: `inset 0 -4px 0 ${COLOR[est]}` } : undefined}>{n}</span>
      })}</div>}

      {modoSalida && <Salida onSalir={nueva} />}
      {modoN3 && <MedidaN3 onSalir={nueva} />}
      {!modoSalida && !modoN3 && paso.k === 'inicio' && (
        <section>
          <span className="etiqueta">{t('recepcion')}</span>
          <h2>{t('nueva')}</h2>
          <p className="ayuda">{t('intro')}</p>
          <label>{t('matricula')}<input value={matricula} placeholder="1234ABC" autoCapitalize="characters"
            onChange={e => setMatricula(e.target.value.toUpperCase().replace(/\s/g, ''))} /></label>
          <button className="principal" onClick={() => { setInicio(Date.now()); avanzar() }}>{t('empezar')}</button>
          <div className="separador">{t('o')}</div>
          <button className="secundario" onClick={() => setModoSalida(true)}>🚗 {t('irSalida')}</button>
          <button className="secundario" onClick={() => setModoN3(true)}>📏 {t('irN3')}</button>
          <details className="ajustes">
            <summary>⚙ {t('ajustes')}</summary>
            <span className="ayuda">{t('motorN2')}</span>
            <div className="lados">{(['local', 'barato', 'auto'] as const).map(m =>
              <button key={m} className={m === motor ? 'activo' : ''} onClick={() => { api.setMotorN2(m); setMotor(m) }}>{t(`motor_${m}`)}</button>)}</div>
          </details>
        </section>
      )}
      {!modoSalida && !modoN3 && paso.k === 'captura' && <PasoCaptura key={paso.pos} pos={paso.pos} n={neums[paso.pos]}
        onFlanco={f => lanzarFlanco(paso.pos, f)} onBanda={f => lanzarBanda(paso.pos, f)} onSiguiente={avanzar} />}
      {!modoSalida && !modoN3 && paso.k === 'revision' && <PasoRevision neums={neums} cambiar={cambiar} onOk={avanzar} />}
      {!modoSalida && !modoN3 && paso.k === 'video' && <PasoVideo onOk={d => { setDanos(d); avanzar() }} />}
      {!modoSalida && !modoN3 && paso.k === 'informe' && <PasoInforme veh={veh} danos={danos} seg={seg} onNueva={nueva} />}
    </div>
  )
}

const estadoNeum = (n: Neum) => estadoPorMm(minMm(n.prof))

function Confianza({ c, origen }: { c: number; origen: string }) {
  const nivel = c >= 0.8 ? 'alta' : c >= 0.5 ? 'media' : 'baja'
  return <span className={'conf ' + nivel}>{origen === 'manual' ? '✍ ' + t('manual') : `🤖 ${Math.round(c * 100)}%`}</span>
}
export function Avisos({ a }: { a: string[] }) {
  return a.length ? <ul className="avisos">{a.map(x => <li key={x}>⚠ {x}</li>)}</ul> : null
}
export function Foto({ texto, onFoto, video, className = 'foto' }: { texto: React.ReactNode; onFoto: (f: File) => void; video?: boolean; className?: string }) {
  const [revision, setRevision] = useState<{ f: File; c?: Calidad }>()
  const elegir = async (f: File) => {
    if (video) return onFoto(f)
    setRevision({ f })
    const c = await analizarSeguro(f)
    if (c.ok) { setRevision(undefined); onFoto(f) } else setRevision({ f, c })
  }
  const entrada = (txt: React.ReactNode, cls: string) => (
    <label className={cls}>{txt}
      {/* Sin `capture`: el móvil ofrece Cámara o Galería/Archivos (para subir fotos ya hechas). */}
      <input type="file" accept={video ? 'video/*' : 'image/*'} hidden
        onChange={e => { const f = e.target.files?.[0]; if (f) elegir(f); e.target.value = '' }} />
    </label>
  )
  if (revision && !revision.c) return <p className="cargando">{t('analizando')}</p>
  if (revision?.c?.problema) return (
    <div className="calidad">
      <img className="previa" src={URL.createObjectURL(revision.f)} />
      <p>⚠ {t(revision.c.problema)}</p>
      {entrada(t('repetir'), 'foto')}
      <button className="secundario" onClick={() => { const f = revision.f; setRevision(undefined); onFoto(f) }}>{t('usarIgual')}</button>
    </div>
  )
  return entrada(texto, className)
}

export const medidaTexto = (d: DatosNeumatico) =>
  d.ancho_mm ? `${d.ancho_mm}/${d.perfil_pct} ${d.construccion ?? 'R'}${d.llanta_pulgadas} ${d.indice_carga ?? ''}${d.codigo_velocidad ?? ''}`.trim() : ''
const dotTexto = (d: DatosNeumatico) =>
  d.dot?.semana && d.dot.anyo ? `${String(d.dot.semana).padStart(2, '0')}${String(d.dot.anyo % 100).padStart(2, '0')}` : ''

// ---------------------------------------------------------------- captura (1 pantalla por neumático)
function PasoCaptura({ pos, n, onFlanco, onBanda, onSiguiente }: {
  pos: Posicion; n: Neum; onFlanco: (f: File) => void; onBanda: (fs: File[]) => void; onSiguiente: () => void
}) {
  const [hecho, setHecho] = useState({ flanco: !!n.fotoFlanco || n.procDatos === 'ok', banda: n.fotosBanda > 0 || n.procProf === 'ok' })
  // Autoavance: con las dos fotos hechas, pasa solo al siguiente neumático.
  useEffect(() => {
    if (!(hecho.flanco && hecho.banda)) return
    const tm = setTimeout(onSiguiente, 700)
    return () => clearTimeout(tm)
  }, [hecho.flanco, hecho.banda])
  return (
    <section>
      <span className="etiqueta">{pos} · {POSICIONES.indexOf(pos) + 1}/4</span>
      <h2>{nombrePos(pos)}</h2>
      <p className="ayuda">{t('ayudaCaptura')}</p>
      <Foto className={'foto flanco ' + (hecho.flanco ? 'ok' : '')} onFoto={f => { onFlanco(f); setHecho(h => ({ ...h, flanco: true })) }}
        texto={<><span className="icono">{hecho.flanco ? '✓' : '1'}</span>{t('fotoFlanco')}<small>{t('ayudaFlancoCorta')}</small></>} />
      <h3>2 · {t('dibujoMoneda')}</h3>
      {hecho.banda
        ? <p className="lectura valido">✓ {t('n3Hecho')}</p>
        : <CapturaN3 Foto={Foto} onFotos={fs => { onBanda(fs); setHecho(h => ({ ...h, banda: true })) }} />}
      {hecho.flanco && hecho.banda
        ? <p className="cargando">{t('siguienteNeum')}</p>
        : <button className="secundario" onClick={onSiguiente}>{t('saltarNeum')}</button>}
    </section>
  )
}

// ---------------------------------------------------------------- revisión de los 4 neumáticos
function PasoRevision({ neums, cambiar, onOk }: { neums: Neums; cambiar: (p: Posicion, c: Partial<Neum>) => void; onOk: () => void }) {
  const [editando, setEditando] = useState<Posicion>()
  const pendientes = POSICIONES.filter(p => neums[p].procDatos === 'pend' || neums[p].procProf === 'pend').length
  const modelo = POSICIONES.map(p => neums[p].datos).find(d => d && medidaTexto(d))
  const sinMedida = POSICIONES.filter(p => !neums[p].datos || !medidaTexto(neums[p].datos!))
  const faltan = POSICIONES.filter(p => minMm(neums[p].prof) == null)
  return (
    <section>
      <span className="etiqueta">{t('revisa')}</span>
      <h2>{t('revisaTitulo')}</h2>
      <p className="ayuda">{pendientes ? `${t('procesando')} (${pendientes})…` : t('revisaAyuda')}</p>
      {faltan.length > 0 && !pendientes && <p className="error">⚠ {t('faltanDatos')} {faltan.join(', ')}</p>}
      {modelo && sinMedida.length > 0 && sinMedida.length < 4 &&
        <button className="secundario" onClick={() => sinMedida.forEach(p => cambiar(p, { datos: { ...modelo, dot: null, origen: 'manual', avisos: [], confianza: 1 } }))}>
          {t('copiarMedida')} ({medidaTexto(modelo)})</button>}
      {POSICIONES.map(p => editando === p
        ? <Editor key={p} pos={p} n={neums[p]} onGuardar={c => { cambiar(p, c); setEditando(undefined) }} onCancelar={() => setEditando(undefined)} />
        : <TarjetaNeum key={p} pos={p} n={neums[p]} onEditar={() => setEditando(p)} />)}
      <button className="principal" disabled={!!editando} onClick={onOk}>{t('continuar360')}</button>
    </section>
  )
}

function TarjetaNeum({ pos, n, onEditar }: { pos: Posicion; n: Neum; onEditar: () => void }) {
  const est = estadoNeum(n); const mm = minMm(n.prof)
  const zonas = n.prof ? ZONAS.map(z => n.prof!.profundidad_mm[z]?.toFixed(1) ?? '–').join(' · ') : ''
  const avisos = [...(n.datos?.avisos ?? []), ...(n.prof?.avisos ?? [])]
  return (
    <div className="rev" onClick={onEditar}>
      <div className="rev-cab">
        <b>{pos}</b> <span className="rev-nombre">{nombrePos(pos)}</span>
        {est ? <span className="pill" style={{ background: COLOR[est], color: COLOR_TEXTO[est] }}>{textoEstado(est)} · {mm!.toFixed(1)} mm</span>
          : n.procProf === 'pend' ? <span className="pill gris">⏳</span> : <span className="pill gris">{t('falta')}</span>}
      </div>
      <div className="rev-linea">
        <span>{n.procDatos === 'pend' ? '⏳ ' + t('leyendo') : n.datos && medidaTexto(n.datos) ? medidaTexto(n.datos) : <i>{t('sinMedida')}</i>}
          {n.datos?.dot?.anyo ? ` · DOT ${dotTexto(n.datos)}` : ''}</span>
        {n.datos && <Confianza c={n.datos.confianza} origen={n.datos.origen} />}
      </div>
      {n.datos?.motor_usado && <MotorInsignia d={n.datos} />}
      <div className="rev-linea">
        <span>{n.procProf === 'pend' ? '⏳ ' + t('midiendo') : zonas ? `${zonas} mm` : <i>{t('sinDibujo')}</i>}</span>
        {n.prof && <Confianza c={n.prof.confianza} origen={n.prof.origen} />}
      </div>
      {n.prof && <Anotada p={n.prof} />}
      {(n.procDatos === 'error' || n.procProf === 'error') && <p className="error">⚠ {t('errorRed')}</p>}
      <Avisos a={avisos} />
      <span className="rev-editar">✏️ {t('editar')}</span>
    </div>
  )
}

function Editor({ pos, n, onGuardar, onCancelar }: { pos: Posicion; n: Neum; onGuardar: (c: Partial<Neum>) => void; onCancelar: () => void }) {
  const d0 = n.datos
  const [medida, setMedida] = useState(d0 ? medidaTexto(d0) : '')
  const [dot, setDot] = useState(d0 ? dotTexto(d0) : '')
  const [mm, setMm] = useState<Record<string, string>>(Object.fromEntries(ZONAS.map(z => [z, n.prof?.profundidad_mm[z]?.toFixed(1) ?? ''])))
  // La medida escrita se valida con el N1 mientras se escribe.
  const igualAuto = !!d0 && medida === medidaTexto(d0) && dot === dotTexto(d0)
  const [manual, setManual] = useState<DatosNeumatico>()
  useEffect(() => {
    setManual(undefined)
    if (igualAuto || !medida.trim()) return
    let vivo = true
    const tm = setTimeout(() => {
      api.interpretar(`${medida}${dot.trim() ? ' DOT ' + dot.trim() : ''}`)
        .then(r => { if (vivo) setManual({ ...r, origen: 'manual' }) }, e => console.error(e))
    }, 400)
    return () => { vivo = false; clearTimeout(tm) }
  }, [medida, dot, igualAuto])
  const num = (s: string) => (s.trim() === '' ? null : Number(s.replace(',', '.')))
  const mmCambiado = !n.prof || ZONAS.some(z => num(mm[z]) !== n.prof!.profundidad_mm[z])
  const guardar = () => {
    const c: Partial<Neum> = {}
    if (!igualAuto && manual) { c.datos = manual; c.procDatos = 'ok' }
    if (mmCambiado && ZONAS.some(z => num(mm[z]) != null)) {
      c.prof = { posicion: pos, profundidad_mm: { interior: num(mm.interior), centro: num(mm.centro), exterior: num(mm.exterior) },
        confianza: 1, origen: 'manual', avisos: [] }
      c.procProf = 'ok'
    }
    onGuardar(c)
  }
  const prov = { posicion: pos, profundidad_mm: { interior: num(mm.interior), centro: num(mm.centro), exterior: num(mm.exterior) }, confianza: 1, origen: 'manual' as const, avisos: [] }
  const est = estadoPorMm(minMm(prov))
  return (
    <div className="rev editando">
      <div className="rev-cab"><b>{pos}</b> <span className="rev-nombre">{nombrePos(pos)}</span></div>
      {n.fotoFlanco?.startsWith('blob:') && <img className="previa" src={n.fotoFlanco} />}
      <label>{t('medida')}<input value={medida} placeholder="205/55 R16 91V" onChange={e => setMedida(e.target.value)} /></label>
      <label>{t('dotLabel')}<input value={dot} placeholder="3423" inputMode="numeric" maxLength={4} onChange={e => setDot(e.target.value)} /></label>
      {!igualAuto && manual && <Entendido d={manual} />}
      <div className="zonas">{ZONAS.map(z => (
        <label key={z}>{t(z)}<input inputMode="decimal" value={mm[z]} placeholder="mm" onChange={e => setMm({ ...mm, [z]: e.target.value })} /></label>))}</div>
      {est && <div className="semaforo" style={{ background: COLOR[est], color: COLOR_TEXTO[est] }}>{textoEstado(est)} · {minMm(prov)?.toFixed(1)} mm</div>}
      <div className="fila2">
        <button className="secundario" onClick={onCancelar}>{t('cancelar')}</button>
        <button className="principal" onClick={guardar}>{t('guardar')}</button>
      </div>
    </div>
  )
}

export function MotorInsignia({ d }: { d: DatosNeumatico }) {
  // D-019: el motor no se ve por defecto; un icono discreto y el detalle al tocarlo.
  const local = d.motor_usado === 'local'
  const tiempo = d.tiempo_s ?? d.segundos
  return <details className={'insignia ' + (local ? 'local' : 'nube')} onClick={e => e.stopPropagation()}>
    <summary aria-label={t('verMotor')}>{local ? '🖥' : '☁'}</summary>
    {local ? t('motorLocal') : t('motorNube') + ` (${d.motor_usado})`} · {(d.coste_estimado_eur ?? 0).toFixed(4).replace('.', ',')} €
    {tiempo != null && ` · ${tiempo.toFixed(1)} s`}</details>
}

/** Imagen anotada del N3 (cómo se ha medido) y su explicación, si el N3 la devuelve. */
export function Anotada({ p }: { p: Profundidad }) {
  const imgs = p.anotadas?.length ? p.anotadas : p.anotada ? [p.anotada] : []
  if (!imgs.length && !p.explicacion) return null
  const src = (x: string) => x.startsWith('data:') || x.startsWith('/') ? x : '/' + x
  return (
    <div className="anotada" onClick={e => e.stopPropagation()}>
      {imgs.map((x, i) => <img key={i} src={src(x)} alt="" />)}
      {p.explicacion && <p className="ayuda">{p.explicacion}</p>}
    </div>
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

// ---------------------------------------------------------------- vuelta 360°
const LADOS = ['delante', 'izquierda', 'derecha', 'detras'] as const

export function PasoVideo({ onOk, titulo, textoOk, clave = 'video' }: { onOk: (d: DanoFicha[]) => void; titulo?: string; textoOk?: string; clave?: string }) {
  const [danos, setDanos] = useState<DanoFicha[] | undefined>(() => cargar<DanoFicha[] | undefined>(clave, undefined))
  useEffect(() => { guardar(clave, danos) }, [danos])
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState<string>()
  const [nuevo, setNuevo] = useState('')
  const [lado, setLado] = useState<typeof LADOS[number]>('delante')
  const [avisos, setAvisos] = useState<string[]>([])
  const [grabadora, setGrabadora] = useState(false)
  const video = async (f: File) => {
    setError(undefined); setAvisos([])
    const mb = f.size / 1e6
    if (mb > api.MAX_VIDEO_MB) { setError(t('videoGrande').replace('{mb}', mb.toFixed(0)) + (puedeGrabar() ? ' ' + t('pruebaApp') : '')); return }
    setCargando(true)
    try {
      const res = await api.detectarDanos(f)
      const r = res.danos.map((d, i) => ({ ...d, id: i + 1 })) as DanoFicha[]
      setDanos(r); setAvisos(res.avisos ?? [])
      // Fotos de cada daño, sacadas del propio vídeo en el móvil
      for (const d of r) if (d.timestamp_s != null) {
        const m = await fotograma(f, d.timestamp_s)
        if (m) setDanos(prev => prev?.map(x => x.id === d.id ? { ...x, miniatura: m } : x))
      }
    } catch (e) { setError(textoError(e)) } finally { setCargando(false) }
  }
  const lista = danos ?? []
  const anadir = () => {
    setDanos([...lista, { id: Math.max(0, ...lista.map(x => x.id)) + 1, lado, pieza: 'otra', tipo: 'otro', descripcion: nuevo, confianza: 1 }])
    setNuevo('')
  }
  return (
    <section>
      <span className="etiqueta">{t('carroceria')}</span>
      <h2>{titulo ?? t('vuelta')}</h2>
      <p className="ayuda">{t('ayudaVideo')}</p>
      {grabadora
        ? <Grabadora onVideo={f => { setGrabadora(false); video(f) }} onCancelar={() => setGrabadora(false)} />
        : <>
          <Foto video texto={t('grabar')} onFoto={video} />
          {puedeGrabar() && <button className="secundario" onClick={() => setGrabadora(true)}>{t('grabarApp')}</button>}
          {api.MOCK && <button className="secundario" onClick={() => video(new File([], 'ejemplo.mp4', { type: 'video/mp4' }))}>🧪 {t('datosEjemplo')}</button>}
        </>}
      {cargando && <p className="cargando">{t('buscando')}</p>}
      {error && <p className="error">⚠ {error}</p>}
      <Avisos a={avisos} />
      {danos && <>
        <h3>{t('ficha')}</h3>
        <Coche danos={lista} />
        {lista.length === 0 && <p className="ayuda">{t('sinDanos')}</p>}
      </>}
      <ListaDanos danos={lista} onBorrar={id => setDanos(lista.filter(x => x.id !== id))} />
      <div className="lados">{LADOS.map(l =>
        <button key={l} className={l === lado ? 'activo' : ''} onClick={() => setLado(l)}>{t(l)}</button>)}</div>
      <div className="fila">
        <input value={nuevo} placeholder={t('anadirDano')} onChange={e => setNuevo(e.target.value)} />
        <button className="secundario" disabled={!nuevo} onClick={anadir}>+</button>
      </div>
      <button className="principal" onClick={() => onOk(lista)}>{cargando ? t('sinEsperar') : danos ? (textoOk ?? t('verInforme')) : t('saltar')}</button>
    </section>
  )
}

export function textoError(e: unknown): string {
  const m = (e as Error)?.message
  console.error(e)
  return m === 'timeout' ? t('errTimeout') : m === 'grande' ? t('errGrande') : t('errorRed')
}

// ---------------------------------------------------------------- informe
function PasoInforme({ veh, danos, seg, onNueva }: { veh: Vehiculo; danos: DanoFicha[]; seg: number; onNueva: () => void }) {
  const [inf, setInf] = useState<Informe>()
  const [error, setError] = useState<string>()
  const [qr, setQr] = useState<{ url: string; img: string }>()
  const lang = idioma()
  const clave = JSON.stringify(veh)   // se recalcula si llegan resultados pendientes
  const pedir = () => { setError(undefined); api.informe({ ...veh, idioma: lang }).then(setInf, e => setError(textoError(e))) }
  useEffect(() => { setQr(undefined); pedir() }, [clave, lang])
  // Ficha de entrada guardada en el navegador para comparar en la salida
  const fechaEntrada = useRef(new Date().toISOString()).current
  useEffect(() => { guardarFicha({ matricula: veh.matricula, fecha: fechaEntrada, danos }) }, [danos])
  if (error) return <section><p className="error">⚠ {error}</p><button className="principal" onClick={pedir}>{t('reintentar')}</button></section>
  if (!inf) return <section><p className="cargando">{t('preparando')}</p></section>
  const datos: InformeCompartido = {
    matricula: veh.matricula, fecha: new Date().toISOString(), seg,
    medidas: Object.fromEntries(POSICIONES.map(p => [p, veh.neumaticos[p]?.datos ? medidaTexto(veh.neumaticos[p]!.datos!) : ''])),
    inf, danos: danos.map(({ id, lado, descripcion, pieza, gravedad, miniatura }) => ({ id, lado, descripcion, pieza, gravedad, miniatura })),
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
      {recs.length > 0 && <div className="recomendacion">{recs.map(r =>
        <p key={r.codigo} className={r.prioridad}>{t('recomendacion')} {r.texto}</p>)}</div>}
      {x.danos.length > 0 && <>
        <h3>{t('ficha')}</h3>
        <Coche danos={x.danos} />
        <ListaDanos danos={x.danos} />
      </>}
      <p className="pie">RODI MOTOR SERVICES · {t('pieInforme')}</p>
    </section>
  )
}

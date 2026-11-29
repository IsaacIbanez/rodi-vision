import { useEffect, useRef, useState } from 'react'
import * as api from './api'
import { estadoPorMm, minMm } from './reglas'
import { POSICIONES, ZONAS } from './types'
import { idioma, nombrePos, setIdioma, t, textoEstado, traducirAviso, type Idioma } from './i18n'
import type { DatosNeumatico, Estado as TEstado, Informe, Posicion, Profundidad, Vehiculo, Zona } from './types'
import { analizarSeguro, type Calidad } from './calidad'
import QRCode from 'qrcode'
import { crearEnlace, leerEnlace, type InformeCompartido } from './enlace'
import { Coche, CocheEspera, ListaDanos, Relieve, type DanoFicha } from './ficha'
import { Grabadora, puedeGrabar } from './grabadora'
import { guardarFicha } from './fichas'
import { Salida } from './salida'
import { CapturaN3 } from './capturaN3'
import { MedidaN3 } from './medidaN3'
import { borrarSesion, cargar, guardar } from './sesion'
import { lanzarN5, olvidarN5, trabajoN5, useFusionN5, useSegundos, type TrabajoN5 } from './fondoN5'
import { Aviso, Barra, Cabecera, Esquina, Estado, ICONO_ESTADO, Icono, Pasos, Planta, Procesando, Zonas, mmTexto, type FasePaso } from './ui'
import { Visor, puedeVisor, type DatosVisor } from './visor'
import { BotonJson, SeccionJson } from './jsonVista'
import './styles.css'

// Flujo rápido (< 3 min): una pantalla por neumático con las dos fotos; la IA trabaja en
// segundo plano mientras el recepcionista sigue, y al final se revisa todo en una pantalla.
// El marcado sigue el diseño de docs/DISENO.md (componentes en ./ui, clases rv-*).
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
  procDot?: Proc | 'sin'   // T-188: second close-up photo of the DOT only
  fotoFlanco?: string; fotosBanda: number
  repetirEscaneo?: string   // T-182 D: the Face ID scan was not good enough → its reason, no number shown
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

/** Tyre age for the report: "< 1 any", "1 any", "6 anys" (was "0 anys" / "1 anys"). */
const edadTexto = (e: number) => { const a = Math.floor(e); return a < 1 ? t('menosAnyo') : a === 1 ? `1 ${t('anyo')}` : `${a} ${t('anyos')}` }

export default function App() {
  const [compartido, setCompartido] = useState<InformeCompartido | null>()
  useEffect(() => { leerEnlace().then(setCompartido) }, [])
  if (compartido === undefined) return null
  if (compartido) return (
    <div className="app rv rv-lavado">
      <header className="rv-cabecera"><span className="rv-marca"><b>RODI</b> VISION</span></header>
      <VistaInforme x={compartido} />
      <section className="rv-seccion rv-fija no-print">
        <button className="rv-boton secundario" onClick={() => window.print()}><Icono n="imprimir" />{t('imprimir')}</button>
      </section>
    </div>)
  return <Asistente />
}

// Al recargar (Android descarta la pestaña al abrir la cámara), las peticiones que estaban en
// marcha se han perdido: ese neumático se marca para repetir la foto.
function restaurarNeums(n: Neums): Neums {
  return Object.fromEntries(POSICIONES.map(p => {
    const x = { ...n[p] }
    if (x.procDatos === 'pend') { x.procDatos = undefined; x.fotoFlanco = undefined }
    if (x.procDot === 'pend') x.procDot = undefined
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
  const n5 = useFusionN5('video', f => setDanos(prev => f(prev) ?? []))
  const [, setLang] = useState(idioma())
  const [modoSalida, setModoSalida] = useState(s0.modoSalida ?? false)
  const [modoN3, setModoN3] = useState(false)
  const [ajustes, setAjustes] = useState(false)
  const [motor, setMotor] = useState(api.motorN2())
  useEffect(() => { guardar('asistente', { paso, inicio, fin, matricula, neums, danos, modoSalida }) },
    [paso, inicio, fin, matricula, neums, danos, modoSalida])

  // Botón «atrás» del móvil: cada pantalla es una entrada del historial, así que atrás vuelve a la
  // pantalla anterior en vez de salir de la web.
  const restaurando = useRef(false)
  const vistaActual = useRef('')
  useEffect(() => {
    const vista = { paso, modoSalida, modoN3, ajustes }
    vistaActual.current = JSON.stringify(vista)
    if (restaurando.current) { restaurando.current = false; return }
    const previa = history.state?.vista
    if (JSON.stringify(previa) === JSON.stringify(vista)) return
    if (previa) history.pushState({ vista }, '')
    else history.replaceState({ vista }, '')
  }, [paso, modoSalida, modoN3, ajustes])
  useEffect(() => {
    const alVolver = (e: PopStateEvent) => {
      const v = e.state?.vista
      if (!v || JSON.stringify(v) === vistaActual.current) return
      restaurando.current = true
      setPaso(v.paso); setModoSalida(v.modoSalida); setModoN3(v.modoN3); setAjustes(!!v.ajustes)
    }
    addEventListener('popstate', alVolver)
    return () => removeEventListener('popstate', alVolver)
  }, [])

  useEffect(() => { const i = setInterval(() => setAhora(Date.now()), 500); return () => clearInterval(i) }, [])
  const seg = inicio ? Math.max(0, Math.floor(((fin ?? ahora) - inicio) / 1000)) : 0
  const avanzar = () => setPaso(p => { const s = siguiente(p); if (s.k === 'informe') setFin(Date.now()); return s })
  const cambiar = (pos: Posicion, c: Partial<Neum>) => setNeums(n => ({ ...n, [pos]: { ...n[pos], ...c } }))
  const cambiarIdioma = (i: Idioma) => { setIdioma(i); setLang(i) }

  // Llamadas a la IA en segundo plano
  // T-158: one token per wheel and read kind. An answer is applied only if it is still the LATEST request of that
  // wheel (a retake makes the older answer stale) and of this reception (`nueva()` clears every token, so a late
  // answer of the previous car never lands on the next one).
  const peticiones = useRef<Record<string, number>>({}).current
  const contador = useRef(0)
  const nuevaPeticion = (clave: string) => { const n = ++contador.current; peticiones[clave] = n; return n }
  const vigente = (clave: string, n: number) => peticiones[clave] === n
  const lanzarFlanco = (pos: Posicion, f: File) => {
    const clave = `${pos}:flanco`, n = nuevaPeticion(clave)
    cambiar(pos, { fotoFlanco: URL.createObjectURL(f), procDatos: 'pend', procDot: undefined })
    api.leerFlanco(f).then(
      r => { if (vigente(clave, n)) cambiar(pos, { datos: r, procDatos: 'ok' }) },
      e => { console.error(e); if (vigente(clave, n)) cambiar(pos, { procDatos: 'error' }) })
  }
  // T-188: close-up DOT photo. Same /api/n2 reading; only the DOT fields are taken, the size already read stays.
  const lanzarDot = (pos: Posicion, f: File) => {
    const clave = `${pos}:dot`, n = nuevaPeticion(clave)
    cambiar(pos, { procDot: 'pend' })
    api.leerFlanco(f).then(
      r => {
        if (!vigente(clave, n)) return
        setNeums(ns => {
          const d = ns[pos].datos
          if (!d || !r.dot?.anyo) return { ...ns, [pos]: { ...ns[pos], procDot: 'sin' } }
          const avisos = [...(d.avisos ?? []).filter(a => !/DOT/i.test(a)), ...(r.avisos ?? []).filter(a => /años|anys/i.test(a))]
          const datos = { ...d, dot: r.dot, dot_fecha: r.dot_fecha, dot_completo: r.dot_completo, avisos,
            acuerdo: d.acuerdo && r.acuerdo ? { ...d.acuerdo, dot: r.acuerdo.dot } : d.acuerdo }
          return { ...ns, [pos]: { ...ns[pos], datos, procDot: 'ok' } }
        })
      },
      e => { console.error(e); if (vigente(clave, n)) cambiar(pos, { procDot: 'error' }) })
  }
  const fotosBanda = useRef<Partial<Record<Posicion, File[]>>>({}).current
  // D-030: the tread photo is the wear-indicator photo; it is sent as `testigo` with its
  // groove so /api/n3 measures by proportion with the 1.6 mm indicator (TWI method only).
  const lanzarBanda = (pos: Posicion, fs: File[], testigo?: File, estria?: Zona, escaneo?: object, apoyado?: boolean) => {
    const clave = `${pos}:banda`, n = nuevaPeticion(clave)
    fotosBanda[pos] = fs
    cambiar(pos, { fotosBanda: fs.length, procProf: 'pend' })
    api.medir(fs, pos, testigo ?? fs[0], estria, escaneo, apoyado).then(
      r => {
        if (!vigente(clave, n)) return
        // T-182 D (tof): `repetir` = not a measurement → keep no depth, show the reason and "scan again"
        const rr = r as typeof r & { repetir?: boolean; repetir_motivo?: string }
        if (rr.repetir) cambiar(pos, { prof: undefined, procProf: 'ok', repetirEscaneo: rr.repetir_motivo || rr.avisos?.[0] || t('n3RepetirEscaneo') })
        else cambiar(pos, { prof: r, procProf: 'ok', repetirEscaneo: undefined })
      },
      e => { console.error(e); if (vigente(clave, n)) cambiar(pos, { procProf: 'error' }) })
  }

  const veh: Vehiculo = {
    matricula,
    neumaticos: Object.fromEntries(POSICIONES.map(p => [p, { datos: neums[p].datos, profundidad: neums[p].prof }])),
  }
  const nueva = () => {
    olvidarN5('video')
    Object.keys(peticiones).forEach(k => delete peticiones[k])   // T-158: late tyre answers are now stale
    setMatricula(''); setNeums(neumsVacios()); setDanos([]); POSICIONES.forEach(p => delete fotosBanda[p])
    setInicio(undefined); setFin(undefined); setPaso({ k: 'inicio' }); setModoSalida(false); setModoN3(false); setAjustes(false)
    borrarSesion()
  }

  // Pasos: un neumático ya fotografiado cuya lectura sigue en marcha se ve «procesando» (D-017)
  const n = numPaso(paso)
  const pasos = [t('inicio'), 'DI', 'DD', 'TI', 'TD', t('revisa'), '360°', t('informe')].map((nombre, i) => {
    const pos = POSICIONES[i - 1] as Posicion | undefined
    const calculando = !!pos && (neums[pos].procDatos === 'pend' || neums[pos].procProf === 'pend')
    const fase: FasePaso = i === n ? 'actual' : i > n ? 'pendiente' : calculando ? 'procesando' : 'hecho'
    return { nombre, fase, semaforo: pos ? estadoNeum(neums[pos]) : null }
  })
  const recepcion = !modoSalida && !modoN3 && !ajustes

  return (
    <div className="app rv rv-lavado" data-lavado={recepcion && paso.k === 'revision' ? peorDe(neums)?.estado : undefined}>
      <Cabecera seg={seg} mock={api.MOCK}
        textos={{ inicio: t('irInicio'), reiniciar: t('reiniciar'), ajustes: t('ajustes') }}
        onInicio={() => { setPaso({ k: 'inicio' }); setModoSalida(false); setModoN3(false); setAjustes(false) }}
        onReiniciar={() => { if (confirm(t('confirmReiniciar'))) nueva() }}
        onAjustes={() => setAjustes(true)} />
      {recepcion && <Pasos pasos={pasos} etiqueta={t('pasos')} />}

      {ajustes && <PantallaAjustes motor={motor} onMotor={m => { api.setMotorN2(m); setMotor(m) }} onIdioma={cambiarIdioma} onCerrar={() => setAjustes(false)} />}
      {!ajustes && modoSalida && <Salida onSalir={nueva} />}
      {!ajustes && modoN3 && <MedidaN3 onSalir={nueva} />}
      {recepcion && paso.k === 'inicio' && <>
        <section className="rv-seccion">
          <span className="rv-etiqueta">{t('recepcion')}</span>
          <h2 className="rv-titulo">{t('nueva')}</h2>
          <p className="rv-ayuda">{t('intro')}</p>
          <label className="rv-campo">{t('matricula')}
            <span className="rv-matricula"><input value={matricula} placeholder="1234 ABC" autoCapitalize="characters" autoComplete="off"
              onChange={e => setMatricula(e.target.value.toUpperCase().replace(/\s/g, ''))} /></span>
          </label>
          {/* D-047: entry/exit comparison stays reachable, as a small link (clean start screen, D-046) */}
          <button className="rv-boton enlace" onClick={() => setModoSalida(true)}>{t('irSalidaCorto')}</button>
        </section>
        <Barra><button className="rv-boton principal" onClick={() => { setInicio(Date.now()); avanzar() }}>{t('empezar')}<Icono n="flecha" /></button></Barra>
      </>}
      {recepcion && paso.k === 'captura' && <PasoCaptura key={paso.pos} pos={paso.pos} n={neums[paso.pos]} neums={neums} onFlancoDe={lanzarFlanco} onDotDe={lanzarDot}
        onFlanco={f => lanzarFlanco(paso.pos, f)} onBanda={(f, t, e, x, a) => lanzarBanda(paso.pos, f, t, e, x, a)} onSiguiente={avanzar} />}
      {recepcion && paso.k === 'revision' && <PasoRevision neums={neums} cambiar={cambiar} onOk={avanzar} onFlancoDe={lanzarFlanco} onDotDe={lanzarDot} />}
      {recepcion && paso.k === 'video' && <PasoVideo onOk={d => { setDanos(d); avanzar() }} />}
      {recepcion && paso.k === 'informe' && <PasoInforme veh={veh} danos={danos} seg={seg} n5={n5} onNueva={nueva} onIdioma={cambiarIdioma} />}
    </div>
  )
}

const estadoNeum = (n: Neum) => estadoPorMm(minMm(n.prof))
const GRAVEDAD: TEstado[] = ['ilegal', 'cambiar', 'planificar', 'correcto']
/** The worst tyre (lowest mm) when it is not "correcto": it colours the wash and gets the solid card. */
function peorDe(neums: Neums): { pos: Posicion; estado: TEstado } | undefined {
  const xs = POSICIONES.map(p => ({ pos: p, mm: minMm(neums[p].prof), estado: estadoNeum(neums[p]) }))
    .filter((x): x is { pos: Posicion; mm: number; estado: TEstado } => x.mm != null && x.estado != null)
  const peor = xs.sort((a, b) => a.mm - b.mm)[0]
  return peor && peor.estado !== 'correcto' ? peor : undefined
}
const datosVisor = (pos: Posicion, consejo: string, nota?: string): DatosVisor => ({
  titulo: nombrePos(pos), sub: t('ruedaDe').replace('{n}', String(POSICIONES.indexOf(pos) + 1)), consejo, nota, paso: POSICIONES.indexOf(pos),
})

// T-151: the sidewall photo gave no size and Level 2 asks for a retake (T-150). A manual entry closes it.
const pideRepetir = (n: Neum) => n.procDatos !== 'pend' && !!n.datos?.repetir && n.datos.origen !== 'manual' && !medidaTexto(n.datos)
const MOTIVO_REPETIR = { demasiado_lejos: 'repLejos', borrosa: 'repBorrosa', oscura: 'repOscura', sin_texto: 'repSinTexto' } as const
const textoRepetir = (n: Neum) => {
  const m = n.datos?.motivo_repetir
  return m && MOTIVO_REPETIR[m] ? t(MOTIVO_REPETIR[m]) : n.datos?.avisos?.[0] ? traducirAviso(n.datos.avisos[0]) : t('repLejos')
}
/** Retake prompts for the sidewall photos that came back unreadable, on any wheel (results arrive in the background). */
function AvisosRepetir({ neums, posiciones, onFlanco }: { neums: Neums; posiciones: Posicion[]; onFlanco: (p: Posicion, f: File) => void }) {
  const lista = posiciones.filter(p => pideRepetir(neums[p]))
  if (!lista.length) return null
  return <>{lista.map(p =>
    <Aviso key={p} tipo="error" icono="camara">
      <p><b>{p} · {nombrePos(p)}</b>: {textoRepetir(neums[p])}</p>
      <Foto className="rv-boton secundario" texto={<><Icono n="camara" />{t('repetirFlanco')}</>} onFoto={f => onFlanco(p, f)}
        visor={datosVisor(p, t('visorFlanco'), t('ayudaFlancoCorta'))} />
      <p className="rv-ayuda">{t('repManual')}</p>
    </Aviso>)}</>
}

// T-188: the size was read but not the DOT date. The full DOT (week + year) is stamped on ONE sidewall only,
// so offer a close-up photo of the DOT (either side); its date is merged into the same wheel.
const faltaDot = (n: Neum) => n.procDatos === 'ok' && !!n.datos && n.datos.origen !== 'manual' && !!medidaTexto(n.datos) && !n.datos.dot?.anyo
function AvisosDot({ neums, posiciones, onDot }: { neums: Neums; posiciones: Posicion[]; onDot: (p: Posicion, f: File) => void }) {
  const lista = posiciones.filter(p => faltaDot(neums[p]) || neums[p].procDot === 'pend')
  if (!lista.length) return null
  return <>{lista.map(p => {
    const n = neums[p]
    return <Aviso key={p} icono="camara">
      <p><b>{p} · {nombrePos(p)}</b>: {t('dotFalta')}</p>
      {n.procDot === 'pend' ? <Procesando>{t('leyendo')}</Procesando> : <>
        <p className="rv-ayuda">{n.procDot === 'sin' ? t('dotOtraVez') : n.procDot === 'error' ? t('errorRed') : t('dotPista')}</p>
        <Foto className="rv-boton secundario" texto={<><Icono n="camara" />{t('fotoDot')}</>} onFoto={f => onDot(p, f)}
          visor={datosVisor(p, t('dotPista'))} />
      </>}
    </Aviso>
  })}</>
}

// ---------------------------------------------------------------- ajustes (D-019)
const IDIOMAS: [Idioma, string][] = [['ca', 'Català'], ['es', 'Castellano']]
const AYUDA_MOTOR = { local: 'motorAyuda_local', barato: 'motorAyuda_barato', auto: 'motorAyuda_auto', completo: 'motorAyuda_barato' } as const

function SelectorIdioma({ onIdioma, etiqueta }: { onIdioma: (i: Idioma) => void; etiqueta?: string }) {
  return (
    <div className="rv-segmentos" role="group" aria-label={etiqueta}>
      {IDIOMAS.map(([id, nombre]) => <button key={id} aria-pressed={id === idioma()} onClick={() => onIdioma(id)}>{nombre}</button>)}
    </div>
  )
}

/** Idioma y motor de lectura del flanco. El motor no se enseña en las pantallas de trabajo. */
function PantallaAjustes({ motor, onMotor, onIdioma, onCerrar }: {
  motor: api.MotorN2; onMotor: (m: api.MotorN2) => void; onIdioma: (i: Idioma) => void; onCerrar: () => void
}) {
  return <>
    <section className="rv-seccion">
      <h2 className="rv-titulo">{t('ajustes')}</h2>
      <div className="rv-campo">{t('idiomaLabel')}<SelectorIdioma onIdioma={onIdioma} /></div>
      <div className="rv-campo">{t('motorN2')}
        <div className="rv-segmentos" role="group">
          {(['local', 'barato', 'auto'] as const).map(m =>
            <button key={m} aria-pressed={m === motor} onClick={() => onMotor(m)}>{t(`motor_${m}`)}</button>)}
        </div>
        <p className="rv-ayuda rv-normal">{t(AYUDA_MOTOR[motor])}</p>
      </div>
      <Aviso tipo="info">{t('ajustesInfo')}</Aviso>
    </section>
    <Barra><button className="rv-boton principal" onClick={onCerrar}>{t('hecho')}</button></Barra>
  </>
}

// ---------------------------------------------------------------- piezas compartidas
function Confianza({ c, origen }: { c: number; origen: string }) {
  if (origen === 'manual') return <span className="rv-chip"><Icono n="lapiz" t="s" />{t('manual')}</span>
  const nivel = c >= 0.8 ? 'alta' : c >= 0.5 ? 'media' : 'baja'
  return <span className={'rv-chip ' + nivel}>{Math.round(c * 100)}%</span>
}
/** Avisos de una lectura o del informe, uno debajo de otro. */
export function Avisos({ a }: { a: string[] }) {
  return a.length ? <ul className="rv-notas">{a.map(x => <li key={x}><Icono n="alerta" t="s" /><span>{traducirAviso(x)}</span></li>)}</ul> : null
}
/** Botón que abre la cámara. Comprueba la calidad de la foto en el móvil antes de darla por buena. */
export function Foto({ texto, onFoto, video, className = 'rv-boton oscuro', visor, auto }: { texto: React.ReactNode; onFoto: (f: File) => void; video?: boolean; className?: string; visor?: DatosVisor; auto?: boolean }) {
  const [revision, setRevision] = useState<{ f: File; c?: Calidad }>()
  const nativa = useRef<HTMLInputElement>(null)
  const conVisor = !!visor && !video && puedeVisor()
  // `auto`: the in-app camera opens by itself (iPhone has no in-app camera and needs a tap: the button stays)
  const [abierto, setAbierto] = useState(() => !!auto && conVisor)
  const elegir = async (f: File) => {
    if (video) return onFoto(f)
    setRevision({ f })
    const c = await analizarSeguro(f)
    if (c.ok) { setRevision(undefined); onFoto(f) } else setRevision({ f, c })
  }
  {/* D-022: fotos y vídeo se hacen siempre con la cámara trasera; no se ofrece la galería. */}
  const campo = <input ref={nativa} type="file" accept={video ? 'video/*' : 'image/*'} capture="environment" hidden
    onChange={e => { const f = e.target.files?.[0]; if (f) elegir(f); e.target.value = '' }} />
  // With the in-app viewfinder the button opens it; the hidden native input is its fallback (one tap inside).
  const entrada = (txt: React.ReactNode, cls: string) => conVisor
    ? <>
        <button type="button" className={cls} onClick={() => setAbierto(true)}>{txt}</button>
        {campo}
        {abierto && <Visor datos={visor!} onCerrar={() => setAbierto(false)}
          onFoto={f => { setAbierto(false); elegir(f) }} onNativa={() => { setAbierto(false); nativa.current?.click() }} />}
      </>
    : <label className={cls}>{txt}{campo}</label>
  if (revision && !revision.c) return <p className="rv-ancha"><Procesando>{t('analizando')}</Procesando></p>
  if (revision?.c?.problema) return (
    <div className="rv-aviso grande rv-ancha">
      <Icono n="alerta" t="l" />
      <div className="rv-aviso-cuerpo">
        <p>{t(revision.c.problema)}</p>
        <img className="rv-previa" src={URL.createObjectURL(revision.f)} alt="" />
        {entrada(<><Icono n="camara" />{t('repetir')}</>, 'rv-boton principal')}
        <button className="rv-boton" onClick={() => { const f = revision.f; setRevision(undefined); onFoto(f) }}>{t('usarIgual')}</button>
      </div>
    </div>
  )
  return entrada(texto, className)
}

export const medidaTexto = (d: DatosNeumatico) =>
  d.ancho_mm ? `${d.ancho_mm}/${d.perfil_pct} ${d.construccion ?? 'R'}${d.llanta_pulgadas} ${d.indice_carga ?? ''}${d.codigo_velocidad ?? ''}`.trim() : ''
const dotTexto = (d: DatosNeumatico) =>
  d.dot?.semana && d.dot.anyo ? `${String(d.dot.semana).padStart(2, '0')}${String(d.dot.anyo % 100).padStart(2, '0')}` : ''

// ---------------------------------------------------------------- captura (1 pantalla por neumático)
function PasoCaptura({ pos, n, neums, onFlancoDe, onDotDe, onFlanco, onBanda, onSiguiente }: {
  pos: Posicion; n: Neum; neums: Neums; onFlancoDe: (p: Posicion, f: File) => void; onDotDe: (p: Posicion, f: File) => void; onFlanco: (f: File) => void; onBanda: (fs: File[], testigo?: File, estria?: Zona, escaneo?: object, apoyado?: boolean) => void; onSiguiente: () => void
}) {
  const [hecho, setHecho] = useState({ flanco: !!n.fotoFlanco || n.procDatos === 'ok', banda: n.fotosBanda > 0 || n.procProf === 'ok' })
  // Autoavance: con las dos fotos hechas, pasa solo al siguiente neumático.
  useEffect(() => {
    if (!(hecho.flanco && hecho.banda) || pideRepetir(n)) return   // T-151: stay while a retake is asked
    const tm = setTimeout(onSiguiente, 700)
    return () => clearTimeout(tm)
  }, [hecho.flanco, hecho.banda, pideRepetir(n)])
  const leido = n.datos ? medidaTexto(n.datos) : ''
  const [info, setInfo] = useState(false)   // Didac 06:35: the tips live behind a small "i"
  // Stable component for CapturaN3 (a new function on every render would remount it and lose its state)
  const FotoBanda = useRef((p: { texto: React.ReactNode; onFoto: (f: File) => void; className?: string }) =>
    <Foto {...p} visor={datosVisor(pos, t('visorTestigo'), t('n3Cerca'))} />).current
  return <>
    <section className="rv-seccion">
      <span className="rv-etiqueta">{pos} · {POSICIONES.indexOf(pos) + 1}/4</span>
      <h2 className="rv-titulo rv-titulo-info">{nombrePos(pos)}
        <button className="rv-icono-boton" aria-label={t('masInfo')} aria-expanded={info} onClick={() => setInfo(v => !v)}><Icono n="info" t="s" /></button></h2>
      {info && <Aviso tipo="info" icono="info">
        <p><b>{t('fotoFlanco')}</b>: {t('ayudaFlancoCorta')}</p>
        <p><b>{t('n3Escaneo')}</b>: {t('n3EscaneoSub')}</p>
      </Aviso>}
      <Foto auto={!hecho.flanco} className={'rv-captura ' + (hecho.flanco ? 'ok' : 'toca')} onFoto={f => { onFlanco(f); setHecho(h => ({ ...h, flanco: true })) }}
        visor={datosVisor(pos, t('visorFlanco'), t('ayudaFlancoCorta'))}
        texto={<>
          <span className="rv-captura-num"><Icono n={hecho.flanco ? 'check' : 'camara'} /></span>
          <span>{t('fotoFlanco')}
            <small>{!hecho.flanco ? null
              : n.procDatos === 'pend' ? <Procesando>{t('leyendo')}</Procesando>
              : leido ? <span className="rv-codigo">{leido}</span> : pideRepetir(n) ? <b>{t('repetirFlanco')}</b> : t('ayudaFlancoCorta')}</small>
          </span>
        </>} />
      <AvisosRepetir neums={neums} posiciones={[pos, ...POSICIONES.filter(p => p !== pos)]} onFlanco={onFlancoDe} />
      <AvisosDot neums={neums} posiciones={[pos]} onDot={onDotDe} />
      {hecho.banda && n.repetirEscaneo
        ? <Aviso tipo="error"><p>{traducirAviso(n.repetirEscaneo)}</p>
            <button className="rv-boton secundario" onClick={() => setHecho(h => ({ ...h, banda: false }))}>{t('tornarEscanejar')}</button></Aviso>
        : hecho.banda
        ? <Aviso tipo="ok">{t('n3Hecho')}</Aviso>
        : hecho.flanco && <CapturaN3 soloFaceId conFichero={info} Foto={FotoBanda} rueda={pos} onFotos={(fs, testigo, estria, escaneo, apoyado) => { onBanda(fs, testigo, estria, escaneo, apoyado); setHecho(h => ({ ...h, banda: true })) }} />}
    </section>
    <Barra>
      {hecho.flanco && hecho.banda && pideRepetir(n)
        ? <button className="rv-boton" onClick={onSiguiente}>{t('repSeguir')}</button>
        : hecho.flanco && hecho.banda
        ? <Procesando>{t('siguienteNeum')}</Procesando>
        : <button className="rv-boton" onClick={onSiguiente}>{t(hecho.flanco ? 'seguirSinDibujo' : 'saltarNeum')}</button>}
    </Barra>
  </>
}

// ---------------------------------------------------------------- revisión de los 4 neumáticos
function PasoRevision({ neums, cambiar, onOk, onFlancoDe, onDotDe }: { neums: Neums; cambiar: (p: Posicion, c: Partial<Neum>) => void; onOk: () => void; onFlancoDe: (p: Posicion, f: File) => void; onDotDe: (p: Posicion, f: File) => void }) {
  const [editando, setEditando] = useState<Posicion>()
  const pendientes = POSICIONES.filter(p => neums[p].procDatos === 'pend' || neums[p].procProf === 'pend').length
  const modelo = POSICIONES.map(p => neums[p].datos).find(d => d && medidaTexto(d))
  const sinMedida = POSICIONES.filter(p => !neums[p].datos || !medidaTexto(neums[p].datos!))
  const faltan = POSICIONES.filter(p => minMm(neums[p].prof) == null)
  const peor = peorDe(neums)
  return <>
    <section className="rv-seccion">
      <span className="rv-etiqueta">{t('revisa')}</span>
      <h2 className="rv-titulo">{t('revisaTitulo')}</h2>
      <p className="rv-ayuda">{t('revisaAyuda')}</p>
      {pendientes > 0 && <Procesando>{t('procesando')} ({pendientes})…</Procesando>}
      {faltan.length > 0 && !pendientes && <Aviso tipo="error">{t('faltanDatos')} {faltan.join(', ')}</Aviso>}
      <AvisosRepetir neums={neums} posiciones={POSICIONES} onFlanco={onFlancoDe} />
      <AvisosDot neums={neums} posiciones={POSICIONES} onDot={onDotDe} />
      {modelo && sinMedida.length > 0 && sinMedida.length < 4 &&
        <button className="rv-boton secundario" onClick={() => sinMedida.forEach(p => cambiar(p, { datos: { ...modelo, dot: null, origen: 'manual', avisos: [], confianza: 1 } }))}>
          {t('copiarMedida')} ({medidaTexto(modelo)})</button>}
      {/* T-167 "Tarjeta": car from above in the middle, one card per tyre in its own corner (name, mm, state,
          the three zones); the worst tyre's card is solid in its state colour. Tapping a card opens its editor. */}
      {/* T-203: no depth at all (phone without Face ID) → the four empty "Falta" cards only filled the screen;
          the warning above says what is missing and each row's pencil still types the mm */}
      {POSICIONES.some(p => neums[p].prof || neums[p].procProf === 'pend') && <>
      <div className="rv-resultado">
        {POSICIONES.map(p => {
          const n = neums[p]
          return <Esquina key={p} pos={p} nombre={nombrePos(p)} mm={minMm(n.prof)} estado={estadoNeum(n)}
            zonas={n.prof?.profundidad_mm} peor={peor?.pos === p}
            pendiente={n.procProf === 'pend' ? <Procesando>{t('midiendo')}</Procesando> : <span className="rv-ayuda">{t('falta')}</span>}
            onTocar={() => setEditando(p)} />
        })}
        <div className="rv-resultado-coche">
          <Planta estados={Object.fromEntries(POSICIONES.map(p => [p, estadoNeum(neums[p])])) as Record<Posicion, TEstado | null>}
            peor={peor?.pos} etiqueta={t('revisaTitulo')} />
        </div>
      </div>
      <p className="rv-leyenda-minimo">{t('rayaMinimo')}</p>
      </>}
      {/* Below: one row per tyre with what was read on the sidewall (size, DOT, confidence) and the pencil. */}
      <div className="rv-filas">
        {POSICIONES.map(p => editando === p
          ? <Editor key={p} pos={p} n={neums[p]} onGuardar={c => { cambiar(p, c); setEditando(undefined) }} onCancelar={() => setEditando(undefined)} />
          : <TarjetaNeum key={p} pos={p} n={neums[p]} onEditar={() => setEditando(p)} />)}
      </div>
    </section>
    <Barra><button className="rv-boton principal" disabled={!!editando} onClick={onOk}>{t('continuar360')}<Icono n="flecha" /></button></Barra>
  </>
}

function TarjetaNeum({ pos, n, onEditar }: { pos: Posicion; n: Neum; onEditar: () => void }) {
  const [verMotor, setVerMotor] = useState(false)   // D-019: el motor solo se ve al tocar el icono
  const est = estadoNeum(n); const mm = minMm(n.prof)
  const avisos = [...(n.datos?.avisos ?? []), ...(n.prof?.avisos ?? [])]
  const codigo = n.datos ? medidaTexto(n.datos) : ''
  const calculando = n.procDatos === 'pend' || n.procProf === 'pend'
  return (
    <article className="rv-fila-neum" aria-busy={calculando || undefined} onClick={onEditar}>
      <div className="rv-fila-neum-cab">
        <span className="rv-pos">{pos}</span>
        <span className="rv-fila-neum-txt">
          <span className="rv-neumatico-nombre">{nombrePos(pos)}</span>
          {n.procDatos === 'pend' ? <Procesando>{t('leyendo')}</Procesando>
            : codigo ? <span className="rv-codigo">{codigo}{n.datos?.dot?.anyo ? ` · DOT ${dotTexto(n.datos)}` : ''}</span>
            : <span className="rv-ayuda">{t('sinMedida')}</span>}
        </span>
        <button className="rv-icono-boton" aria-label={t('editar')} onClick={e => { e.stopPropagation(); onEditar() }}><Icono n="lapiz" /></button>
      </div>
      <div className="rv-linea">
        {n.datos && n.procDatos !== 'pend' && <Confianza c={n.datos.confianza} origen={n.datos.origen} />}
        {n.prof ? <><span className="rv-ayuda rv-capital">{t('dibujo')}</span><Confianza c={n.prof.confianza} origen={n.prof.origen} /></>
          : n.procProf !== 'pend' && <span className="rv-ayuda">{t('sinDibujo')}</span>}
      </div>
      {n.prof && <Anotada p={n.prof} />}
      {n.prof && <Relieve relieve={(n.prof as { relieve?: unknown }).relieve} />}
      {(n.procDatos === 'error' || n.procProf === 'error') && <Aviso tipo="error">{t('errorRed')}</Aviso>}
      {n.repetirEscaneo && <Aviso tipo="error">{traducirAviso(n.repetirEscaneo)}</Aviso>}
      {avisos.map(a => <Aviso key={a}>{traducirAviso(a)}</Aviso>)}
      {n.datos?.motor_usado && <div className="rv-tarjeta-pie">
        <button className="rv-icono-boton" aria-expanded={verMotor} aria-label={t('verMotor')}
          onClick={e => { e.stopPropagation(); setVerMotor(v => !v) }}><Icono n="info" /></button>
      </div>}
      {verMotor && n.datos?.motor_usado && <div className="rv-linea"><MotorInsignia d={n.datos} /></div>}
      {(n.datos || n.prof) && <div className="rv-linea no-print" onClick={e => e.stopPropagation()}>{n.datos && <BotonJson datos={n.datos} titulo={`${pos} · ${idioma() === 'ca' ? 'flanc' : 'flanco'} (N2)`} />}{n.prof && <BotonJson datos={n.prof} titulo={`${pos} · ${idioma() === 'ca' ? 'profunditat' : 'profundidad'} (N3)`} />}</div>}
    </article>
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
    <article className="rv-tarjeta editando">
      <div className="rv-neumatico-cab">
        <span className="rv-pos">{pos}</span>
        <span className="rv-neumatico-nombre">{nombrePos(pos)}</span>
        {est && <Estado estado={est} mm={minMm(prov)} />}
      </div>
      {n.fotoFlanco?.startsWith('blob:') && <img className="rv-previa" src={n.fotoFlanco} alt="" />}
      <label className="rv-campo">{t('medida')}<input className="rv-entrada codigo" value={medida} placeholder="205/55 R16 91V" onChange={e => setMedida(e.target.value)} /></label>
      <label className="rv-campo">{t('dotLabel')}<input className="rv-entrada codigo" value={dot} placeholder="3423" inputMode="numeric" maxLength={4} onChange={e => setDot(e.target.value)} /></label>
      {!igualAuto && manual && <Entendido d={manual} />}
      <div className="rv-zonas">{ZONAS.map(z => (
        <label key={z} className="rv-campo rv-capital">{t(z)}<input className="rv-entrada mm" inputMode="decimal" value={mm[z]} placeholder="mm" onChange={e => setMm({ ...mm, [z]: e.target.value })} /></label>))}</div>
      <div className="rv-botones">
        <button className="rv-boton" onClick={onCancelar}>{t('cancelar')}</button>
        <button className="rv-boton principal" onClick={guardar}>{t('guardar')}</button>
      </div>
    </article>
  )
}

/** Motor que ha leído el flanco, coste y tiempo. D-019: no se enseña por defecto; se muestra a demanda. */
export function MotorInsignia({ d }: { d: DatosNeumatico }) {
  const local = d.motor_usado === 'local'
  const tiempo = d.tiempo_s ?? d.segundos
  return (
    <span className={'rv-chip rv-chip-largo ' + (local ? 'local' : 'nube')}>
      <Icono n={local ? 'chip' : 'nube'} t="s" />
      {local ? t('motorLocal') : t('motorNube') + ` (${d.motor_usado})`} · {(d.coste_estimado_eur ?? 0).toFixed(4).replace('.', ',')} €
      {tiempo != null && ` · ${tiempo.toFixed(1).replace('.', ',')} s`}
    </span>
  )
}

/** Imagen anotada del N3 (cómo se ha medido) y su explicación, si el N3 la devuelve. */
export function Anotada({ p }: { p: Profundidad }) {
  const imgs = p.anotadas?.length ? p.anotadas : p.anotada ? [p.anotada] : []
  if (!imgs.length && !p.explicacion) return null
  const src = (x: string) => x.startsWith('data:') || x.startsWith('/') ? x : '/' + x
  return (
    <figure className="rv-anotada" onClick={e => e.stopPropagation()}>
      {imgs.map((x, i) => <img key={i} src={src(x)} alt="" />)}
      {p.explicacion && <figcaption>{p.explicacion}</figcaption>}
    </figure>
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
    <Aviso tipo={d.avisos.length ? undefined : 'ok'}>
      <p>{partes.length ? partes.join(' · ') : '—'}</p>
      <Avisos a={d.avisos} />
    </Aviso>
  )
}

// ---------------------------------------------------------------- vuelta 360°
const LADOS = ['delante', 'izquierda', 'derecha', 'detras'] as const

export function PasoVideo({ onOk, titulo, textoOk, clave = 'video' }: { onOk: (d: DanoFicha[]) => void; titulo?: string; textoOk?: string; clave?: string }) {
  const [danos, setDanos] = useState<DanoFicha[] | undefined>(() => cargar<DanoFicha[] | undefined>(clave, undefined))
  useEffect(() => { guardar(clave, danos) }, [danos])
  const [error, setError] = useState<string>()
  const [nuevo, setNuevo] = useState('')
  const [lado, setLado] = useState<typeof LADOS[number]>('delante')
  const [avisos, setAvisos] = useState<string[]>([])
  // Didac 06:35: the in-app recorder opens directly (no 40 s cap); the phone camera is the small option inside it
  const [grabadora, setGrabadora] = useState(() => puedeGrabar() && !danos && !trabajoN5(clave))
  const nativaVideo = useRef<HTMLInputElement>(null)
  // The analysis runs in fondoN5 (T-116): it survives "continue without waiting" and lands in the report
  const tr = useFusionN5(clave, setDanos)
  const cargando = !!tr && !tr.listo
  const seg = useSegundos(cargando ? tr!.inicio : undefined)
  useEffect(() => {
    if (!tr?.listo) return
    if (tr.error) setError(`${textoError(tr.error)} ${t('errVideo')}`)
    else if (tr.analisis === 'no_disponible') setError(`${tr.avisos?.[0] ? traducirAviso(tr.avisos[0]) : t('n5NoDisponible')} ${t('errVideo')}`)
    else setAvisos(tr.avisos ?? [])
  }, [tr?.listo, tr?.inicio])
  const video = (f: File) => {
    setError(undefined); setAvisos([])
    const mb = f.size / 1e6
    if (mb > api.MAX_VIDEO_MB) { setError(t('videoGrande').replace('{mb}', mb.toFixed(0)) + (puedeGrabar() ? ' ' + t('pruebaApp') : '')); return }
    lanzarN5(clave, f)
  }
  const lista = danos ?? []
  const anadir = () => {
    setDanos([...lista, { id: Math.max(0, ...lista.map(x => x.id)) + 1, lado, pieza: 'otra', tipo: 'otro', descripcion: nuevo, confianza: 1 }])
    setNuevo('')
  }
  return <>
    <section className="rv-seccion">
      <span className="rv-etiqueta">{t('carroceria')}</span>
      <h2 className="rv-titulo">{titulo ?? t('vuelta')}</h2>
      <p className="rv-ayuda">{t('ayudaVideo')}</p>
      {grabadora
        ? <Grabadora onVideo={f => { setGrabadora(false); video(f) }} onCancelar={() => setGrabadora(false)}
            onNativa={() => { setGrabadora(false); nativaVideo.current?.click() }} />
        : <>
          <Foto video className="rv-boton oscuro" texto={<><Icono n="video" />{t('grabar')}</>} onFoto={video} />
          {puedeGrabar() && <button className="rv-boton secundario" onClick={() => setGrabadora(true)}>{t('grabarApp')}</button>}
          {api.MOCK && <button className="rv-boton" onClick={() => video(new File([], 'ejemplo.mp4', { type: 'video/mp4' }))}>{t('datosEjemplo')}</button>}
        </>}
      <input ref={nativaVideo} type="file" accept="video/*" capture="environment" hidden
        onChange={e => { const f = e.target.files?.[0]; e.target.value = ''; if (f) video(f) }} />
      {cargando && <Aviso tipo="info"><Procesando>{t('buscando')} {seg} s</Procesando><p className="rv-ayuda">{t('buscandoAyuda')}</p></Aviso>}
      {cargando && !danos && <CocheEspera />}
      {error && <Aviso tipo="error">{error}</Aviso>}
      {avisos.map(a => <Aviso key={a}>{traducirAviso(a)}</Aviso>)}
      {danos && <>
        <h3 className="rv-subtitulo">{t('ficha')}{tr?.analisis === 'parcial' && <> <span className="rv-chip media">{t('n5Parcial')}</span></>}</h3>
        <Coche danos={lista} matricula={tr?.matricula} revelar />
        <BotonJson ruta="/api/n5" />
        {lista.length === 0 && tr?.analisis !== 'no_disponible' && <p className="rv-ayuda">{t('sinDanos')}</p>}
      </>}
      <ListaDanos danos={lista} onBorrar={id => setDanos(lista.filter(x => x.id !== id))} />
      <div className="rv-segmentos" role="group">{LADOS.map(l =>
        <button key={l} aria-pressed={l === lado} onClick={() => setLado(l)}>{t(l)}</button>)}</div>
      <div className="rv-fila">
        <input className="rv-entrada rv-entrada-texto" value={nuevo} placeholder={t('anadirDano')} aria-label={t('anadirDano')} onChange={e => setNuevo(e.target.value)} />
        <button className="rv-boton rv-boton-cuadrado" disabled={!nuevo} aria-label={t('anadir')} onClick={anadir}><Icono n="mas" /></button>
      </div>
    </section>
    <Barra>
      <button className="rv-boton principal" onClick={() => onOk(lista)}>
        {cargando ? t('sinEsperar') : danos ? (textoOk ?? t('verInforme')) : t('saltar')}<Icono n="flecha" />
      </button>
    </Barra>
  </>
}

export function textoError(e: unknown): string {
  const m = (e as Error)?.message
  console.error(e)
  return m === 'timeout' ? t('errTimeout') : m === 'grande' ? t('errGrande') : t('errorRed')
}

// ---------------------------------------------------------------- informe
function PasoInforme({ veh, danos, seg, n5, onNueva, onIdioma }: { veh: Vehiculo; danos: DanoFicha[]; seg: number; n5?: TrabajoN5; onNueva: () => void; onIdioma: (i: Idioma) => void }) {
  const segN5 = useSegundos(n5 && !n5.listo ? n5.inicio : undefined)
  const [inf, setInf] = useState<Informe>()
  const [error, setError] = useState<string>()
  const [qr, setQr] = useState<{ url: string; img: string }>()
  const [qrFallo, setQrFallo] = useState(false)
  const lang = idioma()
  const clave = JSON.stringify(veh)   // se recalcula si llegan resultados pendientes
  const pedir = () => { setError(undefined); api.informe({ ...veh, idioma: lang }).then(setInf, e => setError(textoError(e))) }
  useEffect(() => { setQr(undefined); pedir() }, [clave, lang])
  // Ficha de entrada guardada en el navegador para comparar en la salida
  const fechaEntrada = useRef(new Date().toISOString()).current
  useEffect(() => { guardarFicha({ matricula: veh.matricula, fecha: fechaEntrada, danos }) }, [danos])
  const datos = (i: Informe): InformeCompartido => ({
    matricula: veh.matricula, fecha: fechaEntrada, seg,
    medidas: Object.fromEntries(POSICIONES.map(p => [p, veh.neumaticos[p]?.datos ? medidaTexto(veh.neumaticos[p]!.datos!) : ''])),
    inf: i, danos: danos.map(({ id, lado, descripcion, pieza, tipo, gravedad, miniatura, timestamp_s }) => ({ id, lado, descripcion, pieza, tipo, gravedad, miniatura, timestamp_s })),   // timestamp_s: the 3D view picks the car by pieza@second
  })
  const generarQr = async (i: Informe) => {
    const url = await crearEnlace(datos(i))
    return { url, img: await QRCode.toDataURL(url, { errorCorrectionLevel: 'L', margin: 1, width: 320 }) }
  }
  // El QR sale solo en cuanto hay informe: es lo que se lleva el cliente.
  useEffect(() => {
    if (!inf) return
    let vivo = true
    setQrFallo(false)
    generarQr(inf).then(q => { if (vivo) setQr(q) }, e => { console.error(e); if (vivo) setQrFallo(true) })
    return () => { vivo = false }
  }, [inf, danos])
  if (error) return <>
    <section className="rv-seccion"><Aviso tipo="error">{error}</Aviso></section>
    <Barra><button className="rv-boton principal" onClick={pedir}>{t('reintentar')}</button></Barra>
  </>
  if (!inf) return <section className="rv-seccion"><Procesando>{t('preparando')}</Procesando></section>
  return <>
    <VistaInforme x={datos(inf)} bajoFecha={<div className="no-print"><SelectorIdioma onIdioma={onIdioma} etiqueta={t('idiomaInforme')} /></div>} />
    {n5 && !n5.listo && <section className="rv-seccion no-print"><Aviso tipo="info"><Procesando>{t('buscando')} {segN5} s</Procesando><p className="rv-ayuda">{t('buscandoInforme')}</p></Aviso></section>}
    {n5?.listo && (n5.error || n5.analisis === 'no_disponible') && <section className="rv-seccion no-print"><Aviso tipo="error">{t('errVideoInforme')}</Aviso></section>}
    {n5?.listo && n5.analisis === 'parcial' && <section className="rv-seccion no-print"><Aviso>{t('n5ParcialInforme')}</Aviso></section>}
    <section className="rv-seccion no-print"><BotonJson datos={inf} titulo={idioma() === 'ca' ? 'Informe (N4)' : 'Informe (N4)'} /></section>
    <SeccionJson extra={{ vehiculo: veh, danos_360: danos }} />
    <section className="rv-seccion rv-fija no-print">
      {qr && <div className="rv-qr rv-qr-grande">
        <img src={qr.img} alt="QR" />
        <div><b>{t('informeMovil')}</b><p className="rv-ayuda">{t('qrAyuda')}</p></div>
      </div>}
      <div className="rv-compartir">
        <button className="rv-compartir-boton" onClick={() => window.print()}><Icono n="imprimir" />{t('imprimir')}</button>
        {qr && <a className="rv-compartir-boton" href={qr.url} target="_blank" rel="noreferrer"><Icono n="enlace" />{t('abrirEnlace')}</a>}
      </div>
      {qrFallo && <button className="rv-boton secundario" onClick={() => { setQrFallo(false); generarQr(inf).then(setQr, () => setQrFallo(true)) }}><Icono n="qr" />{t('qr')}</button>}
    </section>
    <Barra><button className="rv-boton principal" onClick={onNueva}>{t('nueva')}</button></Barra>
  </>
}

export function VistaInforme({ x, bajoFecha }: { x: InformeCompartido; bajoFecha?: React.ReactNode }) {
  const { inf } = x
  const recs = [...inf.recomendaciones].sort((a, b) => 'abm'.indexOf(a.prioridad[0]) - 'abm'.indexOf(b.prioridad[0]))
  // T-167 "Tarjeta": the report is one ticket-shaped card in three parts (header · one row per tyre · data).
  const orden: TEstado[] = ['ilegal', 'cambiar', 'planificar', 'correcto']
  const estados = POSICIONES.map(p => inf.neumaticos[p]?.estado).filter((e): e is TEstado => !!e)
  const peor = orden.find(e => estados.includes(e))
  const fecha = new Date(x.fecha).toLocaleDateString(idioma() === 'ca' ? 'ca-ES' : 'es-ES')
  const revisados = POSICIONES.filter(p => inf.neumaticos[p]?.min_mm != null).length
  return (
    <section className="rv-seccion informe">
      <span className="rv-etiqueta">{t('informeCliente')}</span>
      <article className="rv-entrada-informe">
        <div className="rv-entrada-parte">
          <div className="rv-entrada-cab"><b>RODI VISION</b><small>{fecha}</small></div>
          {peor && <Estado estado={peor} />}
          <h2 className="rv-titulo rv-matricula-titulo">{x.matricula || t('sinMatricula')}</h2>
          {bajoFecha}
          <p className="rv-resumen">{inf.resumen_cliente}</p>
        </div>
        <div className="rv-entrada-corte" aria-hidden="true" />
        <div className="rv-entrada-parte filas">{POSICIONES.map(p => {
          const n = inf.neumaticos[p]
          const est = n?.estado ?? undefined
          const extra = [x.medidas[p], n?.edad_anyos != null && edadTexto(n.edad_anyos)].filter(Boolean).join(' · ')
          return (
            <div className="rv-informe-fila" key={p}>
              <span className="rv-informe-punto" data-estado={est}>{est ? <Icono n={ICONO_ESTADO[est]} t="s" /> : '—'}</span>
              <span className="rv-informe-nombre">{nombrePos(p)}</span>
              <span className="rv-informe-mm" data-estado={est}>{n?.min_mm != null ? <>{mmTexto(n.min_mm)}<small> mm</small></> : '—'}</span>
              <span className="rv-informe-palabra" data-estado={est}>{[est && textoEstado(est), extra].filter(Boolean).join(' · ')}</span>
              {n?.avisos?.length ? <div className="rv-informe-extra"><Avisos a={n.avisos} /></div> : null}
            </div>)
        })}</div>
        <div className="rv-entrada-corte" aria-hidden="true" />
        <div className="rv-entrada-parte">
          <dl className="rv-datos">
            <div><dt>{t('matricula')}</dt><dd className="rv-codigo">{x.matricula || '—'}</dd></div>
            {/* D-046: no stopwatch → the review time is not shown either; only the date */}
            <div><dt>{t('fechaInforme')}</dt><dd>{fecha}</dd></div>
            <div><dt className="rv-capital">{t('dibujo')}</dt><dd>{revisados} / 4</dd></div>
          </dl>
          {recs.length > 0 && <div className="rv-recomendacion">
            <span className="rv-recomendacion-cab">{t('recomendacion').replace(':', '')}</span>
            {recs.map(r => <p key={r.codigo} className={r.prioridad === 'baja' ? 'baja' : undefined}>{r.texto}</p>)}
          </div>}
        </div>
      </article>
      {x.danos.length > 0 && <>
        <h3 className="rv-subtitulo">{t('ficha')}</h3>
        <Coche danos={x.danos} matricula={x.matricula} revelar />
        <ListaDanos danos={x.danos} />
      </>}
      <p className="rv-pie">RODI MOTOR SERVICES · {t('pieInforme')}</p>
    </section>
  )
}

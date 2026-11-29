// Salida del taller: se busca la ficha de entrada por matrícula, se graba otra vuelta 360° y se
// marcan los daños nuevos ("este rayón no estaba") y los agravados. Extra del reto de Rodi.
import { useEffect, useRef, useState } from 'react'
import * as api from './api'
import { t, idioma } from './i18n'
import { Coche, ListaDanos, soloRevisar, type DanoFicha } from './ficha'
import { compararLocal, leerFicha, listarFichas, marcar, normalizarMatricula, type Comparacion, type FichaEntrada } from './fichas'
import { Avisos, PasoVideo, textoError } from './App'
import { useTrabajoN5 } from './fondoN5'
import { Aviso, Barra, Icono, Procesando } from './ui'
import { BotonJson } from './jsonVista'

export function Salida({ onSalir }: { onSalir: () => void }) {
  const [matricula, setMatricula] = useState('')
  const [entrada, setEntrada] = useState<FichaEntrada>()
  const [fase, setFase] = useState<'buscar' | 'video' | 'resultado'>('buscar')
  const [resultado, setResultado] = useState<{ danos: (DanoFicha & { marca: NonNullable<DanoFicha['marca']> })[]; avisos: string[]; local: boolean }>()
  const [error, setError] = useState<string>()
  const n5 = useTrabajoN5('video-salida')
  const recientes = listarFichas().slice(0, 5)
  const fecha = (iso: string) => new Date(iso).toLocaleString(idioma() === 'ca' ? 'ca-ES' : 'es-ES', { dateStyle: 'short', timeStyle: 'short' })

  const buscar = (m = matricula) => {
    const f = leerFicha(m)
    setMatricula(normalizarMatricula(m)); setEntrada(f); setError(f ? undefined : t('sinFicha'))
  }
  // T-160: "continue without waiting" → the comparison ran before the exit analysis; redo it when the damages arrive
  const sinEsperarA = useRef<number>()
  useEffect(() => {
    if (fase !== 'resultado' || !n5?.listo || !n5.danos || sinEsperarA.current !== n5.inicio) return
    sinEsperarA.current = undefined
    const auto = n5.danos.map(d => ({ ...d, miniatura: d.miniatura ?? n5.miniaturas[d.id] }))
    const manuales = ultimos.current.filter(d => d.pieza === 'otra').map((d, i) => ({ ...d, id: auto.length + i + 1 }))
    comparar([...auto, ...manuales])
  }, [n5?.listo, n5?.inicio, fase])
  const ultimos = useRef<DanoFicha[]>([])
  const comparar = async (despues: DanoFicha[]) => {
    setFase('resultado')
    ultimos.current = despues
    if (n5 && !n5.listo) sinEsperarA.current = n5.inicio
    const antes = entrada?.danos ?? []
    let c: Comparacion, local = false
    try {
      // Las fotos no hacen falta en el backend
      const limpio = (l: DanoFicha[]) => ({ danos: l.map(({ miniatura: _, ...d }) => d) })
      c = await api.compararDanos<Comparacion>(limpio(antes), limpio(despues))
      // Recupera las fotos del móvil (el backend devuelve los mismos objetos sin ellas)
      const foto = (d: DanoFicha) => despues.find(x => x.timestamp_s === d.timestamp_s && x.pieza === d.pieza)?.miniatura
      c = { ...c, nuevos: c.nuevos.map(d => ({ ...d, miniatura: foto(d) })), agravados: c.agravados.map(d => ({ ...d, miniatura: foto(d) })), ya_estaban: c.ya_estaban.map(d => ({ ...d, miniatura: foto(d) })) }
    } catch (e) {
      if ((e as Error).message !== 'noexiste') setError(textoError(e))
      c = compararLocal(antes, despues); local = true
    }
    setResultado({ danos: marcar(c), avisos: c.avisos ?? [], local })
  }

  if (fase === 'video') return <PasoVideo clave="video-salida" titulo={t('vueltaSalida')} textoOk={t('comparar')} onOk={comparar} />

  if (fase === 'resultado') {
    if (!resultado) return <section className="rv-seccion"><Procesando>{t('comparando')}</Procesando></section>
    // T-205: a 'new' damage flagged sin_confirmar (that place is not clear in the entry video) is 'to confirm', not 'new'
    const nuevos = resultado.danos.filter(d => d.marca === 'nuevo' && !d.sin_confirmar).length
    const porConfirmar = resultado.danos.filter(d => d.marca === 'nuevo' && d.sin_confirmar).length
    const agravados = resultado.danos.filter(d => d.marca === 'agravado' && !soloRevisar(d)).length
    const aRevisar = resultado.danos.filter(soloRevisar).length
    // D-037: without a complete analysis of the exit video, "no new damage" cannot be claimed
    const sinAnalisis = !n5?.listo || !!n5.error || n5.analisis === 'no_disponible'
    return <>
      <section className="rv-seccion informe">
        <span className="rv-etiqueta">{t('salida')}</span>
        <h2 className="rv-titulo rv-matricula-titulo">{matricula}</h2>
        <p className="rv-ayuda">{t('entradaDel')} {entrada ? fecha(entrada.fecha) : '—'} · {t('salidaDel')} {fecha(new Date().toISOString())}</p>
        <div className={'rv-veredicto ' + (nuevos ? 'malo' : agravados || porConfirmar || aRevisar || sinAnalisis ? 'medio' : 'bueno')}>
          <Icono n={nuevos || agravados || porConfirmar || aRevisar || sinAnalisis ? 'alerta' : 'check'} t="l" />
          {nuevos ? `${nuevos} ${t(nuevos === 1 ? 'danoNuevo1' : 'danoNuevoN')}` : agravados ? `${agravados} ${t('agravadosN')}` : porConfirmar ? `${porConfirmar} ${t('porConfirmarN')}` : aRevisar ? `${aRevisar} ${t('aRevisarN')}` : sinAnalisis ? t('n5SinVeredicto') : t('sinNuevos')}
        </div>
        {n5?.analisis === 'parcial' && <Aviso>{t('n5ParcialInforme')}</Aviso>}
        <Coche danos={resultado.danos} revelar />
        <BotonJson ruta="/api/n5/comparar" />
        <div className="rv-leyenda"><span><i />{t('marcaNuevo')}</span><span><i className="peor" />{t('marcaAgravado')}</span><span><i className="ya" />{t('marcaYa')}</span></div>
        <ListaDanos danos={resultado.danos} />
        <Avisos a={resultado.avisos} />
        {error && <Aviso tipo="error">{error}</Aviso>}
        {resultado.local && <p className="rv-ayuda">{t('comparadoLocal')}</p>}
      </section>
      <Barra>
        <div className="rv-botones">
          <button className="rv-boton" aria-label={t('imprimir')} onClick={() => window.print()}><Icono n="imprimir" /></button>
          <button className="rv-boton principal" onClick={onSalir}>{t('nueva')}</button>
        </div>
      </Barra>
    </>
  }

  return <>
    <section className="rv-seccion">
      <span className="rv-etiqueta">{t('salida')}</span>
      <h2 className="rv-titulo">{t('salidaTitulo')}</h2>
      <p className="rv-ayuda">{t('salidaAyuda')}</p>
      <label className="rv-campo">{t('matricula')}
        <span className="rv-matricula"><input value={matricula} placeholder="1234 ABC" autoCapitalize="characters" autoComplete="off"
          onChange={e => { setMatricula(e.target.value.toUpperCase()); setEntrada(undefined); setError(undefined) }} /></span>
      </label>
      <button className="rv-boton secundario" disabled={!matricula} onClick={() => buscar()}>{t('buscarFicha')}</button>
      {recientes.length > 0 && !entrada && <div className="rv-recientes">{recientes.map(f =>
        <button key={f.matricula} className="rv-chip-boton" onClick={() => buscar(f.matricula)}><span className="rv-codigo">{f.matricula}</span> · {fecha(f.fecha)}</button>)}</div>}
      {error && <Aviso tipo="error">{error}</Aviso>}
      {entrada && <>
        <Aviso tipo="ok">{t('fichaDe')} {fecha(entrada.fecha)} · {entrada.danos.length} {t('danosRegistrados')}</Aviso>
        <Coche danos={entrada.danos} />
        <ListaDanos danos={entrada.danos} />
      </>}
    </section>
    <Barra>
      <button className="rv-boton principal" disabled={!matricula} onClick={() => setFase('video')}><Icono n="video" />{t('grabarSalida')}</button>
      <button className="rv-boton" onClick={onSalir}>{t('cancelar')}</button>
    </Barra>
  </>
}

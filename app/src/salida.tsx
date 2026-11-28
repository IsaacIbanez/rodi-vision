// Salida del taller: se busca la ficha de entrada por matrícula, se graba otra vuelta 360° y se
// marcan los daños nuevos ("este rayón no estaba") y los agravados. Extra del reto de Rodi.
import { useState } from 'react'
import * as api from './api'
import { t, idioma } from './i18n'
import { Coche, ListaDanos, type DanoFicha } from './ficha'
import { compararLocal, leerFicha, listarFichas, marcar, normalizarMatricula, type Comparacion, type FichaEntrada } from './fichas'
import { Avisos, PasoVideo, textoError } from './App'

export function Salida({ onSalir }: { onSalir: () => void }) {
  const [matricula, setMatricula] = useState('')
  const [entrada, setEntrada] = useState<FichaEntrada>()
  const [fase, setFase] = useState<'buscar' | 'video' | 'resultado'>('buscar')
  const [resultado, setResultado] = useState<{ danos: (DanoFicha & { marca: NonNullable<DanoFicha['marca']> })[]; avisos: string[]; local: boolean }>()
  const [error, setError] = useState<string>()
  const recientes = listarFichas().slice(0, 5)
  const fecha = (iso: string) => new Date(iso).toLocaleString(idioma() === 'ca' ? 'ca-ES' : 'es-ES', { dateStyle: 'short', timeStyle: 'short' })

  const buscar = (m = matricula) => {
    const f = leerFicha(m)
    setMatricula(normalizarMatricula(m)); setEntrada(f); setError(f ? undefined : t('sinFicha'))
  }
  const comparar = async (despues: DanoFicha[]) => {
    setFase('resultado')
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
    if (!resultado) return <section><p className="cargando">{t('comparando')}</p></section>
    const nuevos = resultado.danos.filter(d => d.marca === 'nuevo').length
    const agravados = resultado.danos.filter(d => d.marca === 'agravado').length
    return (
      <section className="informe">
        <span className="etiqueta">{t('salida')}</span>
        <h2>{matricula}</h2>
        <p className="ayuda">{t('entradaDel')} {entrada ? fecha(entrada.fecha) : '—'} · {t('salidaDel')} {fecha(new Date().toISOString())}</p>
        <div className={'veredicto ' + (nuevos ? 'malo' : agravados ? 'medio' : 'bueno')}>
          {nuevos ? `⚠ ${nuevos} ${t(nuevos === 1 ? 'danoNuevo1' : 'danoNuevoN')}` : agravados ? `⚠ ${agravados} ${t('agravadosN')}` : `✓ ${t('sinNuevos')}`}
        </div>
        <Coche danos={resultado.danos} />
        <div className="leyenda"><span><i style={{ background: '#e03c31' }} />{t('marcaNuevo')}</span><span><i style={{ background: '#ff7a30' }} />{t('marcaAgravado')}</span><span><i style={{ background: '#9a9a9a' }} />{t('marcaYa')}</span></div>
        <ListaDanos danos={resultado.danos} />
        <Avisos a={resultado.avisos} />
        {error && <p className="error">⚠ {error}</p>}
        {resultado.local && <p className="ayuda">{t('comparadoLocal')}</p>}
        <div className="no-print">
          <button className="secundario" onClick={() => window.print()}>{t('imprimir')}</button>
          <button className="principal" onClick={onSalir}>{t('nueva')}</button>
        </div>
      </section>
    )
  }

  return (
    <section>
      <span className="etiqueta">{t('salida')}</span>
      <h2>{t('salidaTitulo')}</h2>
      <p className="ayuda">{t('salidaAyuda')}</p>
      <label>{t('matricula')}<input value={matricula} placeholder="1234ABC" autoCapitalize="characters"
        onChange={e => { setMatricula(e.target.value.toUpperCase()); setEntrada(undefined); setError(undefined) }} /></label>
      <button className="secundario" disabled={!matricula} onClick={() => buscar()}>{t('buscarFicha')}</button>
      {recientes.length > 0 && !entrada && <div className="recientes">{recientes.map(f =>
        <button key={f.matricula} className="chip" onClick={() => buscar(f.matricula)}>{f.matricula} · {fecha(f.fecha)}</button>)}</div>}
      {error && <p className="error">⚠ {error}</p>}
      {entrada && <>
        <p className="lectura valido">✓ {t('fichaDe')} {fecha(entrada.fecha)} · {entrada.danos.length} {t('danosRegistrados')}</p>
        <Coche danos={entrada.danos} />
        <ListaDanos danos={entrada.danos} />
        {entrada.firma && <div className="firma-vista"><span className="ayuda">{t('firmaCliente')}</span><img src={entrada.firma} alt="" /></div>}
      </>}
      <button className="principal" disabled={!matricula} onClick={() => setFase('video')}>{t('grabarSalida')}</button>
      <button className="secundario" onClick={onSalir}>{t('cancelar')}</button>
    </section>
  )
}

// Medir un neumático suelto (N3): lo que Rodi juzga en vivo con las ruedas de su stand (D-013).
// Captura guiada con moneda → resultado en segundos: semáforo, mm por zona y cómo se ha medido.
import { useState } from 'react'
import * as api from './api'
import { t } from './i18n'
import { minMm } from './reglas'
import type { Profundidad } from './types'
import { CapturaN3 } from './capturaN3'
import { Anotada, Foto, textoError } from './App'
import { Aviso, Barra, Escala, Procesando, Semaforo, Zonas } from './ui'

export function MedidaN3({ onSalir }: { onSalir: () => void }) {
  const [res, setRes] = useState<Profundidad>()
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState<string>()
  const [intento, setIntento] = useState(0)
  const medir = async (fs: File[]) => {
    setCargando(true); setError(undefined)
    try { setRes(await api.medir(fs, 'DI')) } catch (e) { setError(textoError(e)) } finally { setCargando(false) }
  }
  const mm = minMm(res)
  return <>
    <section className="rv-seccion">
      <span className="rv-etiqueta">{t('dibujo')}</span>
      <h2 className="rv-titulo">{res ? t('n3Resultado') : t('n3Titulo')}</h2>
      {!res && !cargando && <>
        <p className="rv-ayuda">{t('n3Ayuda')}</p>
        <CapturaN3 key={intento} Foto={Foto} onFotos={medir} />
      </>}
      {cargando && <Procesando>{t('n3Midiendo')}</Procesando>}
      {error && <Aviso tipo="error">{error}</Aviso>}
      {res && <>
        {mm != null && <Semaforo mm={mm} />}
        {mm != null && <div className="rv-tarjeta"><Escala mm={mm} /></div>}
        <Zonas mm={res.profundidad_mm} />
        {/* D-020: centro e interior no se miden con el coche en el suelo → los confirma el mecánico */}
        {(res.profundidad_mm.centro == null || res.profundidad_mm.interior == null) && <p className="rv-ayuda">{t('n3NoVisible')}</p>}
        <p className="rv-ayuda">{t('diagnosticoRapido')}</p>
        {/* Los avisos vienen de nivel3: se enseña el primero, en grande (PROTOCOLO §1b) */}
        {res.avisos[0] && <Aviso grande>{res.avisos[0]}</Aviso>}
        {(res.anotada || res.anotadas?.length || res.explicacion) && <>
          <h3 className="rv-subtitulo">{t('n3Como')}</h3>
          <Anotada p={res} />
        </>}
      </>}
    </section>
    <Barra>
      {(res || error) && <button className="rv-boton principal" onClick={() => { setRes(undefined); setError(undefined); setIntento(i => i + 1) }}>{res ? t('n3Otro') : t('n3Repetir')}</button>}
      <button className="rv-boton" onClick={onSalir}>{t('cancelar')}</button>
    </Barra>
  </>
}

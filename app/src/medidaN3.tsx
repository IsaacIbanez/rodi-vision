// Medir un neumático suelto (N3): lo que Rodi juzga en vivo con las ruedas de su stand (D-013).
// Captura guiada con moneda → resultado en segundos: mm por zona, semáforo y cómo se ha medido.
import { useState } from 'react'
import * as api from './api'
import { t, textoEstado } from './i18n'
import { COLOR, COLOR_TEXTO, estadoPorMm, minMm } from './reglas'
import { ZONAS, type Profundidad } from './types'
import { CapturaN3 } from './capturaN3'
import { Anotada, Foto, textoError } from './App'

export function MedidaN3({ onSalir }: { onSalir: () => void }) {
  const [res, setRes] = useState<Profundidad>()
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState<string>()
  const [intento, setIntento] = useState(0)
  const medir = async (fs: File[]) => {
    setCargando(true); setError(undefined)
    try { setRes(await api.medir(fs, 'DI')) } catch (e) { setError(textoError(e)) } finally { setCargando(false) }
  }
  const mm = minMm(res); const est = estadoPorMm(mm)
  return (
    <section>
      <span className="etiqueta">N3</span>
      <h2>{t('n3Titulo')}</h2>
      {!res && !cargando && <>
        <p className="ayuda">{t('n3Ayuda')}</p>
        <CapturaN3 key={intento} Foto={Foto} onFotos={medir} />
      </>}
      {cargando && <p className="cargando">{t('n3Midiendo')}</p>}
      {error && <p className="error">⚠ {error}</p>}
      {res && <>
        <h3>{t('n3Resultado')}</h3>
        {est && <div className="semaforo" style={{ background: COLOR[est], color: COLOR_TEXTO[est] }}>{textoEstado(est)} · {mm!.toFixed(1).replace('.', ',')} mm</div>}
        <div className="n3-mm">{ZONAS.map(z => (
          <div key={z}><b>{res.profundidad_mm[z]?.toFixed(1).replace('.', ',') ?? '–'}</b><span>{t(z)} · mm</span></div>))}</div>
        {res.avisos[0] && <p className="aviso-grande">⚠ {res.avisos[0]}</p>}
        {(res.anotada || res.anotadas?.length || res.explicacion) && <><h3>{t('n3Como')}</h3><Anotada p={res} /></>}
      </>}
      {(res || error) && <button className="principal" onClick={() => { setRes(undefined); setError(undefined); setIntento(i => i + 1) }}>{res ? t('n3Otro') : t('n3Repetir')}</button>}
      <button className="secundario" onClick={onSalir}>{t('cancelar')}</button>
    </section>
  )
}

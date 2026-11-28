// Medir un neumático suelto (N3): lo que Rodi juzga en vivo con las ruedas de su stand (D-013).
// ToF scan or wear-indicator photo → result in seconds: traffic light, mm per groove and how it was measured.
import { useState } from 'react'
import * as api from './api'
import type { Zona } from './types'
import { t } from './i18n'
import { minMm } from './reglas'
import { CapturaN3 } from './capturaN3'
import { VisorTof } from './visorTof'
import { Anotada, Foto, textoError } from './App'
import { Aviso, Barra, Escala, Procesando, Semaforo, Zonas } from './ui'

export function MedidaN3({ onSalir }: { onSalir: () => void }) {
  const [res, setRes] = useState<api.ProfundidadTestigo>()
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState<string>()
  const [intento, setIntento] = useState(0)
  const [escaneo, setEscaneo] = useState<object>()   // ToF scan kept for the 3D view (T-087)
  const medir = async (fs: File[], testigo?: File, estria?: Zona, escaneo?: object, apoyado?: boolean) => {
    setCargando(true); setError(undefined); setEscaneo(escaneo)
    try { setRes(await api.medir(fs, 'DI', testigo, estria, escaneo, apoyado)) } catch (e) { setError(textoError(e)) } finally { setCargando(false) }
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
        {escaneo && <VisorTof escaneo={escaneo as any} resultado={res} />}
        {/* Cross-check with the wear indicator (D-025), only if that photo was taken */}
        {res.dibujo_util_mm != null && <p className="rv-ayuda"><b>{t('n3TestigoUtil')}: {res.dibujo_util_mm.toFixed(1).replace('.', ',')} mm</b>{res.testigo_mm != null && ` (${t('n3TestigoTotal')} ${res.testigo_mm.toFixed(1).replace('.', ',')} mm)`}</p>}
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
      {(res || error) && <button className="rv-boton principal" onClick={() => { setRes(undefined); setError(undefined); setEscaneo(undefined); setIntento(i => i + 1) }}>{res ? t('n3Otro') : t('n3Repetir')}</button>}
      <button className="rv-boton" onClick={onSalir}>{t('cancelar')}</button>
    </Barra>
  </>
}

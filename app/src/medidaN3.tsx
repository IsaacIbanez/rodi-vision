// Medir un neumático suelto (N3): lo que Rodi juzga en vivo con las ruedas de su stand (D-013).
// ToF scan or wear-indicator photo → result in seconds: traffic light, mm per groove and how it was measured.
import { useState } from 'react'
import * as api from './api'
import { ZONAS, type Zona } from './types'
import { t, type Clave } from './i18n'
import { minMm } from './reglas'
import { CapturaN3 } from './capturaN3'
import { VisorTof } from './visorTof'
import { Anotada, Foto, textoError } from './App'
import { Aviso, Barra, Escala, Procesando, Semaforo, Zonas } from './ui'

/** `metodo_usado` of /api/n3 → i18n key (UI never says "ToF"/"LiDAR", D-031/D-035). */
const METODO: Record<string, Clave> = { tof: 'n3MetodoFaceId', truedepth: 'n3MetodoFaceId', testigo: 'n3MetodoTestigo', plantilla: 'n3MetodoPlantilla' }
const fmt = (v: number | null | undefined) => (v == null ? '–' : v.toFixed(1).replace('.', ','))

/** Face ID scan: raw sensor reading vs corrected value. Every field is optional and checked, so a change in tof's
 *  calibration model never breaks the result view (T-134: `ganancia` → `factor`). */
function Calibracion({ c }: { c: NonNullable<api.ProfundidadTestigo['calibracion']> }) {
  const k = typeof c.factor === 'number' ? c.factor : typeof c.ganancia === 'number' ? c.ganancia : undefined
  const lectura = c.lectura_mm && ZONAS.some(z => c.lectura_mm?.[z] != null)
    ? ZONAS.map(z => fmt(c.lectura_mm?.[z])).join(' / ') : undefined
  // T-182: 1-sigma uncertainty of this scan (repeatability of one view + calibration between tyres), in mm
  const u = (c as { incertidumbre_mm?: unknown }).incertidumbre_mm
  return <p className="rv-ayuda">
    <b>{t('n3Orientativa')}{typeof u === 'number' && u > 0 && ` ±${fmt(u)} mm.`}</b>
    {lectura && <>{' '}{t('n3Lectura')}: {lectura} mm → {t('n3Corregida')}{k != null && ` ×${k.toFixed(2).replace('.', ',')}`}</>}
    {typeof c.neumaticos === 'number' && <>{' '}({t('n3CalibradoCon')} {c.neumaticos} {t(c.neumaticos === 1 ? 'n3Neumatico' : 'n3Neumaticos')})</>}
  </p>
}

export function MedidaN3({ onSalir }: { onSalir: () => void }) {
  const [res, setRes] = useState<api.ProfundidadTestigo>()
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState<string>()
  const [intento, setIntento] = useState(0)
  const [escaneo, setEscaneo] = useState<object>()   // in-browser depth scan kept for the 3D view (T-087)
  const medir = async (fs: File[], testigo?: File, estria?: Zona, escaneo?: object | File, apoyado?: boolean) => {
    // A Face ID scan file (T-122) has no in-browser 3D data: only the backend's result is shown.
    setCargando(true); setError(undefined); setEscaneo(escaneo instanceof File || api.esRemoto(escaneo) ? undefined : escaneo)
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
        {res.metodo_usado && <p className="rv-ayuda">{t('n3Metodo')}: <b>{t(METODO[res.metodo_usado] ?? 'n3MetodoOtro')}</b></p>}
        {/* T-122: Face ID scan → corrected with a calibration fitted on few tyres: say so and show the raw reading
            (the backend's own warning, shown big below, explains it in words) */}
        {res.calibracion && <Calibracion c={res.calibracion} />}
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

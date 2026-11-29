// Guided tread capture (N3) for the mechanic, per nivel3/protocolo/PROTOCOLO.md (D-030):
// 1) ToF depth scan of the tread (main method, phones with a ToF depth sensor);
// 2) fallback: side photo of the wear indicator (TWI = 1.6 mm, proportional method, D-024/D-025).
// D-030: ToF + wear indicator only. Markup follows the design (docs/DISENO.md).
import { useState } from 'react'
import * as api from './api'
import { t } from './i18n'
import { Icono } from './ui'
import { ZONAS, type Zona } from './types'
import { EscaneoToF, type EscaneoXR } from './escaneo/EscaneoToF'
import { esIOS } from './visor'

// D-047 (Isaac): the wear-indicator photo is OUT of the app (not good enough for now). The reception uses
// `soloFaceId`; the photo/guide branch below is only reachable from the unlinked MedidaN3 screen and is kept
// on purpose (not deleted) in case it comes back. /api/n3 and eval still accept the photo.

/** Illustration: the groove seen from the side with the wear indicator in the centre and the phone
 *  flush with the rubber, one hand span away. Depth ≈ 1.6 mm × (groove height / indicator height). */
const TOF_ACTIVO = false   // D-035

export function EjemploTestigo() {
  return (
    <svg viewBox="0 0 328 130" role="img" aria-label={t('n3EjemploAlt')}>
      <rect className="rv-il-goma" x="10" y="30" width="120" height="70" rx="6" />
      <rect className="rv-il-goma" x="190" y="30" width="120" height="70" rx="6" />
      <rect className="rv-il-tinta" x="130" y="30" width="60" height="70" />
      <rect className="rv-il-goma" x="135" y="80" width="50" height="20" rx="3" />
      <line x1="125" y1="30" x2="125" y2="100" style={{ stroke: 'var(--correcto)', strokeWidth: 2 }} />
      <line x1="195" y1="80" x2="195" y2="100" style={{ stroke: 'var(--ilegal)', strokeWidth: 2 }} />
      <text className="rv-il-txt rv-il-tinta" x="160" y="120" textAnchor="middle" fontSize="12">{t('n3EjemploTxt')}</text>
    </svg>
  )
}

/** Per tyre: one side photo of the wear indicator (D-030/D-035; the ToF scan is kept behind TOF_ACTIVO).
 *  The photo is sent both as the main image and as `testigo`, so /api/n3 returns `testigo_mm`.
 *  `destacar` = false leaves the button without the highlight (when another action comes first). */
export function CapturaN3({ onFotos, Foto, destacar = true, rueda = '-', soloFaceId = false, conFichero = true }: {
  onFotos: (fs: File[], testigo?: File, estria?: Zona, escaneo?: EscaneoXR | File, apoyado?: boolean) => void
  rueda?: string
  Foto: (p: { texto: React.ReactNode; onFoto: (f: File) => void; className?: string }) => JSX.Element
  destacar?: boolean
  soloFaceId?: boolean   // Didac 06:35: reception = Face ID scan only, no wear-indicator UI
  conFichero?: boolean   // show the small "choose a scan file" fallback
}) {
  const [hecha, setHecha] = useState(false)
  const [sinTof, setSinTof] = useState<string>()   // why the ToF scan is not available on this phone
  const [estria, setEstria] = useState<Zona>('centro')  // one TWI photo = one groove (T-076)
  // T-084/T-085: phone resting on its edge on the tread (steadier, fixed roll) vs. free side photo
  const [apoyado, setApoyado] = useState(() => localStorage.getItem('rodi-apoyado') === '1')
  const elegirApoyo = (v: boolean) => { setApoyado(v); localStorage.setItem('rodi-apoyado', v ? '1' : '0') }
  // The guide opens by itself the first time; then it is one tap away.
  const [verGuia, setVerGuia] = useState(() => !localStorage.getItem('rodi-guiaN3'))
  return (
    <div className="rv-pila">
      {/* D-035: ToF dropped (≈ 2 mm error). The scan stays in the code (EscaneoToF) but is not offered:
          set TOF_ACTIVO = true to bring it back. N3 capture = wear-indicator photo. */}
      {TOF_ACTIVO && !hecha && !sinTof && <EscaneoToF rueda={rueda} onNoDisponible={setSinTof}
        onEscaneo={e => { setHecha(true); onFotos([], undefined, undefined, e) }} />}
      {TOF_ACTIVO && sinTof && <p className="rv-ayuda">{t('n3TofNoDisponible')}</p>}
      {/* Face ID scan (Isaac, 2026-11-29): the button opens the RodiDepth iPhone app directly (rodidepth:// link);
          it captures the wheel and uploads the scan to /api/escaneo/<token>, which the app polls (api.medir).
          The plain file picker stays as a small fallback (T-122): no `capture`/`accept`, iOS greys out `.zz`. */}
      {/* D-047: no Face ID scan on this phone (RodiDepth is an iPhone app) → say so, never a dead end:
          the wheel is skipped with the bar's button and the review shows it without depth */}
      {soloFaceId && !hecha && !esIOS() && <p className="rv-aviso"><Icono n="sensor" t="s" /> {t('n3SinFaceId')}</p>}
      {!hecha && <button type="button" className={'rv-captura' + (destacar ? '' : ' espera')} onClick={() => {
        const token = api.nuevoTokenEscaneo()
        setHecha(true)
        onFotos([], undefined, undefined, { remoto: token } as unknown as EscaneoXR)
        window.location.href = api.enlaceRodiDepth(token, rueda === '-' ? 'DI' : rueda)
      }}>
        <span className="rv-captura-num"><Icono n="sensor" /></span>
        <span>{t('n3Escaneo')}{!soloFaceId && <small>{t('n3EscaneoSub')}</small>}</span>
      </button>}
      {!hecha && conFichero && <label className="rv-boton enlace">{t('n3EscaneoFitxer')}
        <input type="file" hidden onChange={e => {
          const f = e.target.files?.[0]; e.target.value = ''
          if (f) { setHecha(true); onFotos([], undefined, undefined, f) }
        }} />
      </label>}
      {soloFaceId ? null : <>
      <p className="rv-ayuda">{t('n3SinTof')}</p>
      {verGuia
        ? <div className="rv-guia">
            <EjemploTestigo />
            <ol className="rv-guia-pasos">
              <li>{t('n3Paso1')}</li>
              <li>{t('n3Paso2')}</li>
              <li>{t('n3Paso3')}</li>
              <li>{t('n3Paso4')}</li>
            </ol>
            <button className="rv-boton" onClick={() => { localStorage.setItem('rodi-guiaN3', '1'); setVerGuia(false) }}>{t('n3Entendido')}</button>
          </div>
        : <button className="rv-boton enlace" onClick={() => setVerGuia(true)}><Icono n="info" t="s" />{t('n3VerGuia')}</button>}
      {!hecha && <p className="rv-ayuda">{t('n3QueEstria')}</p>}
      {!hecha && <div className="lados" role="radiogroup" aria-label={t('n3QueEstria')}>
        {ZONAS.map(z => <button key={z} className={z === estria ? 'activo' : ''} aria-pressed={z === estria}
          onClick={() => setEstria(z)}>{t(z)}</button>)}
      </div>}
      {!hecha && <div className="lados" role="radiogroup" aria-label={t('n3ComoFoto')}>
        <button className={!apoyado ? 'activo' : ''} aria-pressed={!apoyado} onClick={() => elegirApoyo(false)}>{t('n3DeLado')}</button>
        <button className={apoyado ? 'activo' : ''} aria-pressed={apoyado} onClick={() => elegirApoyo(true)}>{t('n3Apoyado')}</button>
      </div>}
      {!hecha && apoyado && <ol className="rv-guia-pasos">
        <li>{t('n3Apoyado1')}</li><li>{t('n3Apoyado2')}</li><li>{t('n3Apoyado3')}</li>
      </ol>}
      <Foto className={'rv-captura' + (hecha ? ' ok' : destacar ? ' toca' : ' espera')}
        onFoto={f => { setHecha(true); onFotos([f], f, estria, undefined, apoyado) }}
        texto={<>
          <span className="rv-captura-num">{hecha ? <Icono n="check" /> : <Icono n="camara" />}</span>
          <span>{t('n3Testigo')}<small>{t('n3TestigoSub')}</small></span>
        </>} />
      {!hecha && <p className="ayuda"><b>{t('n3Cerca')}</b></p>}
      </>}
    </div>
  )
}

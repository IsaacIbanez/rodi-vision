// In-app camera viewfinder for the wheel photos ("Tarjeta" visual language, docs/DISENO.md; Isaac 2026-11-29).
// The image fills the screen and the controls float in dark translucent capsules: a top bar (close, wheel name,
// "wheel 2 of 4", progress dots), a white frame, and a bottom card with the tip, the 96 px shutter and the torch.
// It only produces a File, exactly like the native camera input did: quality check, upload and reading are
// untouched (App.tsx `Foto`). The native camera stays one tap away and is the automatic fallback when
// getUserMedia is missing or refused. It also avoids Android discarding the tab while the native camera is open.
import { useEffect, useRef, useState } from 'react'
import { t } from './i18n'
import { Icono, Puntos } from './ui'

// T-181 (Isaac): the photo must be FULL RESOLUTION. Only browsers with ImageCapture (Chrome on Android) can take a
// full-sensor still from the stream; elsewhere (Safari on iPhone) the viewfinder could only save a video frame, so
// the native camera (full-resolution photo) is used instead.
// T-195 (Isaac's iPhone): newer iOS WebKit exposes ImageCapture, but takePhoto() blacks the preview out and never
// resolves, so the screen stayed black. iPhone/iPad always use the native camera (full-res photo), as intended.
export const esIOS = () => /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1)
export const puedeVisor = () => !!navigator.mediaDevices?.getUserMedia && window.isSecureContext && 'ImageCapture' in window && !esIOS()

// Safety net: nothing in the viewfinder may wait longer than this; then the native camera is offered instead.
const LIMITE_MS = 3000
const conLimite = <T,>(p: Promise<T>, ms = LIMITE_MS) =>
  Promise.race([p, new Promise<never>((_, no) => setTimeout(() => no(new Error('tiempo')), ms))])
// A frame that is (almost) all black is a camera that is not delivering images: never upload it.
function esNegra(c: HTMLCanvasElement): boolean {
  const m = document.createElement('canvas'); m.width = 32; m.height = 18
  const x = m.getContext('2d')!; x.drawImage(c, 0, 0, 32, 18)
  const d = x.getImageData(0, 0, 32, 18).data
  let s = 0; for (let i = 0; i < d.length; i += 4) s += d[i] + d[i + 1] + d[i + 2]
  return s / (d.length / 4) / 3 < 8
}

export interface DatosVisor { titulo: string; sub?: string; consejo: string; nota?: string; paso?: number; total?: number }

type ConLinterna = { torch?: boolean }

export function Visor({ datos, onFoto, onNativa, onCerrar }: {
  datos: DatosVisor
  onFoto: (f: File) => void
  onNativa: () => void          // open the phone's own camera instead
  onCerrar: () => void
}) {
  const vid = useRef<HTMLVideoElement>(null)
  const flujo = useRef<MediaStream>()
  const [lista, setLista] = useState(false)
  const [hayLinterna, setHayLinterna] = useState(false)
  const [linterna, setLinterna] = useState(false)
  const [disparando, setDisparando] = useState(false)
  const [atascada, setAtascada] = useState(false)   // T-195: camera not ready / shot not back in time

  useEffect(() => {
    let vivo = true
    navigator.mediaDevices.getUserMedia({
      audio: false,
      video: { facingMode: { ideal: 'environment' }, width: { ideal: 3840 }, height: { ideal: 2160 } },
    }).then(s => {
      if (!vivo) return s.getTracks().forEach(tr => tr.stop())
      flujo.current = s
      const pista = s.getVideoTracks()[0]
      setHayLinterna(!!(pista?.getCapabilities?.() as ConLinterna | undefined)?.torch)
      if (vid.current) { vid.current.srcObject = s; vid.current.play().then(() => setLista(true), () => setLista(true)) }
    }, () => { if (vivo) onNativa() })
    // the preview must be live within the limit, otherwise offer the native camera (never a black screen)
    const tm = setTimeout(() => { if (vivo && !(vid.current && vid.current.videoWidth > 0)) setAtascada(true) }, LIMITE_MS)
    return () => { vivo = false; clearTimeout(tm); flujo.current?.getTracks().forEach(tr => tr.stop()) }
  }, [])

  const alternarLinterna = () => {
    const pista = flujo.current?.getVideoTracks()[0]
    const v = !linterna
    pista?.applyConstraints({ advanced: [{ torch: v } as MediaTrackConstraintSet] }).then(() => setLinterna(v), () => setHayLinterna(false))
  }

  // Full-resolution still when the browser has ImageCapture (Chrome on Android); otherwise the current video frame.
  const disparar = async () => {
    const pista = flujo.current?.getVideoTracks()[0]
    const v = vid.current
    if (!pista || !v || disparando) return
    setDisparando(true)
    let blob: Blob | null = null
    try {
      type Rango = { max?: number }
      type IC_ = { takePhoto: (o?: { imageWidth?: number; imageHeight?: number }) => Promise<Blob>; getPhotoCapabilities?: () => Promise<{ imageWidth?: Rango; imageHeight?: Rango }> }
      const IC = (window as unknown as { ImageCapture?: new (t: MediaStreamTrack) => IC_ }).ImageCapture
      if (IC) {
        const ic = new IC(pista)
        // ask for the sensor's maximum resolution (the default may be the preview size)
        const caps = await conLimite(ic.getPhotoCapabilities?.() ?? Promise.resolve(undefined), 1000).catch(() => undefined)
        const w = caps?.imageWidth?.max, h = caps?.imageHeight?.max
        blob = await conLimite(ic.takePhoto(w && h ? { imageWidth: w, imageHeight: h } : undefined).catch(() => ic.takePhoto()))
      }
    } catch { blob = null }
    if (!blob && v.videoWidth > 0) {
      const c = document.createElement('canvas')
      c.width = v.videoWidth; c.height = v.videoHeight
      c.getContext('2d')!.drawImage(v, 0, 0)
      if (!esNegra(c)) blob = await conLimite(new Promise<Blob | null>(r => c.toBlob(r, 'image/jpeg', 0.92))).catch(() => null)
    }
    setDisparando(false)
    if (!blob) { setAtascada(true); return }
    if (blob) onFoto(new File([blob], `foto_${Date.now()}.jpg`, { type: blob.type || 'image/jpeg' }))
  }

  return (
    <div className="rv-visor" role="dialog" aria-modal="true" aria-label={datos.titulo}>
      <video ref={vid} muted playsInline />
      <div className="rv-visor-barra">
        <button className="rv-visor-circulo" aria-label={t('cerrarCamara')} onClick={onCerrar}><Icono n="x" /></button>
        <div className="rv-visor-titulo"><b>{datos.titulo}</b>{datos.sub && <span>{datos.sub}</span>}</div>
        {datos.paso != null && <Puntos total={datos.total ?? 4} actual={datos.paso} etiqueta={datos.sub ?? datos.titulo} />}
      </div>
      {datos.nota && <div className="rv-visor-nota"><span>{datos.nota}</span></div>}
      {disparando && !atascada && <div className="rv-visor-espera" role="status"><span>{t('haciendoFoto')}</span></div>}
      {atascada && <div className="rv-visor-espera" role="alert">
        <p>{t('camaraAtascada')}</p>
        <button className="rv-boton principal" onClick={onNativa}>{t('camaraNativa')}</button>
      </div>}
      <div className="rv-visor-marco" aria-hidden="true" />
      <div className="rv-visor-pie">
        <p className="rv-visor-consejo" role="status">{datos.consejo}</p>
        <div className="rv-visor-controles">
          <button className="rv-visor-enlace" onClick={onNativa}>{t('camaraNativa')}</button>
          <button className="rv-disparador" aria-label={t('hacerFoto')} disabled={!lista || disparando} onClick={disparar} />
          {hayLinterna
            ? <button className="rv-visor-circulo grande" aria-label={t('linterna')} aria-pressed={linterna} onClick={alternarLinterna}><Icono n="linterna" /></button>
            : <span />}
        </div>
      </div>
    </div>
  )
}

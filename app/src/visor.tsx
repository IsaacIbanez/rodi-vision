// In-app camera viewfinder for the wheel photos ("Tarjeta" visual language, docs/DISENO.md; Isaac 2026-11-29).
// The image fills the screen and the controls float in dark translucent capsules: a top bar (close, wheel name,
// "wheel 2 of 4", progress dots), a white frame, and a bottom card with the tip, the 96 px shutter and the torch.
// It only produces a File, exactly like the native camera input did: quality check, upload and reading are
// untouched (App.tsx `Foto`). The native camera stays one tap away and is the automatic fallback when
// getUserMedia is missing or refused. It also avoids Android discarding the tab while the native camera is open.
import { useEffect, useRef, useState } from 'react'
import { t } from './i18n'
import { Icono, Puntos } from './ui'

export const puedeVisor = () => !!navigator.mediaDevices?.getUserMedia && window.isSecureContext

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
    return () => { vivo = false; flujo.current?.getTracks().forEach(tr => tr.stop()) }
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
      const IC = (window as unknown as { ImageCapture?: new (t: MediaStreamTrack) => { takePhoto: () => Promise<Blob> } }).ImageCapture
      if (IC) blob = await new IC(pista).takePhoto()
    } catch { blob = null }
    if (!blob) {
      const c = document.createElement('canvas')
      c.width = v.videoWidth; c.height = v.videoHeight
      c.getContext('2d')!.drawImage(v, 0, 0)
      blob = await new Promise<Blob | null>(r => c.toBlob(r, 'image/jpeg', 0.92))
    }
    setDisparando(false)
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

// Grabación de la vuelta 360° dentro de la app a 720p y ~2,5 Mbit/s (≈ 10 MB por 30 s),
// para no pasar del límite del túnel. Necesita HTTPS (getUserMedia). Si falla, la app
// ofrece la cámara nativa (<input capture>) como antes.
import { useEffect, useRef, useState } from 'react'
import { t } from './i18n'
import { Aviso, Icono } from './ui'

const MAX_SEG = 40

function tipoVideo(): { mime: string; ext: string } {
  for (const [mime, ext] of [['video/mp4;codecs=avc1', 'mp4'], ['video/webm;codecs=vp9', 'webm'], ['video/webm;codecs=vp8', 'webm'], ['video/webm', 'webm'], ['video/mp4', 'mp4']])
    if (typeof MediaRecorder !== 'undefined' && MediaRecorder.isTypeSupported(mime)) return { mime, ext }
  return { mime: '', ext: 'webm' }
}

export const puedeGrabar = () => !!navigator.mediaDevices?.getUserMedia && typeof MediaRecorder !== 'undefined' && window.isSecureContext

export function Grabadora({ onVideo, onCancelar }: { onVideo: (f: File) => void; onCancelar: () => void }) {
  const vid = useRef<HTMLVideoElement>(null)
  const flujo = useRef<MediaStream>()
  const rec = useRef<MediaRecorder>()
  const [grabando, setGrabando] = useState(false)
  const [seg, setSeg] = useState(0)
  const [error, setError] = useState<string>()

  useEffect(() => {
    let vivo = true
    navigator.mediaDevices.getUserMedia({
      audio: false,
      video: { facingMode: { ideal: 'environment' }, width: { ideal: 1280 }, height: { ideal: 720 }, frameRate: { ideal: 30, max: 30 } },
    }).then(s => {
      if (!vivo) return s.getTracks().forEach(tr => tr.stop())
      flujo.current = s
      if (vid.current) { vid.current.srcObject = s; vid.current.play().catch(() => {}) }
    }, () => setError(t('sinCamara')))
    return () => { vivo = false; rec.current?.state === 'recording' && rec.current.stop(); flujo.current?.getTracks().forEach(tr => tr.stop()) }
  }, [])

  useEffect(() => {
    if (!grabando) return
    const i = setInterval(() => setSeg(s => {
      if (s + 1 >= MAX_SEG) parar()
      return s + 1
    }), 1000)
    return () => clearInterval(i)
  }, [grabando])

  const empezar = () => {
    if (!flujo.current) return
    const { mime, ext } = tipoVideo()
    const trozos: Blob[] = []
    const r = new MediaRecorder(flujo.current, { ...(mime && { mimeType: mime }), videoBitsPerSecond: 2_500_000 })
    r.ondataavailable = e => { if (e.data.size) trozos.push(e.data) }
    r.onstop = () => {
      const tipo = r.mimeType || mime || 'video/webm'
      onVideo(new File(trozos, `vuelta360.${tipo.includes('mp4') ? 'mp4' : ext}`, { type: tipo.split(';')[0] }))
    }
    r.start(1000); rec.current = r; setSeg(0); setGrabando(true)
  }
  const parar = () => { if (rec.current?.state === 'recording') rec.current.stop(); setGrabando(false) }

  if (error) return <Aviso><p>{error}</p><button className="rv-boton" onClick={onCancelar}>{t('camaraNativa')}</button></Aviso>
  // T-167 "Tarjeta": full-screen camera with dark translucent capsules (same overlay as visor.tsx); this one does
  // record, so the timer and the stop square are legitimate here.
  return (
    <div className="rv-visor" role="dialog" aria-modal="true" aria-label={t('vuelta')}>
      <video ref={vid} muted playsInline />
      <div className="rv-visor-barra">
        <button className="rv-visor-circulo" aria-label={grabando ? t('pararGrabar') : t('cerrarCamara')}
          onClick={grabando ? parar : onCancelar}><Icono n="x" /></button>
        <div className="rv-visor-titulo"><b>{t('vuelta')}</b><span>{MAX_SEG} s</span></div>
      </div>
      <div className="rv-visor-pie">
        {!grabando && <p className="rv-visor-consejo" role="status">{t('consejoGrabar')}</p>}
        <div className="rv-visor-controles">
          {grabando
            ? <div className="rv-visor-tiempo" role="timer"><b>{seg} s</b><span>/ {MAX_SEG} s</span></div>
            : <button className="rv-visor-enlace" onClick={onCancelar}>{t('camaraNativa')}</button>}
          <button className={'rv-disparador' + (grabando ? ' grabando' : '')}
            aria-label={grabando ? t('pararGrabar') : t('empezarGrabar')} onClick={grabando ? parar : empezar} />
          <span />
        </div>
      </div>
    </div>
  )
}

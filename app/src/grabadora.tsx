// Grabación de la vuelta 360° dentro de la app a 720p y ~2,5 Mbit/s (≈ 10 MB por 30 s),
// para no pasar del límite del túnel. Necesita HTTPS (getUserMedia). Si falla, la app
// ofrece la cámara nativa (<input capture>) como antes.
import { useEffect, useRef, useState } from 'react'
import { t } from './i18n'
import { Aviso } from './ui'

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
  return (
    <div className="grabadora">
      <video ref={vid} muted playsInline />
      {grabando ? <span className="rec">{seg} s / {MAX_SEG} s</span> : <span className="consejo">{t('consejoGrabar')}</span>}
      {!grabando
        ? <button className="rv-boton principal" onClick={empezar}>{t('empezarGrabar')}</button>
        : <button className="rv-boton principal" onClick={parar}>{t('pararGrabar')}</button>}
      {!grabando && <button className="rv-boton" onClick={onCancelar}>{t('camaraNativa')}</button>}
    </div>
  )
}

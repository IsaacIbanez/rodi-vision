// Firma del cliente con el dedo: "conforme con el estado de entrada (daños anotados)".
import { useEffect, useRef, useState } from 'react'
import { t } from './i18n'

export function Firma({ valor, onCambio }: { valor?: string; onCambio: (png?: string) => void }) {
  const cv = useRef<HTMLCanvasElement>(null)
  const dibujando = useRef(false)
  const [vacia, setVacia] = useState(!valor)

  useEffect(() => {
    const c = cv.current!; const ctx = c.getContext('2d')!
    c.width = c.offsetWidth * 2; c.height = c.offsetHeight * 2
    ctx.scale(2, 2); ctx.lineWidth = 2.5; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.strokeStyle = '#35363a'
    if (valor) { const im = new Image(); im.onload = () => ctx.drawImage(im, 0, 0, c.offsetWidth, c.offsetHeight); im.src = valor }
  }, [])

  const punto = (e: React.PointerEvent) => {
    const r = cv.current!.getBoundingClientRect()
    return [e.clientX - r.left, e.clientY - r.top] as const
  }
  const bajar = (e: React.PointerEvent) => {
    dibujando.current = true; cv.current!.setPointerCapture(e.pointerId)
    const ctx = cv.current!.getContext('2d')!; const [x, y] = punto(e)
    ctx.beginPath(); ctx.moveTo(x, y)
  }
  const mover = (e: React.PointerEvent) => {
    if (!dibujando.current) return
    const ctx = cv.current!.getContext('2d')!; const [x, y] = punto(e)
    ctx.lineTo(x, y); ctx.stroke()
  }
  const subir = () => {
    if (!dibujando.current) return
    dibujando.current = false; setVacia(false)
    onCambio(cv.current!.toDataURL('image/png'))
  }
  const borrar = () => {
    const c = cv.current!; c.getContext('2d')!.clearRect(0, 0, c.width, c.height)
    setVacia(true); onCambio(undefined)
  }
  return (
    <div className="firma">
      <p className="ayuda">{t('firmaAyuda')}</p>
      <canvas ref={cv} onPointerDown={bajar} onPointerMove={mover} onPointerUp={subir} onPointerLeave={subir} />
      {!vacia && <button className="x no-print" onClick={borrar}>{t('borrarFirma')}</button>}
    </div>
  )
}

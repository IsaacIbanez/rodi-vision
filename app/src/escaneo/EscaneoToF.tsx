// In-flow ToF scan for the N3 capture (T-083, app side of T-064). Opens the WebXR depth session,
// takes CAPTURAS captures automatically while the tread is at 8-30 cm, then returns the same JSON
// that /escaneo.html saves ({dispositivo, etiqueta, capturas:[{resumen, mapa}]}) → /api/n3 `capturas_xr`.
import { useEffect, useRef, useState } from 'react'
import { t } from '../i18n'
import { empezar, soportado, type Captura, type Muestra, type Sesion } from './profundidad'

const CAPTURAS = 10
const CERCA_M = 0.08, LEJOS_M = 0.30
const CADA_MS = 250

export interface EscaneoXR {
  dispositivo: string
  etiqueta: { neumatico: string; rueda: string; nota: string; fecha: string }
  capturas: { resumen: Muestra; mapa: Captura }[]
}

export function EscaneoToF({ rueda, onEscaneo, onNoDisponible }: {
  rueda: string
  onEscaneo: (e: EscaneoXR) => void
  onNoDisponible: (motivo: string) => void
}) {
  const overlay = useRef<HTMLDivElement>(null)
  const ses = useRef<Sesion>()
  const capturas = useRef<{ resumen: Muestra; mapa: Captura }[]>([])
  const ultima = useRef(0)
  const ocupado = useRef(false)
  const [activo, setActivo] = useState(false)
  const [m, setM] = useState<Muestra>()
  const [n, setN] = useState(0)

  useEffect(() => () => ses.current?.parar(), [])

  const terminar = () => {
    ses.current?.parar()
    onEscaneo({
      dispositivo: navigator.userAgent,
      etiqueta: { neumatico: '', rueda, nota: 'app reception', fecha: new Date().toISOString() },
      capturas: capturas.current,
    })
  }

  const iniciar = async () => {
    const no = await soportado()
    if (no) { onNoDisponible(no); return }
    capturas.current = []; setN(0)
    try {
      ses.current = await empezar(overlay.current!, async x => {
        setM(x)
        // Auto capture: tread at the right distance, one capture every CADA_MS, until CAPTURAS
        const ok = x.centro_m != null && x.centro_m >= CERCA_M && x.centro_m <= LEJOS_M
        if (!ok || ocupado.current || x.t - ultima.current < CADA_MS || capturas.current.length >= CAPTURAS) return
        ocupado.current = true; ultima.current = x.t
        try {
          const mapa = await ses.current!.capturar()
          capturas.current.push({ resumen: x, mapa }); setN(capturas.current.length)
          if (capturas.current.length >= CAPTURAS) terminar()
        } finally { ocupado.current = false }
      }, () => setActivo(false))
      setActivo(true)
    } catch (e) {
      onNoDisponible((e as Error).message)
    }
  }

  const dist = m?.centro_m
  const enRango = dist != null && dist >= CERCA_M && dist <= LEJOS_M
  return (
    <div ref={overlay} className="rv-pila" style={activo ? { position: 'fixed', inset: 0, padding: 16, color: '#fff', zIndex: 10 } : undefined}>
      {!activo && <button className="rv-boton principal" onClick={iniciar}>{t('n3Tof')}<small>{t('n3TofSub')}</small></button>}
      {activo && <div style={{ background: 'rgba(0,0,0,.65)', borderRadius: 14, padding: 14, display: 'flex', flexDirection: 'column', gap: 8 }}>
        <b style={{ fontSize: 18 }}>{t('n3TofEscaneando')} {n}/{CAPTURAS}</b>
        <span>{dist == null ? '…' : `${(dist * 100).toFixed(0)} cm`} · {enRango ? t('n3TofQuieto') : t('n3TofDistancia')}</span>
        <span style={{ fontSize: 13, opacity: .85 }}>{t('n3TofComo')}</span>
        <div style={{ display: 'flex', gap: 8 }}>
          {n > 0 && <button className="rv-boton" onClick={terminar}>{t('n3TofYa')} ({n})</button>}
          <button className="rv-boton" onClick={() => ses.current?.parar()}>{t('cancelar')}</button>
        </div>
      </div>}
    </div>
  )
}

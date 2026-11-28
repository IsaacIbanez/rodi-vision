// Página de prueba del escaneo 3D (T-049): /escaneo.html en el S25 Ultra por el túnel (HTTPS).
// Enseña en directo qué da WebXR Depth Sensing apuntando a la banda: resolución, distancia,
// ruido (mm) y un perfil de profundidad a lo ancho. "Desar" guarda un JSON para analizarlo.
import { useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { empezar, ruidoMm, soportado, type Captura, type Muestra, type Sesion } from './escaneo/profundidad'

function Escaneo() {
  const overlay = useRef<HTMLDivElement>(null)
  const ses = useRef<Sesion>()
  const ventana = useRef<Muestra[]>([])
  const capturas = useRef<{ resumen: Muestra & { ruido_mm: number | null }; mapa: Captura }[]>([])
  const [m, setM] = useState<Muestra>()
  const [ruido, setRuido] = useState<number | null>(null)
  const [error, setError] = useState<string>()
  const [activo, setActivo] = useState(false)
  const [n, setN] = useState(0)
  // Label per tyre (dataset, D-029): tyre id + wheel + free note
  const [neum, setNeum] = useState('R01')
  const [rueda, setRueda] = useState('DI')
  const [nota, setNota] = useState('')
  const [conRGB, setConRGB] = useState<boolean>()

  const iniciar = async () => {
    setError(undefined)
    const no = await soportado(); if (no) { setError(no); return }
    try {
      ses.current = await empezar(overlay.current!, x => {
        ventana.current = [...ventana.current.filter(y => x.t - y.t < 1000), x]
        setM(x); setRuido(ruidoMm(ventana.current))
      }, () => setActivo(false))
      setActivo(true)
    } catch (e) {
      setError(`No s'ha pogut obrir la sessió amb profunditat (${(e as Error).message}). · No se pudo abrir la sesión con profundidad.`)
    }
  }
  // Full depth map + intrinsics + pose per capture (orq/D-029), plus the live summary
  const capturar = async () => {
    if (!m || !ses.current) return
    const mapa = await ses.current.capturar()
    setConRGB(!!mapa.rgb_jpeg)
    capturas.current.push({ resumen: { ...m, ruido_mm: ruido }, mapa }); setN(capturas.current.length)
  }
  // One file per tyre: <tyre>_<wheel>.json (n3 reads it as is: {dispositivo, capturas:[{resumen, mapa}]})
  const desar = () => {
    const etiqueta = { neumatico: neum.trim(), rueda, nota: nota.trim(), fecha: new Date().toISOString() }
    const blob = new Blob([JSON.stringify({ dispositivo: navigator.userAgent, etiqueta, capturas: capturas.current })], { type: 'application/json' })
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `${etiqueta.neumatico || 'R'}_${rueda}.json`; a.click()
  }
  const siguiente = () => {   // next tyre: clear captures, bump the id (R03 -> R04)
    capturas.current = []; setN(0); setNota('')
    setNeum(x => x.replace(/(\d+)$/, d => String(+d + 1).padStart(d.length, '0')))
  }
  const etiquetas = (
    <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', margin: '6px 0' }}>
      <input value={neum} onChange={e => setNeum(e.target.value.toUpperCase())} placeholder="R03" style={{ ...campo, width: 70 }} />
      <select value={rueda} onChange={e => setRueda(e.target.value)} style={campo}>{['DI', 'DD', 'TI', 'TD', '-'].map(r => <option key={r}>{r}</option>)}</select>
      <input value={nota} onChange={e => setNota(e.target.value)} placeholder="nota (veritat, llum…)" style={{ ...campo, flex: 1, minWidth: 120 }} />
    </div>
  )

  // Perfil a lo ancho en mm relativos a la mediana (si la banda tiene surcos, deberían verse como picos)
  const perfil = m?.perfil_m ?? []
  const validos = perfil.filter((x): x is number => x != null)
  const base = validos.length ? [...validos].sort((a, b) => a - b)[Math.floor(validos.length / 2)] : 0
  const puntos = perfil.map((v, i) => v == null ? null : [i * 5, 60 - Math.max(-55, Math.min(55, (v - base) * 1000 * 2))] as const)

  return (
    <div ref={overlay} style={{ fontFamily: 'system-ui, sans-serif', color: '#fff', background: activo ? 'transparent' : '#35363a', minHeight: '100vh', padding: 16, boxSizing: 'border-box' }}>
      <h2 style={{ margin: '0 0 8px', color: '#f6d100' }}>Escaneig 3D · sensor ToF (dataset)</h2>
      {!activo && <>
        <p>Apunta a la banda a 15-30 cm. Mesura què dóna la profunditat d'ARCore: resolució, soroll i perfil.</p>
        <p style={{ opacity: .8 }}>Apunta a la banda a 15-30 cm. Mide qué da la profundidad de ARCore: resolución, ruido y perfil.</p>
        {etiquetas}
        <p style={{ fontSize: 14, opacity: .9 }}>Vertical · solcs de dalt a baix · flanc EXTERIOR a la DRETA · a un pam (~15 cm) · 5+ captures quiet. · Vertical · surcos de arriba abajo · flanco EXTERIOR a la DERECHA · a un palmo · 5+ capturas quieto.</p>
        <button onClick={iniciar} style={boton}>Començar · Empezar</button>
      </>}
      {error && <p style={{ background: '#c8281e', padding: 10, borderRadius: 10 }}>⚠ {error}</p>}
      {activo && m && <div style={{ background: 'rgba(0,0,0,.6)', borderRadius: 12, padding: 10 }}>
        <div>Mapa: <b>{m.ancho}×{m.alto}</b> px</div>
        <div>Distància al centre: <b>{m.centro_m != null ? (m.centro_m * 100).toFixed(1) + ' cm' : '—'}</b></div>
        <div>1 px de profunditat ≈ <b>{m.mm_por_px != null ? m.mm_por_px.toFixed(1) + ' mm' : '—'}</b> d'ample</div>
        <div>Soroll (desv. 1 s): <b>{ruido != null ? ruido.toFixed(1) + ' mm' : '…'}</b></div>
        <svg viewBox="0 0 320 120" style={{ width: '100%', background: 'rgba(255,255,255,.1)', borderRadius: 8, marginTop: 6 }}>
          <line x1="0" y1="60" x2="320" y2="60" stroke="#888" strokeDasharray="3 3" />
          <polyline fill="none" stroke="#f6d100" strokeWidth="2" points={puntos.filter(Boolean).map(p => p!.join(',')).join(' ')} />
          <text x="4" y="12" fontSize="10" fill="#ccc">perfil horitzontal (±27 mm)</text>
        </svg>
        <div style={{ fontSize: 13, opacity: .85 }}>{neum} · {rueda} · RGB: {conRGB == null ? '?' : conRGB ? 'sí' : 'no'} · profunditat: {capturas.current[0]?.mapa.tipo_profundidad ?? '?'} · exterior → dreta</div>
        {etiquetas}
        <div style={{ display: 'flex', gap: 8, marginTop: 8, flexWrap: 'wrap' }}>
          <button onClick={capturar} style={boton}>Capturar ({n})</button>
          <button onClick={desar} disabled={!n} style={boton}>Desar {neum}_{rueda}</button>
          <button onClick={siguiente} disabled={!n} style={{ ...boton, background: '#fff' }}>Següent pneumàtic</button>
          <button onClick={() => ses.current?.parar()} style={{ ...boton, background: '#888' }}>Sortir</button>
        </div>
      </div>}
      {!activo && n > 0 && <button onClick={desar} style={{ ...boton, marginTop: 12 }}>Desar {neum}_{rueda} ({n})</button>}
    </div>
  )
}

const campo: React.CSSProperties = { fontSize: 16, padding: '8px 10px', borderRadius: 10, border: 0 }
const boton: React.CSSProperties = { fontSize: 16, fontWeight: 700, padding: '12px 14px', borderRadius: 12, border: 0, background: '#f6d100', color: '#35363a' }

createRoot(document.getElementById('root')!).render(<Escaneo />)

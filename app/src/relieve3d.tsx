// T-208 part 1 (D-050): the scanned tread as a small 3D relief on the wheel's result card. Drawn from the optional
// `relieve` of the Level 3 answer of a Face ID scan (CONTRATOS, T-182): z_mm[row][col] = mm below the rib surface
// (grooves positive, null = not seen), rows across the tread, columns along the grooves. Grooves are coloured with the
// traffic light of their REPORTED depth (estrias[].profundidad_mm) and labelled with it, never with z_mm. Touch-
// rotatable; tap = full screen. Lazy-loaded; no field → nothing (the card stays as today).
import { useEffect, useRef, useState } from 'react'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { COLOR, estadoPorMm } from './reglas'

export type Relieve = {
  celda_mm: number; filas: number; columnas: number; cobertura?: number
  z_mm: (number | null)[][]; estrias: { fila: number; u_mm?: number; profundidad_mm: number | null; zona?: string }[]
}

const EXAGERA = 2.5   // depth drawn ×2.5 so a 4 mm groove reads on a phone; the labels give the real number
const GRIS = new THREE.Color('#c9ced6')

function etiqueta(texto: string, color: string): THREE.Sprite {
  const c = document.createElement('canvas'); c.width = 256; c.height = 96
  const g = c.getContext('2d')!
  g.fillStyle = 'rgba(31,32,35,.88)'; g.beginPath(); g.roundRect(4, 8, 248, 80, 36); g.fill()
  g.fillStyle = color; g.beginPath(); g.arc(46, 48, 18, 0, Math.PI * 2); g.fill()
  g.fillStyle = '#fff'; g.font = 'bold 44px system-ui, sans-serif'; g.textBaseline = 'middle'; g.fillText(texto, 76, 50)
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(c), depthTest: false }))
  s.scale.set(44, 16.5, 1)   // mm
  return s
}

export default function Relieve3D({ relieve }: { relieve: Relieve }) {
  const lienzo = useRef<HTMLCanvasElement>(null)
  const [grande, setGrande] = useState(false)
  const pintarRef = useRef<() => void>()

  useEffect(() => {
    const canvas = lienzo.current!
    let renderer: THREE.WebGLRenderer
    try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true }) } catch { return }
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2))
    const scene = new THREE.Scene(); scene.background = new THREE.Color('#eef1f5')
    scene.add(new THREE.HemisphereLight(0xffffff, 0x8a8f99, 1.6))
    const sol = new THREE.DirectionalLight(0xffffff, 1.4); sol.position.set(-60, 120, 80); scene.add(sol)
    const { filas, columnas, celda_mm: c, z_mm, estrias } = relieve
    const ancho = (columnas - 1) * c, alto = (filas - 1) * c
    // grid: x along the grooves (columns), z across the tread (rows), y up; grooves go down
    const geo = new THREE.PlaneGeometry(ancho, alto, columnas - 1, filas - 1)
    geo.rotateX(-Math.PI / 2)
    const pos = geo.attributes.position as THREE.BufferAttribute
    const col = new Float32Array(pos.count * 3)
    const colorFila: (THREE.Color | null)[] = []
    for (let r = 0; r < filas; r++) {
      const g = estrias.reduce<typeof estrias[0] | undefined>((m, e) => (Math.abs(e.fila - r) < (m ? Math.abs(m.fila - r) : 1e9) ? e : m), undefined)
      const est = g && Math.abs(g.fila - r) <= 6 ? estadoPorMm(g.profundidad_mm) : null
      colorFila.push(est ? new THREE.Color(COLOR[est]) : null)
    }
    for (let i = 0; i < pos.count; i++) {
      const r = Math.floor(i / columnas), k = i % columnas
      const v = z_mm[r]?.[k]
      const z = v == null ? 0 : v
      pos.setY(i, -Math.max(z, -1) * EXAGERA)
      const cc = z > 0.8 && colorFila[r] ? colorFila[r]! : GRIS
      const shade = v == null ? 0.75 : 1
      col[3 * i] = cc.r * shade; col[3 * i + 1] = cc.g * shade; col[3 * i + 2] = cc.b * shade
    }
    geo.setAttribute('color', new THREE.BufferAttribute(col, 3))
    geo.computeVertexNormals()
    const malla = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.85, side: THREE.DoubleSide }))
    scene.add(malla)
    for (const e of estrias) {
      if (e.profundidad_mm == null) continue
      const est = estadoPorMm(e.profundidad_mm)
      const s = etiqueta(`${e.profundidad_mm.toFixed(1)} mm`, est ? COLOR[est] : '#999')
      s.position.set(-ancho / 2 + 10, 16, -alto / 2 + e.fila * c)
      scene.add(s)
    }
    const camera = new THREE.PerspectiveCamera(40, 1, 1, 2000)
    camera.position.set(ancho * 0.3, Math.max(ancho, alto) * 1.0, alto * 1.25)
    const controls = new OrbitControls(camera, canvas)
    controls.target.set(0, -4, 0); controls.maxPolarAngle = Math.PI * 0.48; controls.update()
    let pendiente = false
    const pintar = () => { if (pendiente) return; pendiente = true; requestAnimationFrame(() => { pendiente = false; renderer.render(scene, camera) }) }
    pintarRef.current = pintar
    const ajustar = () => {
      const w = canvas.clientWidth || 300, h = canvas.clientHeight || 180
      renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); pintar()
    }
    const ro = new ResizeObserver(ajustar); ro.observe(canvas); ajustar()
    controls.addEventListener('change', pintar)
    let abajo: [number, number] | null = null
    const down = (e: PointerEvent) => { abajo = [e.clientX, e.clientY] }
    const up = (e: PointerEvent) => { if (abajo && Math.hypot(e.clientX - abajo[0], e.clientY - abajo[1]) < 8) setGrande(g => !g) }
    canvas.addEventListener('pointerdown', down); canvas.addEventListener('pointerup', up)
    return () => {
      ro.disconnect(); controls.dispose(); canvas.removeEventListener('pointerdown', down); canvas.removeEventListener('pointerup', up)
      scene.traverse(o => { const m = o as THREE.Mesh; if (m.isMesh || (o as THREE.Sprite).isSprite) { m.geometry?.dispose(); (m.material as THREE.Material).dispose() } })
      renderer.dispose()
    }
  }, [relieve])

  return (
    <div onClick={e => e.stopPropagation()} style={grande
      ? { position: 'fixed', inset: 0, zIndex: 60, background: '#eef1f5', display: 'flex', flexDirection: 'column' }
      : { margin: '6px 0' }}>
      <canvas ref={lienzo} style={{ width: '100%', height: grande ? '100%' : 180, display: 'block', borderRadius: grande ? 0 : 10, touchAction: 'none', flex: grande ? 1 : undefined }} />
    </div>
  )
}

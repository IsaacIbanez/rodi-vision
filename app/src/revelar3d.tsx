// T-208 / D-052 (Isaac): right after the 360° video is analysed, the 3D car appears and the damages are revealed on it
// one by one — the dotted car turning, a scan sweep along it, each pin dropping on its panel with a running count,
// then the car stops on the side of the most severe damage; tap a pin = its photo, part, type and severity.
// Honest: the pins are exactly the damages of THIS result (same list as the 2D sheet), the car keeps its "similar
// model" label (D-043). Any video: a car we have a projection for (Rodi's five, xsara) uses it (T-206); any other video
// uses a generic sedan and the part anchors. Safe: lazy-loaded; any WebGL/asset error or 3 s without a model calls
// onFallo (the caller shows the 2D sheet); tap skips the animation; prefers-reduced-motion = final state at once.
import { useEffect, useRef, useState } from 'react'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import type { DanoFicha } from './ficha'
import { cargarIndice, coincide, cocheMalla, txtMalla, type Reconstruccion } from './ficha3d'
import { idioma, nombrePieza, t, textoDano } from './i18n'

const TXT = {
  ca: { analitzant: 'Analitzant el vídeo…', buscando: 'Escanejant el cotxe…', trobats: (n: number) => `${n} ${n === 1 ? 'punt feble trobat' : 'punts febles trobats'}`,
    cap: "No s'han detectat danys en aquest vídeo", saltar: 'Toca per saltar', toca: 'Toca un punt per veure la foto',
    similar: 'model similar, no és un escaneig exacte d’aquest cotxe' },
  es: { analitzant: 'Analizando el vídeo…', buscando: 'Escaneando el coche…', trobats: (n: number) => `${n} ${n === 1 ? 'punto débil encontrado' : 'puntos débiles encontrados'}`,
    cap: 'No se han detectado daños en este vídeo', saltar: 'Toca para saltar', toca: 'Toca un punto para ver la foto',
    similar: 'modelo similar, no es un escaneo exacto de este coche' },
}
const txt = () => (TXT as Record<string, typeof TXT.es>)[idioma()] ?? TXT.es
const GENERICO: Reconstruccion = { clave: '_base', firma: [], glb: '', pines: '', malla: '_base/sedan.glb' }
const PESO: Record<string, number> = { grave: 3, media: 2, leve: 1 }
const quieto = () => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches

export default function Revelar3D({ danos, matricula, onFallo, espera }: { danos: DanoFicha[]; matricula?: string; onFallo: () => void; espera?: boolean }) {
  const lienzo = useRef<HTMLCanvasElement>(null)
  const [fase, setFase] = useState<'cargando' | 'barrido' | 'pines' | 'fin'>('cargando')
  const [cuenta, setCuenta] = useState(0)
  const [sel, setSel] = useState<DanoFicha>()
  const [similar, setSimilar] = useState(true)
  const saltar = useRef<() => void>()

  useEffect(() => {
    const canvas = lienzo.current!
    let vivo = true, listo = false
    let renderer: THREE.WebGLRenderer
    try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true }) } catch { onFallo(); return }
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2))
    canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); if (vivo) onFallo() })
    const plazo = setTimeout(() => { if (vivo && !listo) onFallo() }, 3000)   // 3 s without a model → 2D sheet
    const scene = new THREE.Scene()
    scene.background = new THREE.Color(0xeef1f5)
    const camera = new THREE.PerspectiveCamera(38, 1, 0.05, 100)
    const controls = new OrbitControls(camera, canvas)
    controls.target.set(0, 0.6, 0); controls.enabled = false; controls.minDistance = 3; controls.maxDistance = 12
    controls.maxPolarAngle = Math.PI * 0.49
    scene.add(new THREE.HemisphereLight(0xffffff, 0x8a8f99, 2.2))
    const golpeables: THREE.Object3D[] = []
    const ajustar = () => {
      const w = canvas.clientWidth || 320, h = canvas.clientHeight || 300
      renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix()
    }
    const ro = new ResizeObserver(ajustar); ro.observe(canvas); ajustar()
    const orbita = (ang: number) => {   // farther on a portrait phone so the whole car (and its end pins) fits
      const R = camera.aspect < 1 ? 9.5 : 7.2, ALTO = R * 0.44
      camera.position.set(Math.cos(ang) * R, ALTO, Math.sin(ang) * R); camera.lookAt(0, 0.6, 0)
    }
    let ang = 0.9
    orbita(ang)
    // turning car while the model loads ("analysing…"), never an empty box
    let ultimo = performance.now()
    renderer.setAnimationLoop(now => { const dt = (now - ultimo) / 1000; ultimo = now; if (!listo) { ang += dt * 0.35; orbita(ang) }; renderer.render(scene, camera) })

    cargarIndice().then(async l => {
      const r = espera ? undefined : l.find(x => x.malla && coincide(x, danos, matricula))
      setSimilar(true)
      try { await cocheMalla(scene, r ?? GENERICO, danos, golpeables) } catch (e) {
        if (r) await cocheMalla(scene, GENERICO, danos, golpeables)   // projection assets failed → generic + anchors
        else throw e
      }
    }).then(() => {
      if (!vivo) return
      clearTimeout(plazo)
      if (espera) return   // T-208: while the video is analysed the generic car keeps turning (no pins, no result)
      listo = true
      // pins in walk order, hidden until they drop
      const pines: THREE.Object3D[] = []
      scene.traverse(o => { if (o.userData.pin) pines.push(o) })
      pines.sort((a, b) => ((a.userData.pin as DanoFicha).timestamp_s ?? 0) - ((b.userData.pin as DanoFicha).timestamp_s ?? 0))
      // final view: the side of the most severe damage (pins live in a Z-up group: world = (x, z, -y))
      const peor = [...pines].sort((a, b) => (PESO[(b.userData.pin as DanoFicha).gravedad ?? ''] ?? 0) - (PESO[(a.userData.pin as DanoFicha).gravedad ?? ''] ?? 0))[0]
      let angFinal = 0.9
      if (peor) {
        const c = new THREE.Box3().setFromObject(peor).getCenter(new THREE.Vector3())
        if (Math.hypot(c.x, c.z) > 0.2) angFinal = Math.atan2(c.z, c.x)
      }
      const barrido = new THREE.Mesh(new THREE.PlaneGeometry(0.06, 2.2), new THREE.MeshBasicMaterial({ color: 0x3a86ff, transparent: true, opacity: 0.55, side: THREE.DoubleSide }))
      barrido.scale.set(1, 1, 1); barrido.rotation.y = Math.PI / 2; barrido.position.set(2.4, 0.8, 0)
      const ancho = new THREE.Mesh(new THREE.PlaneGeometry(2.2, 1.7), new THREE.MeshBasicMaterial({ color: 0x3a86ff, transparent: true, opacity: 0.12, side: THREE.DoubleSide }))
      ancho.rotation.y = Math.PI / 2; ancho.position.set(2.4, 0.8, 0)
      const final = () => {
        scene.remove(barrido, ancho)
        for (const p of pines) { p.visible = true; p.position.z = 0; p.scale.setScalar(1) }
        setCuenta(pines.length); setFase('fin')
        ang = angFinal; orbita(ang)
        controls.enabled = true; controls.update()
        renderer.setAnimationLoop(null)
        controls.addEventListener('change', () => renderer.render(scene, camera))
        renderer.render(scene, camera)
      }
      let hecho = false
      const finalUnaVez = () => { if (!hecho && vivo) { hecho = true; final() } }
      saltar.current = finalUnaVez
      setTimeout(finalUnaVez, 9000)   // safety: whatever happens to the animation frames, the final state after 9 s
      if (quieto()) { finalUnaVez(); return }
      for (const p of pines) p.visible = false
      scene.add(barrido, ancho); setFase('barrido')
      const T_BARRIDO = 1.6, T_PIN = Math.min(0.55, 3.2 / Math.max(pines.length, 1))
      const t0 = performance.now()
      let caidos = 0
      renderer.setAnimationLoop(now => {
        if (!vivo) return
        const s = (now - t0) / 1000
        const asentando = s > T_BARRIDO + pines.length * T_PIN + 0.6
        if (!asentando) ang += 0.006   // slow turn; stops while settling on the worst side (else it never converges)
        orbita(ang)
        if (s < T_BARRIDO) {   // scan sweep front → rear
          const x = 2.4 - (s / T_BARRIDO) * 4.8; barrido.position.x = x; ancho.position.x = x
        } else {
          if (barrido.parent) { scene.remove(barrido, ancho); setFase('pines') }
          const k = s - T_BARRIDO
          pines.forEach((p, i) => {
            const u = (k - i * T_PIN) / 0.35
            if (u < 0) return
            if (!p.visible) { p.visible = true; caidos++; setCuenta(caidos) }
            const v = Math.min(u, 1)
            p.position.z = (1 - v) * (1 - v) * 0.9                       // drop
            p.scale.setScalar(1 + 0.35 * Math.sin(Math.min(u, 1.6) / 1.6 * Math.PI))   // short pulse
          })
          if (k > pines.length * T_PIN + 0.6) {   // turn to the side of the worst damage, then stop
            const d = Math.atan2(Math.sin(angFinal - ang), Math.cos(angFinal - ang))
            ang += d * 0.08
            if (Math.abs(d) < 0.01 || k > pines.length * T_PIN + 4) finalUnaVez()   // hard stop after 4 s
          }
        }
        renderer.render(scene, camera)
      })
    }).catch(e => { console.error(e); if (vivo) onFallo() })

    const ray = new THREE.Raycaster(), ptr = new THREE.Vector2()
    let abajo: [number, number] | null = null
    const down = (e: PointerEvent) => { abajo = [e.clientX, e.clientY] }
    const up = (e: PointerEvent) => {
      if (!abajo || Math.hypot(e.clientX - abajo[0], e.clientY - abajo[1]) > 8) return
      if (!controls.enabled) { saltar.current?.(); return }   // tap during the reveal = skip to the end
      const r = canvas.getBoundingClientRect()
      ptr.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1)
      ray.setFromCamera(ptr, camera)
      setSel(ray.intersectObjects(golpeables)[0]?.object.userData as DanoFicha | undefined)
    }
    canvas.addEventListener('pointerdown', down); canvas.addEventListener('pointerup', up)
    return () => {
      vivo = false; clearTimeout(plazo)
      renderer.setAnimationLoop(null)
      ro.disconnect(); controls.dispose(); canvas.removeEventListener('pointerdown', down); canvas.removeEventListener('pointerup', up)
      scene.traverse(o => {
        const m = o as THREE.Mesh
        if (m.isMesh || (o as THREE.Points).isPoints) { m.geometry.dispose(); (m.material as THREE.Material).dispose() }
      })
      renderer.dispose()
    }
  }, [danos, matricula])   // eslint-disable-line react-hooks/exhaustive-deps

  const x = txt()
  return (
    <div className="rv-ficha3d rv-revelar3d">
      <div style={{ position: 'relative' }}>
        <canvas ref={lienzo} style={{ width: '100%', height: 300, display: 'block', borderRadius: 12, touchAction: 'none' }} />
        {/* app T-208 check: the canvas is dark for light cars and light for dark ones → white text on a dark pill */}
        <div style={{ position: 'absolute', left: 10, top: 10, pointerEvents: 'none', fontWeight: 700, color: '#fff',
          background: 'rgba(20,22,28,.72)', borderRadius: 999, padding: '4px 12px' }} aria-live="polite">
          {espera ? x.analitzant : fase === 'cargando' || fase === 'barrido' ? x.buscando
            : danos.length ? x.trobats(cuenta) : (fase === 'fin' ? x.cap : x.buscando)}
        </div>
      </div>
      {!espera && <p className="rv-ayuda">{[fase === 'fin' ? (danos.length ? x.toca : '') : x.saltar, similar ? x.similar : txtMalla()[1]].filter(Boolean).join(' · ')}</p>}
      {sel && <div className="rv-aviso" onClick={() => setSel(undefined)}>
        <div className="rv-aviso-cuerpo">
          {sel.miniatura && <img className="rv-previa" src={sel.miniatura} alt="" />}
          <p><b>{sel.id}. {nombrePieza(sel.pieza)}</b>{sel.gravedad && ` · ${t(sel.gravedad as 'leve')}`}</p>
          <p>{textoDano(sel).linea}</p>
          {textoDano(sel).detalle && <p className="rv-ayuda">{textoDano(sel).detalle}</p>}
        </div>
      </div>}
    </div>
  )
}

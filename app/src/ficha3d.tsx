// T-157: 3D view of the damage sheet — a generic car body you can rotate, with each damage as a pin on its part.
// Port of nivel5/modelo3d/visor.html. Same geometry and pin rule as nivel5/modelo3d (Python, T-154): the car is
// built here from the damage list itself, so it works for every source (backend answer, ?demo=1, damages added by
// hand, a shared report) and offline. Model axes: +X front, +Y car's left, +Z up (rotated −90° about X for three.js).
// Loaded with import() from ficha.tsx: three.js stays out of the first bundle. It is a generic body, not a scan.
import { useEffect, useRef, useState } from 'react'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import type { DanoFicha } from './ficha'
import { idioma, nombrePieza, t, textoDano } from './i18n'

type Mat = 'carroceria' | 'plastico' | 'faro' | 'piloto' | 'cristal'
type Caja = [number, number, number, number, number, number, Mat, [number, number, number] | null]
const COLOR: Record<Mat | 'neumatico', [number, number]> = {   // [colour, opacity]
  carroceria: [0xcfd3da, 1], plastico: [0x2e2f33, 1], faro: [0xf2f2d9, 1], piloto: [0xbf1a1a, 1], cristal: [0x5a7389, 0.85], neumatico: [0x141414, 1],
}
// Generated from nivel5/modelo3d/__init__.py BOXES (keep both in sync).
const CAJAS: Record<string, Caja> = {
  carroceria: [-1.95, 1.95, -0.8, 0.8, 0.25, 0.8, 'carroceria', null],
  habitaculo: [-1.4, 0.9, -0.7, 0.7, 0.95, 1.38, 'plastico', null],
  parachoques_delantero: [1.95, 2.15, -0.86, 0.86, 0.22, 0.58, 'carroceria', [1, 0, 0]],
  rejilla: [2.0, 2.12, -0.38, 0.38, 0.58, 0.78, 'plastico', [1, 0, 0]],
  faro_delantero_izquierdo: [1.97, 2.11, 0.42, 0.8, 0.66, 0.8, 'faro', [1, 0, 0]],
  faro_delantero_derecho: [1.97, 2.11, -0.8, -0.42, 0.66, 0.8, 'faro', [1, 0, 0]],
  capo: [0.95, 1.97, -0.8, 0.8, 0.8, 0.95, 'carroceria', [0, 0, 1]],
  aleta_delantera_izquierda: [1.0, 1.95, 0.8, 0.9, 0.25, 0.95, 'carroceria', [0, 1, 0]],
  aleta_delantera_derecha: [1.0, 1.95, -0.9, -0.8, 0.25, 0.95, 'carroceria', [0, -1, 0]],
  puerta_delantera_izquierda: [0.0, 1.0, 0.8, 0.9, 0.25, 0.95, 'carroceria', [0, 1, 0]],
  puerta_delantera_derecha: [0.0, 1.0, -0.9, -0.8, 0.25, 0.95, 'carroceria', [0, -1, 0]],
  puerta_trasera_izquierda: [-1.0, 0.0, 0.8, 0.9, 0.25, 0.95, 'carroceria', [0, 1, 0]],
  puerta_trasera_derecha: [-1.0, 0.0, -0.9, -0.8, 0.25, 0.95, 'carroceria', [0, -1, 0]],
  aleta_trasera_izquierda: [-1.95, -1.0, 0.8, 0.9, 0.25, 0.95, 'carroceria', [0, 1, 0]],
  aleta_trasera_derecha: [-1.95, -1.0, -0.9, -0.8, 0.25, 0.95, 'carroceria', [0, -1, 0]],
  estribo_izquierdo: [-1.0, 1.0, 0.84, 0.93, 0.16, 0.25, 'plastico', [0, 1, 0]],
  estribo_derecho: [-1.0, 1.0, -0.93, -0.84, 0.16, 0.25, 'plastico', [0, -1, 0]],
  parachoques_trasero: [-2.15, -1.95, -0.86, 0.86, 0.22, 0.58, 'carroceria', [-1, 0, 0]],
  maletero: [-2.1, -1.95, -0.8, 0.8, 0.58, 0.95, 'carroceria', [-1, 0, 0]],
  piloto_trasero_izquierdo: [-2.13, -2.0, 0.42, 0.8, 0.74, 0.88, 'piloto', [-1, 0, 0]],
  piloto_trasero_derecho: [-2.13, -2.0, -0.8, -0.42, 0.74, 0.88, 'piloto', [-1, 0, 0]],
  parabrisas: [0.62, 0.95, -0.68, 0.68, 0.95, 1.36, 'cristal', [1, 0, 0]],
  luna_trasera: [-1.45, -1.15, -0.68, 0.68, 0.95, 1.33, 'cristal', [-1, 0, 0]],
  techo: [-1.2, 0.65, -0.72, 0.72, 1.36, 1.44, 'carroceria', [0, 0, 1]],
  cristal_delantero_izquierdo: [0.0, 0.62, 0.7, 0.74, 1.0, 1.33, 'cristal', [0, 1, 0]],
  cristal_delantero_derecho: [0.0, 0.62, -0.74, -0.7, 1.0, 1.33, 'cristal', [0, -1, 0]],
  cristal_trasero_izquierdo: [-1.15, 0.0, 0.7, 0.74, 1.0, 1.33, 'cristal', [0, 1, 0]],
  cristal_trasero_derecho: [-1.15, 0.0, -0.74, -0.7, 1.0, 1.33, 'cristal', [0, -1, 0]],
  retrovisor_izquierdo: [0.72, 0.9, 0.9, 1.06, 0.95, 1.06, 'carroceria', [0, 1, 0]],
  retrovisor_derecho: [0.72, 0.9, -1.06, -0.9, 0.95, 1.06, 'carroceria', [0, -1, 0]],
}
const RUEDA_R = 0.32, RUEDA_W = 0.22
const RUEDAS: Record<string, [number, number, number]> = {   // x, y centre, outward sign of y
  llanta_delantera_izquierda: [1.3, 0.8, 1], llanta_delantera_derecha: [1.3, -0.8, -1],
  llanta_trasera_izquierda: [-1.3, 0.8, 1], llanta_trasera_derecha: [-1.3, -0.8, -1],
}
const SINONIMOS: [string, string][] = [['paragolpes', 'parachoques'], ['guardabarros', 'aleta'], ['espejo', 'retrovisor'],
  ['luna_delantera', 'parabrisas'], ['porton', 'maletero'], ['ventanilla', 'cristal'], ['rueda', 'llanta'], ['talonera', 'estribo']]
const CENTRO_LADO: Record<string, [V3, V3]> = {
  izquierda: [[0, 0.9, 0.6], [0, 1, 0]], derecha: [[0, -0.9, 0.6], [0, -1, 0]],
  delante: [[2.15, 0, 0.45], [1, 0, 0]], detras: [[-2.15, 0, 0.45], [-1, 0, 0]],
}
type V3 = [number, number, number]

/** Point (model axes) and outward normal where a damage on `pieza` is pinned — same rule as nivel5.modelo3d.anchor. */
export function ancla(pieza = '', lado?: string): [V3, V3] {
  let p = pieza.trim().toLowerCase().replace(/ /g, '_')
  for (const [a, b] of SINONIMOS) p = p.replace(a, b)
  const r = RUEDAS[p]
  if (r) return [[r[0], r[1] + r[2] * RUEDA_W / 2, RUEDA_R], [0, r[2], 0]]
  const c = CAJAS[p]
  if (c && c[7]) {
    const [x0, x1, y0, y1, z0, z1, , n] = c
    const lo = [x0, y0, z0], hi = [x1, y1, z1]
    const pt = [(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2] as V3
    n!.forEach((v, k) => { if (v) pt[k] = v > 0 ? hi[k] : lo[k] })
    return [pt, [...n!] as V3]
  }
  const [a, b] = CENTRO_LADO[lado ?? ''] ?? [[-0.25, 0, 1.44], [0, 0, 1]]
  return [[...a] as V3, [...b] as V3]   // copies: the caller shifts the point
}

export const COLOR_GRAV: Record<string, number> = { grave: 0xd62828, media: 0xf77f00, leve: 0xf2c200 }

// ---------------------------------------------------------------- real reconstruction (T-166, Track A of T-154)
// public/reconstruccion/indice.json lists the cars with a real 3D reconstruction (research model, demo only):
// [{clave, firma: ["pieza@segundo", …], glb, pines, licencia}]. The app picks one when the damage list matches it.
export interface Reconstruccion { clave: string; firma: string[]; glb: string; pines: string; forma?: string; forma_pines?: string; malla?: string; proyeccion?: string; pintura?: number[]; matricula?: string; licencia?: string }
export const BASE = `${import.meta.env.BASE_URL}reconstruccion/`
const firma = (d: DanoFicha) => `${d.pieza}@${Math.round(d.timestamp_s ?? -1)}`
const placa = (m?: string) => (m ?? '').toUpperCase().replace(/[^0-9A-Z]/g, '')
/** T-193: the plate read from the video (or typed) also identifies the car — needed for Rodi's cars with no damage. */
export function coincide(r: Reconstruccion, danos: DanoFicha[], matricula?: string): boolean {
  if (placa(matricula).length >= 4 && placa(matricula) === placa(r.matricula)) return true
  const mias = new Set(danos.filter(d => d.pieza && d.pieza !== 'otra' && d.timestamp_s != null).map(firma))
  if (!mias.size || !r.firma.length) return false
  const iguales = r.firma.filter(f => mias.has(f)).length
  return iguales / Math.max(r.firma.length, mias.size) >= 0.8
}
let indice: Promise<Reconstruccion[]> | undefined
export const cargarIndice = () => indice ??= fetch(BASE + 'indice.json').then(r => (r.ok ? r.json() : []), () => [])
  .then(x => (Array.isArray(x) ? x : []) as Reconstruccion[], () => [])

type PinDoc = { id?: number; pieza?: string; t?: number; xyz: V3; normal?: V3 }

function pin(parent: THREE.Object3D, golpeables: THREE.Object3D[], d: DanoFicha, pt: V3, n: V3, escala = 1) {
  const normal = new THREE.Vector3(...n).normalize()
  // T-208: in the delivery comparison the pin says what changed — grey already there, amber to check, red new
  const MARCA: Record<string, number> = { ya: 0x9aa3ad, agravado: 0xf2a000, nuevo: 0xd62828 }
  const color = (d.marca ? MARCA[d.marca] : undefined) ?? COLOR_GRAV[d.gravedad ?? ''] ?? 0x3a86ff
  const cabeza = new THREE.Mesh(new THREE.SphereGeometry(0.11 * escala, 20, 14),
    new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 0.35 }))
  cabeza.position.set(...pt).addScaledVector(normal, 0.2 * escala)
  const palo = new THREE.Mesh(new THREE.CylinderGeometry(0.014 * escala, 0.014 * escala, 0.2 * escala, 8),
    new THREE.MeshStandardMaterial({ color: 0x333333 }))
  palo.position.set(...pt).addScaledVector(normal, 0.1 * escala)
  palo.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), normal)
  const zona = new THREE.Mesh(new THREE.SphereGeometry(0.24 * escala, 8, 6), new THREE.MeshBasicMaterial({ visible: false }))   // finger-sized
  zona.position.copy(cabeza.position); zona.userData = d
  // T-208: the three parts of a pin in one group (userData.pin = its damage) so the reveal can drop them one by one
  const g = new THREE.Group(); g.userData.pin = d; g.add(cabeza, palo, zona)
  parent.add(g); golpeables.push(zona)
}

function cocheGenerico(scene: THREE.Scene, danos: DanoFicha[], golpeables: THREE.Object3D[]) {
  const coche = new THREE.Group(); coche.rotation.x = -Math.PI / 2; scene.add(coche)   // Z-up model → Y-up scene
  const danadas = new Set(danos.map(d => d.pieza ?? ''))
  const material = (m: Mat | 'neumatico', pieza: string) => {
    const [c, op] = COLOR[m]
    return new THREE.MeshStandardMaterial({ color: c, transparent: op < 1, opacity: op, roughness: 0.6, metalness: 0.1,
      emissive: danadas.has(pieza) ? 0x662200 : 0x000000, emissiveIntensity: 0.35 })
  }
  for (const [nombre, [x0, x1, y0, y1, z0, z1, m]] of Object.entries(CAJAS)) {
    const caja = new THREE.Mesh(new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0), material(m, nombre))
    caja.position.set((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2); coche.add(caja)
  }
  for (const [nombre, [x, y]] of Object.entries(RUEDAS)) {
    const rueda = new THREE.Mesh(new THREE.CylinderGeometry(RUEDA_R, RUEDA_R, RUEDA_W, 24), material('neumatico', nombre))
    rueda.position.set(x, y, RUEDA_R); coche.add(rueda)   // CylinderGeometry is along Y = across the car
  }
  // Pins: several on the same part are spread 12 cm along the face (same as the Python builder)
  const vistos: Record<string, number> = {}
  for (const d of danos) {
    const [pt, n] = ancla(d.pieza, d.lado)
    const k = vistos[d.pieza ?? ''] = (vistos[d.pieza ?? ''] ?? -1) + 1
    if (k) { const eje = Math.abs(n[2]) > 0.5 || (Math.abs(n[0]) < 0.5 && Math.abs(n[2]) < 0.5) ? 0 : 1; pt[eje] += 0.12 * Math.ceil(k / 2) * (k % 2 ? 1 : -1) }
    pin(coche, golpeables, d, pt, n)
  }
}

/** Points glTF of the research reconstruction + its pins (same frame as the glTF scene). Returns its bounding box. */
let discoTex: THREE.Texture | undefined
/** 64-px round sprite with a soft edge, shared by every point cloud. */
function disco(): THREE.Texture {
  if (discoTex) return discoTex
  const c = document.createElement('canvas'); c.width = c.height = 64
  const g = c.getContext('2d')!
  const grad = g.createRadialGradient(32, 32, 0, 32, 32, 32)
  grad.addColorStop(0, 'rgba(255,255,255,1)'); grad.addColorStop(0.7, 'rgba(255,255,255,1)'); grad.addColorStop(1, 'rgba(255,255,255,0)')
  g.fillStyle = grad; g.fillRect(0, 0, 64, 64)
  discoTex = new THREE.CanvasTexture(c)
  return discoTex
}

async function cocheReal(scene: THREE.Scene, glb: string, pinesUrl: string, danos: DanoFicha[], golpeables: THREE.Object3D[]) {
  const { GLTFLoader } = await import('three/examples/jsm/loaders/GLTFLoader.js')
  const [gltf, doc] = await Promise.all([new GLTFLoader().loadAsync(BASE + glb), fetch(BASE + pinesUrl).then(x => x.json())])
  const raiz = gltf.scene
  const ext = (gltf.parser.json.materials?.[0]?.extras ?? {}) as { point_size_m?: number }
  raiz.traverse((o: THREE.Object3D) => {
    const pts = o as THREE.Points
    if (pts.isPoints) {
      const m = pts.material as THREE.PointsMaterial
      // T-179: round soft points (disc sprite) a bit larger than the voxel size → a dense, painted look instead of squares
      m.size = (ext.point_size_m ?? 0.02) * 1.5; m.sizeAttenuation = true; m.vertexColors = !!pts.geometry.getAttribute('color')
      m.map = disco(); m.alphaTest = 0.45; m.transparent = false; m.needsUpdate = true
    }
  })
  scene.add(raiz)
  raiz.updateMatrixWorld(true)
  const caja = new THREE.Box3().setFromObject(raiz)
  const escala = 1   // the cloud is normalised to a 4.2 m car: same pin size as the generic body
  const lista: PinDoc[] = Array.isArray(doc) ? doc : doc.pines ?? []
  // Pin xyz/normal are in the Z-up contract frame (like Track B): same −90° X group as the GLB root node
  const grupo = new THREE.Group(); grupo.rotation.x = -Math.PI / 2; scene.add(grupo)
  for (const p of lista) {
    // the phone's damage (thumbnail, description) for this pin: same part, nearest second
    const d = danos.filter(x => x.pieza === p.pieza)
      .sort((a, b) => Math.abs((a.timestamp_s ?? 0) - (p.t ?? 0)) - Math.abs((b.timestamp_s ?? 0) - (p.t ?? 0)))[0]
      ?? ({ id: p.id ?? 0, pieza: p.pieza, lado: 'delante', descripcion: '' } as unknown as DanoFicha)
    const n = p.normal ?? ([p.xyz[0], p.xyz[1], p.xyz[2] - 0.6] as V3)   // fallback: away from the car's centre
    pin(grupo, golpeables, d, p.xyz, n, escala)
  }
  return { caja, raiz }
}

// T-183 / D-043: clean "blueprint" mesh of the body type (Kenney Car Kit, CC0), scaled to the car measured by VGGT,
// with the damages projected from the video cameras (n3, T-186: proyeccion.json, contract frame, origin = centre of
// the footprint on the ground). malla.glb: glTF Y-up, front +X, up +Y, car's left −Z, centred, wheels on y = 0.
const TXT_MALLA = { ca: ['Cotxe similar', 'núvol de punts d’un cotxe similar del mateix tipus; danys projectats des de les càmeres del vídeo'],
  es: ['Coche similar', 'nube de puntos de un coche similar del mismo tipo; daños proyectados desde las cámaras del vídeo'] }
export const txtMalla = () => (TXT_MALLA as Record<string, string[]>)[idioma()] ?? TXT_MALLA.es
type Proyeccion = { color_real?: string; danos?: (PinDoc & { id?: number; t?: number })[] }

/** Mesh surface → points, area-weighted (n3's nivel5/proyeccion/visor.html "dotted" style). Nil 04:35-04:36: one colour
 *  for the whole car — the REAL paint (proyeccion.json color_real) — shaded by |face normal · light| 0.6..1.1, opaque.
 *  World coordinates. */
export function puntear(mallas: THREE.Mesh[], n: number, pintura: THREE.Color): THREE.Points {
  const tris: { a: THREE.Vector3; b: THREE.Vector3; c: THREE.Vector3; luz: number }[] = [], cum: number[] = []
  let acc = 0
  const A = new THREE.Vector3(), B = new THREE.Vector3(), C = new THREE.Vector3(), N = new THREE.Vector3()
  const L = new THREE.Vector3(0.45, 0.8, 0.4).normalize()
  for (const m of mallas) {
    const g = m.geometry.index ? m.geometry.toNonIndexed() : m.geometry
    const pos = g.attributes.position
    for (let i = 0; i + 2 < pos.count; i += 3) {
      A.fromBufferAttribute(pos, i).applyMatrix4(m.matrixWorld); B.fromBufferAttribute(pos, i + 1).applyMatrix4(m.matrixWorld)
      C.fromBufferAttribute(pos, i + 2).applyMatrix4(m.matrixWorld)
      N.subVectors(B, A).cross(new THREE.Vector3().subVectors(C, A))
      const area = N.length() / 2
      if (!(area > 0)) continue
      acc += area; cum.push(acc)
      tris.push({ a: A.clone(), b: B.clone(), c: C.clone(), luz: 0.6 + 0.5 * Math.abs(N.normalize().dot(L)) })
    }
  }
  const P = new Float32Array(n * 3), Cc = new Float32Array(n * 3)
  for (let q = 0; q < n && tris.length; q++) {
    let lo = 0, hi = cum.length - 1; const r = Math.random() * acc
    while (lo < hi) { const mid = (lo + hi) >> 1; if (cum[mid] < r) lo = mid + 1; else hi = mid }
    const t = tris[lo]; let r1 = Math.random(), r2 = Math.random(); if (r1 + r2 > 1) { r1 = 1 - r1; r2 = 1 - r2 }
    const w0 = 1 - r1 - r2
    P[3 * q] = w0 * t.a.x + r1 * t.b.x + r2 * t.c.x; P[3 * q + 1] = w0 * t.a.y + r1 * t.b.y + r2 * t.c.y; P[3 * q + 2] = w0 * t.a.z + r1 * t.b.z + r2 * t.c.z
    const k = t.luz * (0.95 + 0.1 * Math.random())   // slight grain, like a scanned cloud
    Cc[3 * q] = Math.min(1, pintura.r * k); Cc[3 * q + 1] = Math.min(1, pintura.g * k); Cc[3 * q + 2] = Math.min(1, pintura.b * k)
  }
  const gp = new THREE.BufferGeometry()
  gp.setAttribute('position', new THREE.BufferAttribute(P, 3)); gp.setAttribute('color', new THREE.BufferAttribute(Cc, 3))
  return new THREE.Points(gp, new THREE.PointsMaterial({ vertexColors: true, size: 0.02, sizeAttenuation: true, map: disco(), alphaTest: 0.3 }))
}

export async function cocheMalla(scene: THREE.Scene, r: Reconstruccion, danos: DanoFicha[], golpeables: THREE.Object3D[]) {
  const { GLTFLoader } = await import('three/examples/jsm/loaders/GLTFLoader.js')
  const json = (u?: string) => (u ? fetch(BASE + u).then(x => (x.ok ? x.json() : undefined), () => undefined) : Promise.resolve(undefined))
  const [gltf, proy, pines] = await Promise.all([new GLTFLoader().loadAsync(BASE + r.malla!), json(r.proyeccion) as Promise<Proyeccion | undefined>, json(r.pines)])
  const raiz = gltf.scene
  const mallas: THREE.Mesh[] = []
  raiz.traverse((o: THREE.Object3D) => { if ((o as THREE.Mesh).isMesh) mallas.push(o as THREE.Mesh) })
  // same placement n3 used to project the damages (T-186): uniform scale to a 4.2 m length, centred, wheels on the ground
  raiz.updateMatrixWorld(true)
  const b0 = new THREE.Box3().setFromObject(raiz), k = 4.2 / (b0.max.x - b0.min.x)
  raiz.scale.setScalar(k)
  raiz.position.set(-k * (b0.min.x + b0.max.x) / 2, -k * b0.min.y, -k * (b0.min.z + b0.max.z) / 2)
  scene.add(raiz)
  raiz.updateMatrixWorld(true)
  // paint: n3's colour measured on the doors of the VGGT cloud > the sheet's colour word > slate blue
  const pintura = new THREE.Color(0x334455)
  if (proy?.color_real) pintura.set(proy.color_real); else if (r.pintura) pintura.setRGB(r.pintura[0], r.pintura[1], r.pintura[2], THREE.SRGBColorSpace)
  scene.add(puntear(mallas, 90000, pintura))   // Nil 07:05: lower density (rounded curves tried and dropped, 07:05)
  const clara = pintura.getHSL({ h: 0, s: 0, l: 0 }).l > 0.45   // light paint → dark backdrop, dark paint → light one
  scene.background = new THREE.Color(clara ? 0x252b34 : 0xeef1f5)   // Nil 04:35: the dotted point-cloud look, on the similar-car mesh
  for (const m of mallas) m.visible = false
  const suelo = new THREE.Mesh(new THREE.CircleGeometry(3.15, 48), new THREE.MeshStandardMaterial({ color: clara ? 0x3a414c : 0xdfe3e8 }))
  suelo.rotation.x = -Math.PI / 2; suelo.position.y = -0.002; scene.add(suelo)
  raiz.updateMatrixWorld(true)
  const caja = new THREE.Box3().setFromObject(raiz)
  const grupo = new THREE.Group(); grupo.rotation.x = -Math.PI / 2; scene.add(grupo)   // contract Z-up → scene Y-up
  // T-206 (Isaac 07:30): ONE pin per damage of THIS result, so each pin opens the photo of its own damage. The
  // projected position is taken only from the projection of the same damage (same id and time, or same part — also
  // the mirrored name n3 corrected by camera side — within 3 s, each used once); otherwise the part anchor. A projected
  // point on the side opposite to the damage's side is never used.
  const lista: PinDoc[] = proy?.danos?.filter(p => p.xyz) ?? (Array.isArray(pines) ? pines : pines?.pines ?? [])
  const usados = new Set<PinDoc>()
  const dt = (d: DanoFicha, p: PinDoc) => Math.abs((d.timestamp_s ?? 0) - (p.t ?? 0))
  const mismoLado = (d: DanoFicha, p: PinDoc) => {
    const lado = (p as PinDoc & { lado?: string }).lado ?? d.lado
    return !((lado === 'izquierda' && p.xyz[1] < -0.15) || (lado === 'derecha' && p.xyz[1] > 0.15))
  }
  const vistos: Record<string, number> = {}
  for (const d of danos) {
    const libres = lista.filter(p => !usados.has(p) && mismoLado(d, p))
    const p = libres.find(p => p.id === d.id && dt(d, p) <= 1.5)
      ?? libres.filter(p => (p.pieza === d.pieza || (p as PinDoc & { pieza_detectada?: string }).pieza_detectada === d.pieza) && dt(d, p) <= 3)
        .sort((a, b) => dt(d, a) - dt(d, b))[0]
    if (p) { usados.add(p); pin(grupo, golpeables, d, p.xyz, p.normal ?? ([p.xyz[0], p.xyz[1], p.xyz[2] - 0.6] as V3)); continue }
    const [pt, n] = ancla(d.pieza, d.lado)   // no projection for this damage: its part, never the opposite side
    const k = vistos[d.pieza ?? ''] = (vistos[d.pieza ?? ''] ?? -1) + 1
    if (k) pt[Math.abs(n[0]) > 0.5 ? 1 : 0] += 0.12 * Math.ceil(k / 2) * (k % 2 ? 1 : -1)
    // T-208: the anchors belong to the box car; snap them onto THIS mesh (ray from outside along −normal, first hit).
    // Contract frame (Z-up) ↔ scene (Y-up): (x, y, z) → (x, z, −y).
    const o = new THREE.Vector3(pt[0] + n[0] * 2, pt[2] + n[2] * 2, -(pt[1] + n[1] * 2))
    const dir = new THREE.Vector3(-n[0], -n[2], n[1]).normalize()
    const hit = new THREE.Raycaster(o, dir, 0, 6).intersectObjects(mallas, false)[0]
    if (hit) { pt[0] = hit.point.x; pt[1] = -hit.point.z; pt[2] = hit.point.y }
    pin(grupo, golpeables, d, pt, n)
  }
  return caja
}

// Layers of a completed reconstruction (n3, T-154): mirrored half and translucent reference body, by node name
type Capas = { simetria: boolean; carcasa: boolean }
function aplicarCapas(raiz: THREE.Object3D | undefined, c: Capas) {
  raiz?.traverse((o: THREE.Object3D) => {
    if (o.name.startsWith('nube_simetria')) o.visible = c.simetria
    else if (o.name.startsWith('carcasa')) o.visible = c.carcasa
  })
}
const tieneCapa = (raiz: THREE.Object3D | undefined, prefijo: string) => {
  let si = false; raiz?.traverse((o: THREE.Object3D) => { if (o.name.startsWith(prefijo)) si = true }); return si
}

export default function Ficha3D({ danos, matricula }: { danos: DanoFicha[]; matricula?: string }) {
  const lienzo = useRef<HTMLCanvasElement>(null)
  const [sel, setSel] = useState<DanoFicha>()
  const [recon, setRecon] = useState<Reconstruccion>()
  const [modo, setModo] = useState<'malla' | 'real' | 'forma' | 'generico'>('malla')
  const [cargando, setCargando] = useState(false)
  const [fallo, setFallo] = useState(false)
  const [capas, setCapas] = useState<Capas>({ simetria: true, carcasa: false })   // T-179: the cloud alone by default
  const [hay, setHay] = useState({ simetria: false, carcasa: false })
  const raizRef = useRef<THREE.Object3D>()
  const pintarRef = useRef<() => void>()
  useEffect(() => { aplicarCapas(raizRef.current, capas); pintarRef.current?.() }, [capas])
  useEffect(() => { cargarIndice().then(l => setRecon(l.find(r => coincide(r, danos, matricula)))) }, [danos, matricula])
  const conMalla = !!recon?.malla && modo === 'malla' && !fallo
  const real = !!recon && (modo === 'real' || (modo === 'malla' && !recon.malla) || (modo === 'forma' && !!recon.forma)) && !fallo

  useEffect(() => {
    const canvas = lienzo.current!
    let vivo = true
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true })
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2))
    const scene = new THREE.Scene()
    scene.background = new THREE.Color(0xf2f4f7)
    const camera = new THREE.PerspectiveCamera(40, 1, 0.01, 1000)
    camera.position.set(4.4, 2.8, 4.4)
    const controls = new OrbitControls(camera, canvas)
    controls.target.set(0, 0.6, 0); controls.minDistance = 3; controls.maxDistance = 12; controls.maxPolarAngle = Math.PI * 0.49
    scene.add(new THREE.HemisphereLight(0xffffff, 0x8a8f99, 2.2))
    const sol = new THREE.DirectionalLight(0xffffff, 1.6); sol.position.set(4, 8, 5); scene.add(sol)
    const golpeables: THREE.Object3D[] = []

    // Render on demand only (no loop): battery and heat on stage. Hidden/off-screen → nothing is drawn.
    let pendiente = false
    const pintar = () => { if (pendiente) return; pendiente = true; requestAnimationFrame(() => { pendiente = false; if (vivo) renderer.render(scene, camera) }) }
    const ajustar = () => {
      const w = canvas.clientWidth || 300, h = canvas.clientHeight || 220
      renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); pintar()
    }
    controls.addEventListener('change', pintar)
    pintarRef.current = pintar
    const ro = new ResizeObserver(ajustar); ro.observe(canvas); ajustar()

    if (conMalla) {
      setCargando(true)
      cocheMalla(scene, recon!, danos, golpeables).then(caja => {
        if (!vivo) return
        const c = caja.getCenter(new THREE.Vector3()), r = caja.getSize(new THREE.Vector3()).length()
        controls.target.copy(c); controls.minDistance = r * 0.4; controls.maxDistance = r * 3
        camera.position.copy(c).add(new THREE.Vector3(r * 0.75, r * 0.45, r * 0.75)); controls.update()
        setCargando(false); pintar()
      }, e => { console.error(e); if (vivo) { setCargando(false); setFallo(true) } })   // → generic body
    } else if (real) {
      setCargando(true)
      const conForma = modo === 'forma' && !!recon!.forma
      cocheReal(scene, conForma ? recon!.forma! : recon!.glb, conForma ? recon!.forma_pines ?? recon!.pines : recon!.pines, danos, golpeables).then(({ caja, raiz }) => {
        if (!vivo) return
        raizRef.current = raiz
        setHay({ simetria: tieneCapa(raiz, 'nube_simetria'), carcasa: tieneCapa(raiz, 'carcasa') })
        setCapas(c => { aplicarCapas(raiz, c); return c })
        const c = caja.getCenter(new THREE.Vector3()), r = caja.getSize(new THREE.Vector3()).length()
        controls.target.copy(c); controls.minDistance = r * 0.3; controls.maxDistance = r * 3; controls.maxPolarAngle = Math.PI
        camera.near = r / 500; camera.far = r * 20; camera.updateProjectionMatrix()
        camera.position.copy(c).add(new THREE.Vector3(r * 0.6, r * 0.4, r * 0.6)); controls.update()
        setCargando(false); pintar()
      }, e => { console.error(e); if (vivo) { setCargando(false); setFallo(true) } })   // → generic body
    } else {
      const suelo = new THREE.Mesh(new THREE.CircleGeometry(4.5, 48), new THREE.MeshStandardMaterial({ color: 0xdfe3e8 }))
      suelo.rotation.x = -Math.PI / 2; scene.add(suelo)
      cocheGenerico(scene, danos, golpeables)
    }

    const ray = new THREE.Raycaster(), ptr = new THREE.Vector2()
    let abajo: [number, number] | null = null
    const down = (e: PointerEvent) => { abajo = [e.clientX, e.clientY] }
    const up = (e: PointerEvent) => {
      if (!abajo || Math.hypot(e.clientX - abajo[0], e.clientY - abajo[1]) > 8) return   // a drag, not a tap
      const r = canvas.getBoundingClientRect()
      ptr.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1)
      ray.setFromCamera(ptr, camera)
      setSel(ray.intersectObjects(golpeables)[0]?.object.userData as DanoFicha | undefined)
    }
    canvas.addEventListener('pointerdown', down); canvas.addEventListener('pointerup', up)
    return () => {
      vivo = false
      raizRef.current = undefined; pintarRef.current = undefined
      ro.disconnect(); controls.dispose(); canvas.removeEventListener('pointerdown', down); canvas.removeEventListener('pointerup', up)
      scene.traverse((o: THREE.Object3D) => {
        const m = o as THREE.Mesh
        if (m.isMesh || (o as THREE.Points).isPoints) { m.geometry.dispose(); (m.material as THREE.Material).dispose() }
      })
      renderer.dispose()
    }
  }, [danos, real, conMalla, recon, modo])

  return (
    <div className="rv-ficha3d">
      {recon && !fallo && <div className="rv-segmentos" role="group" aria-label={t('vista3d')}>
        {recon.malla && <button aria-pressed={modo === 'malla'} onClick={() => setModo('malla')}>{txtMalla()[0]}</button>}
        <button aria-pressed={modo === 'real' || (modo === 'malla' && !recon.malla)} onClick={() => setModo('real')}>{t('real3d')}</button>
        <button aria-pressed={modo === 'generico'} onClick={() => setModo('generico')}>{t('modeloGenerico3d')}</button>
      </div>}
      {real && modo !== 'forma' && (hay.simetria || hay.carcasa) && <div className="rv-segmentos" role="group" aria-label={t('capas3d')}>
        {hay.simetria && <button aria-pressed={capas.simetria} onClick={() => setCapas(c => ({ ...c, simetria: !c.simetria }))}>{t('simetria3d')}</button>}
        {hay.carcasa && <button aria-pressed={capas.carcasa} onClick={() => setCapas(c => ({ ...c, carcasa: !c.carcasa }))}>{t('carcasa3d')}</button>}
      </div>}
      <canvas ref={lienzo} style={{ width: '100%', height: 260, display: 'block', borderRadius: 12, touchAction: 'none' }} />
      <p className="rv-ayuda">{cargando ? t('cargando3d') : danos.length ? t('toca3d') : t('sinDanos')} · {conMalla ? txtMalla()[1] : modo === 'forma' && real ? t('formaNota3d') : real ? t('recerca3d') : t('generico3d')}</p>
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

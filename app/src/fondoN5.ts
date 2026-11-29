// Level 5 analysis in the background (T-116): a cold /api/n5 takes ~45 s, so the job lives outside the 360° screen.
// The receptionist can press "continue without waiting": when the damages arrive they land in the sheet/report.
import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import * as api from './api'
import { fotograma, type DanoFicha } from './ficha'
import type { RespuestaN5 } from './types'

export interface TrabajoN5 {
  inicio: number
  listo: boolean
  danos?: DanoFicha[]
  avisos?: string[]
  error?: unknown
  analisis?: RespuestaN5['analisis']   // D-037
  matricula?: string                    // plate read from the video (T-193: the 3D tab finds the car by plate)
  miniaturas: Record<number, string>
}
const trabajos: Record<string, TrabajoN5 | undefined> = {}
const subs = new Set<() => void>()
const poner = (clave: string, t: TrabajoN5) => { trabajos[clave] = t; subs.forEach(f => f()) }

/** Sends the video and keeps the result under `clave` (one job per key; a new video replaces the old one). */
export function lanzarN5(clave: string, video: File) {
  const inicio = Date.now()
  poner(clave, { inicio, listo: false, miniaturas: {} })
  const vivo = () => trabajos[clave]?.inicio === inicio
  api.detectarDanos(video).then(async res => {
    if (!vivo()) return
    const danos = res.danos.map((d, i) => ({ ...d, id: i + 1 })) as DanoFicha[]
    // No analysis (no quota / key / network): an empty list is NOT a clean car (D-037) — keep what the screen has
    const analisis = res.analisis ?? 'completo'
    poner(clave, { inicio, listo: true, danos: analisis === 'no_disponible' ? undefined : danos, avisos: res.avisos ?? [], analisis, matricula: res.matricula ?? undefined, miniaturas: {} })
    if (analisis === 'no_disponible') return
    // Photo of each damage, taken from the video itself on the phone
    for (const d of danos) if (d.timestamp_s != null) {
      const m = await fotograma(video, d.timestamp_s)
      if (m && vivo()) poner(clave, { ...trabajos[clave]!, miniaturas: { ...trabajos[clave]!.miniaturas, [d.id]: m } })
    }
  }, error => { if (vivo()) poner(clave, { inicio, listo: true, error, miniaturas: {} }) })
}

/** Drops the job (new reception): a late result must not land on the next car. */
export function olvidarN5(clave: string) { delete trabajos[clave]; subs.forEach(f => f()) }

/** Current job under `clave`, outside React (to decide the first screen state). */
export const trabajoN5 = (clave: string): TrabajoN5 | undefined => trabajos[clave]

export function useTrabajoN5(clave: string): TrabajoN5 | undefined {
  return useSyncExternalStore(cb => { subs.add(cb); return () => { subs.delete(cb) } }, () => trabajos[clave])
}

const esManual = (d: DanoFicha) => d.pieza === 'otra'   // added by hand in PasoVideo

/**
 * Merges the job result into a damage list owned by a screen: detected damages + the ones added by hand
 * meanwhile (renumbered after them); later, each photo as it is extracted. Damages deleted by hand stay deleted.
 */
export function useFusionN5(clave: string, setDanos: (f: (prev: DanoFicha[] | undefined) => DanoFicha[] | undefined) => void) {
  const tr = useTrabajoN5(clave)
  const fusionado = useRef<number>()
  useEffect(() => {
    if (!tr?.listo || !tr.danos) return
    if (fusionado.current !== tr.inicio) {
      fusionado.current = tr.inicio
      const auto = tr.danos
      setDanos(prev => [...auto, ...(prev ?? []).filter(esManual).map((d, i) => ({ ...d, id: auto.length + i + 1 }))])
    }
    const mini = tr.miniaturas
    if (Object.keys(mini).length)
      setDanos(prev => prev?.map(d => !esManual(d) && !d.miniatura && mini[d.id] ? { ...d, miniatura: mini[d.id] } : d))
  }, [tr])
  return tr
}

/** Seconds since `desde`, refreshed every second (progress of the wait). */
export function useSegundos(desde?: number): number {
  const [, tic] = useState(0)
  useEffect(() => {
    if (desde == null) return
    const id = setInterval(() => tic(x => x + 1), 1000)
    return () => clearInterval(id)
  }, [desde])
  return desde == null ? 0 : Math.round((Date.now() - desde) / 1000)
}

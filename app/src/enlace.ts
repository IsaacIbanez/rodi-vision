// Client report by link/QR without a database: the report is compressed into the URL
// (#r=<deflate+base64url>). Whoever opens the link sees the read-only view.
import type { Dano, Informe } from './types'

export interface InformeCompartido {
  matricula: string
  fecha: string                    // ISO
  seg: number                      // duration of the inspection
  medidas: Record<string, string>  // position → "205/55 R16 91V"
  inf: Informe
  danos: (Pick<Dano, 'id' | 'lado' | 'descripcion'> & Partial<Pick<Dano, 'pieza' | 'tipo' | 'gravedad'>> & { miniatura?: string })[]
}

const b64url = (b: Uint8Array) => btoa(String.fromCharCode(...b)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '')
const desdeB64url = (s: string) => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0))

async function transformar(datos: Uint8Array, flujo: CompressionStream | DecompressionStream) {
  const salida = new Blob([datos as BlobPart]).stream().pipeThrough(flujo)
  return new Uint8Array(await new Response(salida).arrayBuffer())
}

export async function crearEnlace(x: InformeCompartido): Promise<string> {
  // Photos do not fit in a QR code: the link only carries the text.
  const sinFotos = { ...x, danos: x.danos.map(({ miniatura: _, ...d }) => d) }
  const comp = await transformar(new TextEncoder().encode(JSON.stringify(sinFotos)), new CompressionStream('deflate-raw'))
  return `${location.origin}${location.pathname}#r=${b64url(comp)}`
}

export async function leerEnlace(hash = location.hash): Promise<InformeCompartido | null> {
  if (!hash.startsWith('#r=')) return null
  try {
    const bytes = await transformar(desdeB64url(hash.slice(3)), new DecompressionStream('deflate-raw'))
    return JSON.parse(new TextDecoder().decode(bytes))
  } catch { return null }
}

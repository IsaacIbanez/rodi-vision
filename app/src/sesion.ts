// Keeps the reception in progress in sessionStorage. On Android, opening the native camera can make
// the browser discard the tab and reload it on return: this resumes where it was.
const PREFIJO = 'rodi-sesion:'

export function cargar<T>(clave: string, defecto: T): T {
  try {
    const v = sessionStorage.getItem(PREFIJO + clave)
    return v ? JSON.parse(v) as T : defecto
  } catch { return defecto }
}

export function guardar(clave: string, valor: unknown) {
  try { sessionStorage.setItem(PREFIJO + clave, JSON.stringify(valor)) }
  catch {
    // Out of space (damage photos): store without thumbnails
    try { sessionStorage.setItem(PREFIJO + clave, JSON.stringify(valor, (k, v) => k === 'miniatura' ? undefined : v)) } catch { /* nothing to do */ }
  }
}

export function borrarSesion() {
  Object.keys(sessionStorage).filter(k => k.startsWith(PREFIJO)).forEach(k => sessionStorage.removeItem(k))
}

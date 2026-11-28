// Guarda la recepción en curso en sessionStorage. En Android, al abrir la cámara nativa el
// navegador a veces descarta la pestaña y la recarga al volver: así se sigue donde estaba.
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
    // Sin espacio (fotos de daños): se guarda sin miniaturas
    try { sessionStorage.setItem(PREFIJO + clave, JSON.stringify(valor, (k, v) => k === 'miniatura' ? undefined : v)) } catch { /* nada */ }
  }
}

export function borrarSesion() {
  Object.keys(sessionStorage).filter(k => k.startsWith(PREFIJO)).forEach(k => sessionStorage.removeItem(k))
}

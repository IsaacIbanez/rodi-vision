// Tipos según docs/CONTRATOS.md (v2)
export type Posicion = 'DI' | 'DD' | 'TI' | 'TD'
export type Zona = 'interior' | 'centro' | 'exterior'
export type Origen = 'auto' | 'manual'

export interface DatosNeumatico {
  ancho_mm: number | null
  perfil_pct: number | null
  construccion: string | null
  llanta_pulgadas: number | null
  indice_carga: number | null
  carga_kg?: number | null
  codigo_velocidad: string | null
  velocidad_kmh?: number | null
  dot: { semana: number | null; anyo: number | null; edad_anyos: number | null } | null
  texto_leido?: string
  motor_usado?: string          // N2 (D-014): local | barato | local+barato | completo
  coste_estimado_eur?: number
  segundos?: number
  confianza: number
  origen: Origen
  avisos: string[]
}

export interface Profundidad {
  posicion: Posicion
  profundidad_mm: Record<Zona, number | null>
  anotada?: string              // N3 (D-013): imagen con la medida superpuesta (data URL o ruta)
  anotadas?: string[]
  explicacion?: string
  confianza: number
  origen: Origen
  avisos: string[]
}

export interface Vehiculo {
  matricula: string
  idioma?: 'ca' | 'es'  // N4: idioma de los textos del informe (opcional, por defecto es)
  neumaticos: Partial<Record<Posicion, { datos?: DatosNeumatico; profundidad?: Profundidad }>>
}

export type Estado = 'ilegal' | 'cambiar' | 'planificar' | 'correcto'

export interface Informe {
  neumaticos: Partial<Record<Posicion, { min_mm: number | null; estado: Estado | null; edad_anyos: number | null; avisos: string[] }>>
  recomendaciones: { prioridad: 'alta' | 'media' | 'baja'; codigo: string; texto: string }[]
  resumen_cliente: string
}

export interface Dano {
  id: number
  pieza: string
  lado: 'delante' | 'detras' | 'izquierda' | 'derecha'
  tipo: string
  gravedad: 'leve' | 'media' | 'grave'
  descripcion: string
  timestamp_s?: number
  frame?: string
  confianza: number
}

export const POSICIONES: Posicion[] = ['DI', 'DD', 'TI', 'TD']
export const ZONAS: Zona[] = ['interior', 'centro', 'exterior']
export const NOMBRE_POS: Record<Posicion, string> = {
  DI: 'Delantero izquierdo', DD: 'Delantero derecho', TI: 'Trasero izquierdo', TD: 'Trasero derecho',
}

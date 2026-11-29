// Types following docs/CONTRATOS.md (v2)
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
  texto_leido?: string           // N2: "205/55 R16 91V · DOT EJ8J 3RT1 3423 · fecha 3423"
  // ---- N2 extras (optional; see nivel2/api.py) ----
  motor_usado?: string           // D-014: local | barato | local+barato | completo | ninguno
  // T-150: a read happened but no valid size came out → the photo must be retaken (avisos[0] says how)
  repetir?: boolean
  motivo_repetir?: 'demasiado_lejos' | 'borrosa' | 'oscura' | 'sin_texto'
  altura_texto_px?: number
  coste_estimado_eur?: number    // 0 when local
  tiempo_s?: number              // seconds leer_flanco took
  /** @deprecated old name of tiempo_s */
  segundos?: number
  modelo_ia?: string             // e.g. "gemini:gemini-3.5-flash-lite"
  dot_completo?: string | null   // "DOT EJ8J 3RT1 3423"
  dot_fecha?: string | null      // "3423" (week + year)
  marca_modelo?: string          // "Michelin Primacy 4"
  lecturas?: number              // number of reads that voted
  acuerdo?: Record<'medida' | 'servicio' | 'dot', 'unanime' | 'mayoria' | 'uno' | 'empate' | 'nada'>
  xl?: boolean; runflat?: boolean; ms?: boolean; zr?: boolean
  confianza: number
  origen: Origen
  avisos: string[]
}

export interface Profundidad {
  posicion: Posicion
  profundidad_mm: Record<Zona, number | null>
  anotada?: string              // N3 (D-013): image with the measurement drawn on it (data URL or path)
  anotadas?: string[]
  explicacion?: string
  metodo_usado?: string         // N3: testigo | tof | … (how it was measured)
  /** N3 Face ID scan (T-122): correction applied to the raw sensor reading; present → result is "orientativa". */
  // Fields are optional: tof's model changes (T-134: `ganancia` became `factor` + `w0_mm` width-aware correction).
  calibracion?: { sensor?: string; factor?: number; ganancia?: number; w0_mm?: number; ancho_mm?: number; neumaticos?: number;
                  lectura_mm?: Partial<Record<Zona, number | null>> }
  confianza: number
  origen: Origen
  avisos: string[]
}

export interface Vehiculo {
  matricula: string
  idioma?: 'ca' | 'es'  // N4: language of the report texts (optional, default es)
  neumaticos: Partial<Record<Posicion, { datos?: DatosNeumatico; profundidad?: Profundidad }>>
}

export type Estado = 'ilegal' | 'cambiar' | 'planificar' | 'correcto'

export interface Informe {
  neumaticos: Partial<Record<Posicion, { min_mm: number | null; estado: Estado | null; edad_anyos: number | null; avisos: string[] }>>
  recomendaciones: { prioridad: 'alta' | 'media' | 'baja'; codigo: string; texto: string }[]
  resumen_cliente: string
}

// N5 (D-012). Closed list of parts in nivel5/README.md.
export type TipoDano = 'rayon' | 'golpe' | 'abolladura' | 'rotura' | 'llanta_rascada'
  | 'picotazo' | 'pintura' | 'optica_opaca' | 'falta_pieza' | 'otro'
export type Seguridad = 'alta' | 'media-alta' | 'media' | 'media-baja' | 'baja'

export interface Dano {
  id: number
  pieza: string                  // snake_case, e.g. puerta_trasera_derecha
  lado: 'delante' | 'detras' | 'izquierda' | 'derecha'
  tipo: TipoDano | string
  gravedad: 'leve' | 'media' | 'grave'
  descripcion: string            // the "Desperfecto" column of Rodi's sheet
  timestamp_s?: number
  frame?: string                 // "frames/<video_id>/<file>.jpg" (served by the backend under /frames)
  confianza: number
  // ---- Rodi sheet fields (optional, D-012) ----
  zona?: string                  // "Paragolpes delantero, esquina izquierda"
  seguridad?: Seguridad          // confidence in words
  t_ini?: number; t_fin?: number
  donde_se_ve?: string           // "0:10-0:13"
  vistas?: number
}

/** Response of POST /api/n5. */
export interface RespuestaN5 {
  danos: Dano[]
  avisos?: string[]
  matricula?: string             // read from the video
  vehiculo?: string              // "Renault Clio V (azul)"
  recorrido?: { vista: 'frontal' | 'trasera' | 'lateral_izquierdo' | 'lateral_derecho' | 'techo' | 'detalle'; t_ini: number; t_fin: number }[]
  // D-037: empty `danos` means "no damage" ONLY when analisis = 'completo'
  analisis?: 'completo' | 'parcial' | 'no_disponible'
  motivo?: 'sin_cuota' | 'sin_clave' | 'sin_conexion' | 'video_ilegible' | 'error'
  motor_usado?: string
  tiempo_s?: number
}

export const POSICIONES: Posicion[] = ['DI', 'DD', 'TI', 'TD']
export const ZONAS: Zona[] = ['interior', 'centro', 'exterior']
export const NOMBRE_POS: Record<Posicion, string> = {
  DI: 'Delantero izquierdo', DD: 'Delantero derecho', TI: 'Trasero izquierdo', TD: 'Trasero derecho',
}

// Textos de la app en catalán (por defecto) y castellano. El idioma se guarda en localStorage.
import type { Estado, Posicion } from './types'

export type Idioma = 'ca' | 'es'

const ES = {
  inicio: 'Inicio', informe: 'Informe',
  recepcion: 'Recepción', nueva: 'Nueva revisión', intro: '4 neumáticos y una vuelta al coche. Menos de 3 minutos.',
  matricula: 'Matrícula', empezar: 'Empezar',
  flanco: 'flanco', dibujo: 'dibujo',
  ayudaFlanco: 'Haz una foto del lateral del neumático donde se lee la medida (ej. 205/55 R16) y el DOT.',
  repetirFoto: '📷 Repetir foto', fotoFlanco: 'Foto del flanco', leyendo: 'Leyendo…', leido: 'Leído:',
  medida: 'Medida', dotLabel: 'DOT (semana + año, 4 cifras)', igualAnterior: 'Igual que el anterior', confirmar: 'Confirmar',
  ayudaBanda: 'Foto de la banda de rodadura (de frente al dibujo). Puedes hacer varias.',
  fotoBanda: 'Foto de la banda', midiendo: 'Midiendo…', medido: 'Medido',
  interior: 'interior', centro: 'centro', exterior: 'exterior',
  carroceria: 'Carrocería', vuelta: 'Vuelta 360°', ayudaVideo: 'Empieza mirando el FRONTAL y da una vuelta completa al coche a ritmo constante (20-40 s).',
  grabar: '🎥 Grabar vídeo', buscando: 'Buscando daños…', anadirDano: 'Añadir daño a mano (ej. rayón puerta izq.)',
  verInforme: 'Ver informe', saltar: 'Saltar y ver informe',
  preparando: 'Preparando informe…', informeCliente: 'Informe para el cliente', sinMatricula: 'Sin matrícula',
  revisionEn: 'revisión en', anyos: 'años', recomendacion: 'Recomendación:', ficha: 'Ficha de entrada · carrocería',
  imprimir: '🖨 Imprimir / PDF', delante: 'delante', manual: 'manual',
  errorRed: 'No se ha podido conectar. Introduce los datos a mano.',
  DI: 'Delantero izquierdo', DD: 'Delantero derecho', TI: 'Trasero izquierdo', TD: 'Trasero derecho',
  ilegal: 'Ilegal', cambiar: 'Cambiar', planificar: 'Planificar', correcto: 'Correcto',
  oscura: 'La foto está muy oscura: busca más luz o usa el flash.', quemada: 'La foto tiene demasiada luz o reflejos.',
  borrosa: 'La foto ha salido movida o desenfocada.', repetir: '📷 Repetir', usarIgual: 'Usar igualmente', analizando: 'Comprobando la foto…',
  qr: '📱 QR para el cliente', qrAyuda: 'El cliente lo escanea con su móvil y se lleva el informe.', abrirEnlace: 'Abrir el enlace', fabricado: 'fabricado en',
  videoGrande: 'El vídeo pesa {mb} MB y no se puede enviar: graba uno más corto (unos 20 s) o sigue sin vídeo.',
  sinEsperar: 'Seguir sin esperar', errTimeout: 'El servidor tarda demasiado. Puedes seguir a mano.',
  pieInforme: 'Informe generado con Rodi Vision',
  grabarApp: 'Grabar dentro de la app (vídeo más ligero)', pruebaApp: 'Prueba «Grabar dentro de la app».',
  datosEjemplo: 'Datos de ejemplo (sin vídeo)',
  o: 'o', irSalida: 'Entrega del coche (salida)', salida: 'Salida', salidaTitulo: 'Comparar entrada y salida',
  salidaAyuda: 'Busca la ficha de entrada y graba otra vuelta: la app marca los daños que no estaban.',
  buscarFicha: 'Buscar ficha de entrada', sinFicha: 'No hay ficha de entrada de esta matrícula en este móvil. Puedes grabar igualmente.',
  fichaDe: 'Ficha de entrada del', danosRegistrados: 'daños registrados', grabarSalida: 'Grabar la vuelta de salida',
  vueltaSalida: 'Vuelta de salida', comparar: 'Comparar con la entrada', comparando: 'Comparando…',
  entradaDel: 'Entrada:', salidaDel: 'salida:', danoNuevo1: 'daño nuevo: revisar con el cliente', danoNuevoN: 'daños nuevos: revisar con el cliente',
  agravadosN: 'daños han empeorado', sinNuevos: 'Sin daños nuevos respecto a la entrada',
  marcaNuevo: 'NUEVO', marcaAgravado: 'PEOR', marcaYa: 'ya estaba', comparadoLocal: 'Comparado en el móvil (por pieza y lado).',
  consejoGrabar: 'Empieza mirando el FRONTAL y da una vuelta completa a ritmo constante (20-40 s).',
  ayudaCaptura: 'Dos fotos y pasa solo al siguiente. La lectura se hace mientras sigues.',
  ayudaFlancoCorta: 'Lateral: medida y DOT', ayudaBandaCorta: 'Dibujo, de frente',
  siguienteNeum: 'Siguiente neumático…', saltarNeum: 'Saltar este neumático',
  revisa: 'Revisión', revisaTitulo: 'Revisa los 4 neumáticos', revisaAyuda: 'Toca un neumático para corregirlo.',
  procesando: 'Leyendo y midiendo', copiarMedida: 'Misma medida en los que faltan', falta: 'Falta',
  sinMedida: 'Sin medida', sinDibujo: 'Sin dibujo', editar: 'Corregir', cancelar: 'Cancelar', guardar: 'Guardar',
  continuar360: 'Continuar: vuelta 360°',
  errGrande: 'El archivo es demasiado grande.', reintentar: 'Reintentar', subirVideo: '📁 Usar la cámara del móvil / un vídeo', empezarGrabar: 'Empezar a grabar', pararGrabar: 'Parar', sinCamara: 'No se puede abrir la cámara desde la app.', camaraNativa: 'Usar la cámara del móvil',
  sinDanos: 'No se han detectado daños. Añádelos a mano si ves alguno.',
  izquierda: 'izquierda', derecha: 'derecha', detras: 'detrás', leve: 'leve', media: 'media', grave: 'grave',
}
type Clave = keyof typeof ES

const CA: Record<Clave, string> = {
  inicio: 'Inici', informe: 'Informe',
  recepcion: 'Recepció', nueva: 'Nova revisió', intro: '4 pneumàtics i una volta al cotxe. Menys de 3 minuts.',
  matricula: 'Matrícula', empezar: 'Començar',
  flanco: 'flanc', dibujo: 'dibuix',
  ayudaFlanco: 'Fes una foto del lateral del pneumàtic on es llegeix la mida (ex. 205/55 R16) i el DOT.',
  repetirFoto: '📷 Repetir foto', fotoFlanco: 'Foto del flanc', leyendo: 'Llegint…', leido: 'Llegit:',
  medida: 'Mida', dotLabel: 'DOT (setmana + any, 4 xifres)', igualAnterior: "Igual que l'anterior", confirmar: 'Confirmar',
  ayudaBanda: 'Foto de la banda de rodolament (de cara al dibuix). En pots fer diverses.',
  fotoBanda: 'Foto de la banda', midiendo: 'Mesurant…', medido: 'Mesurat',
  interior: 'interior', centro: 'centre', exterior: 'exterior',
  carroceria: 'Carrosseria', vuelta: 'Volta de 360°', ayudaVideo: 'Comença mirant el FRONTAL i fes una volta completa al cotxe a ritme constant (20-40 s).',
  grabar: '🎥 Gravar vídeo', buscando: 'Buscant danys…', anadirDano: 'Afegir un dany a mà (ex. ratllada porta esq.)',
  verInforme: "Veure l'informe", saltar: "Saltar i veure l'informe",
  preparando: "Preparant l'informe…", informeCliente: 'Informe per al client', sinMatricula: 'Sense matrícula',
  revisionEn: 'revisió en', anyos: 'anys', recomendacion: 'Recomanació:', ficha: "Fitxa d'entrada · carrosseria",
  imprimir: '🖨 Imprimir / PDF', delante: 'davant', manual: 'manual',
  errorRed: "No s'ha pogut connectar. Introdueix les dades a mà.",
  DI: 'Davanter esquerre', DD: 'Davanter dret', TI: 'Posterior esquerre', TD: 'Posterior dret',
  ilegal: "Il·legal", cambiar: 'Canviar', planificar: 'Planificar', correcto: 'Correcte',
  oscura: 'La foto és massa fosca: busca més llum o fes servir el flaix.', quemada: 'La foto té massa llum o reflexos.',
  borrosa: 'La foto ha sortit moguda o desenfocada.', repetir: '📷 Repetir', usarIgual: 'Fer-la servir igualment', analizando: 'Comprovant la foto…',
  qr: '📱 QR per al client', qrAyuda: "El client l'escaneja amb el seu mòbil i s'emporta l'informe.", abrirEnlace: "Obrir l'enllaç", fabricado: 'fabricat el',
  videoGrande: "El vídeo pesa {mb} MB i no es pot enviar: grava'n un de més curt (uns 20 s) o continua sense vídeo.",
  sinEsperar: 'Continuar sense esperar', errTimeout: 'El servidor triga massa. Pots continuar a mà.',
  pieInforme: 'Informe generat amb Rodi Vision',
  grabarApp: "Gravar dins l'app (vídeo més lleuger)", pruebaApp: "Prova «Gravar dins l'app».",
  datosEjemplo: "Dades d'exemple (sense vídeo)",
  o: 'o', irSalida: 'Lliurament del cotxe (sortida)', salida: 'Sortida', salidaTitulo: 'Comparar entrada i sortida',
  salidaAyuda: "Busca la fitxa d'entrada i grava una altra volta: l'app marca els danys que no hi eren.",
  buscarFicha: "Buscar la fitxa d'entrada", sinFicha: "No hi ha fitxa d'entrada d'aquesta matrícula en aquest mòbil. Pots gravar igualment.",
  fichaDe: "Fitxa d'entrada del", danosRegistrados: 'danys registrats', grabarSalida: 'Gravar la volta de sortida',
  vueltaSalida: 'Volta de sortida', comparar: "Comparar amb l'entrada", comparando: 'Comparant…',
  entradaDel: 'Entrada:', salidaDel: 'sortida:', danoNuevo1: 'dany nou: revisar-ho amb el client', danoNuevoN: 'danys nous: revisar-ho amb el client',
  agravadosN: 'danys han empitjorat', sinNuevos: "Sense danys nous respecte a l'entrada",
  marcaNuevo: 'NOU', marcaAgravado: 'PITJOR', marcaYa: 'ja hi era', comparadoLocal: 'Comparat al mòbil (per peça i costat).',
  consejoGrabar: 'Comença mirant el FRONTAL i fes una volta completa a ritme constant (20-40 s).',
  ayudaCaptura: "Dues fotos i passa sol al següent. La lectura es fa mentre continues.",
  ayudaFlancoCorta: 'Lateral: mida i DOT', ayudaBandaCorta: 'Dibuix, de cara',
  siguienteNeum: 'Següent pneumàtic…', saltarNeum: 'Saltar aquest pneumàtic',
  revisa: 'Revisió', revisaTitulo: 'Revisa els 4 pneumàtics', revisaAyuda: 'Toca un pneumàtic per corregir-lo.',
  procesando: 'Llegint i mesurant', copiarMedida: 'Mateixa mida als que falten', falta: 'Falta',
  sinMedida: 'Sense mida', sinDibujo: 'Sense dibuix', editar: 'Corregir', cancelar: "Cancel·lar", guardar: 'Desar',
  continuar360: 'Continuar: volta de 360°',
  errGrande: "L'arxiu és massa gran.", reintentar: 'Tornar-ho a provar', subirVideo: '📁 Fer servir la càmera del mòbil / un vídeo', empezarGrabar: 'Començar a gravar', pararGrabar: 'Aturar', sinCamara: "No es pot obrir la càmera des de l'app.", camaraNativa: 'Fer servir la càmera del mòbil',
  sinDanos: "No s'han detectat danys. Afegeix-los a mà si en veus algun.",
  izquierda: 'esquerra', derecha: 'dreta', detras: 'darrere', leve: 'lleu', media: 'mitjà', grave: 'greu',
}

const DICC: Record<Idioma, Record<Clave, string>> = { es: ES, ca: CA }

let actual: Idioma = (localStorage.getItem('idioma') as Idioma) || 'ca'
export const idioma = () => actual
export function setIdioma(i: Idioma) { actual = i; localStorage.setItem('idioma', i); document.documentElement.lang = i }
document.documentElement.lang = actual

export const t = (k: Clave) => DICC[actual][k]
export const nombrePos = (p: Posicion) => DICC[actual][p]
export const textoEstado = (e: Estado) => DICC[actual][e]

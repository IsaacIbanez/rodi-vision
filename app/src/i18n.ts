// Textos de la app en catalán (por defecto) y castellano. El idioma se guarda en localStorage.
import type { Estado, Posicion } from './types'

export type Idioma = 'ca' | 'es'

const ES = {
  inicio: 'Inicio', informe: 'Informe',
  cerrarCamara: 'Cerrar la cámara', haciendoFoto: 'Haciendo la foto…', camaraAtascada: 'La cámara de la app no responde. Haz la foto con la cámara del móvil:', hacerFoto: 'Hacer la foto', linterna: 'Linterna', ruedaDe: 'Rueda {n} de 4',
  visorFlanco: 'La rueda entera, que se lea la medida', visorTestigo: 'El testigo, en el centro',
  rayaMinimo: 'La raya de cada barra marca el mínimo legal: 1,6 mm',
  recepcion: 'Recepción', nueva: 'Nueva revisión', intro: 'Diagnóstico rápido: 4 neumáticos y una vuelta al coche.',
  matricula: 'Matrícula', empezar: 'Empezar',
  flanco: 'flanco', dibujo: 'dibujo',
  ayudaFlanco: 'Haz una foto del lateral del neumático donde se lee la medida (ej. 205/55 R16) y el DOT.',
  repetirFoto: 'Repetir foto', fotoFlanco: 'Foto del flanco', leyendo: 'Leyendo…', leido: 'Leído:',
  medida: 'Medida', dotLabel: 'DOT (semana + año, 4 cifras)', igualAnterior: 'Igual que el anterior', confirmar: 'Confirmar',
  ayudaBanda: 'Foto de la banda de rodadura (de frente al dibujo). Puedes hacer varias.',
  fotoBanda: 'Foto de la banda', midiendo: 'Midiendo…', medido: 'Medido',
  interior: 'interior', centro: 'centro', exterior: 'exterior',
  carroceria: 'Carrocería', vuelta: 'Vuelta 360°', ayudaVideo: 'Empieza mirando el FRONTAL y da una vuelta completa al coche a ritmo constante (20-40 s).',
  grabar: 'Grabar vídeo', buscando: 'Buscando daños…', anadirDano: 'Añadir daño a mano (ej. rayón puerta izq.)',
  verInforme: 'Ver informe', saltar: 'Saltar y ver informe',
  preparando: 'Preparando informe…', informeCliente: 'Informe para el cliente', sinMatricula: 'Sin matrícula',
  revisionEn: 'revisión en', anyos: 'años', anyo: 'año', menosAnyo: 'menos de 1 año', fechaInforme: 'Fecha', recomendacion: 'Recomendación:', ficha: 'Ficha de entrada · carrocería',
  imprimir: 'Imprimir / PDF', delante: 'delante', manual: 'manual',
  errorRed: 'No se ha podido conectar con el portátil: reinténtalo o introduce los datos a mano.',
  DI: 'Delantero izquierdo', DD: 'Delantero derecho', TI: 'Trasero izquierdo', TD: 'Trasero derecho',
  ilegal: 'Ilegal', cambiar: 'Cambiar', planificar: 'Planificar', correcto: 'Correcto',
  oscura: 'La foto está muy oscura: busca más luz o usa el flash.', quemada: 'La foto tiene demasiada luz o reflejos: apártate del sol directo o quita el flash.',
  borrosa: 'La foto ha salido movida o desenfocada: aguanta el móvil quieto y repítela.', repetir: 'Repetir', usarIgual: 'Usar igualmente', analizando: 'Comprobando la foto…',
  qr: 'QR para el cliente', qrAyuda: 'El cliente lo escanea con su móvil y se lleva el informe.', abrirEnlace: 'Abrir el enlace', fabricado: 'fabricado en',
  videoGrande: 'El vídeo pesa {mb} MB y no se puede enviar: graba uno más corto (unos 20 s) o sigue sin vídeo.',
  sinEsperar: 'Seguir sin esperar', errTimeout: 'El portátil tarda demasiado en responder: reinténtalo o sigue a mano.',
  pieInforme: 'Diagnóstico rápido en recepción con Rodi Vision · lo confirma el mecánico',
  grabarApp: 'Grabar dentro de la app (vídeo más ligero)', pruebaApp: 'Prueba «Grabar dentro de la app».',
  faltanDatos: 'Falta el dibujo de:',
  irInicio: 'Volver al inicio', reiniciar: 'Reiniciar', confirmReiniciar: '¿Empezar de cero? Se borrará todo lo de esta revisión.', ajustes: 'Ajustes', verMotor: 'Ver qué motor se ha usado',
  n3Cerca: 'Testigo en medio de la foto y nítido: se ven la banda, el tope del testigo y el fondo de la estría.',
  irN3: 'Medir un neumático (dibujo)', motorN2: 'Lectura del flanco:', motor_local: 'Local (0 €)', motor_barato: 'Modelo barato', motor_auto: 'Auto',
  motorLocal: 'OCR local, sin internet', motorNube: 'modelo en la nube', n3Hecho: 'Fotos del dibujo hechas: midiendo…',
  n3Paso1: 'Busca el testigo de desgaste: sigue el triángulo (o "TWI") del flanco hasta la banda.', n3Paso2: 'Limpia con la mano la estría junto al testigo (piedras, barro).',
  n3Paso3: 'Móvil a ras de la goma, mirando a lo largo de la estría, con el testigo en medio de la foto y a un palmo.', n3Paso4: 'Foto en horizontal, sin flash directo. El testigo mide 1,6 mm: la app saca la profundidad por proporción.',
  n3Entendido: 'Entendido', n3VerGuia: 'Cómo hacer la foto', n3Toca: 'Ahora:', n3EjemploAlt: 'Estría vista de lado con el testigo de desgaste en el centro', n3Testigo: 'Foto del testigo de desgaste', n3TestigoSub: 'de lado, a ras, testigo en medio de la foto', n3TestigoHecho: 'hecha: se mide mientras sigues', n3TestigoUtil: 'Dibujo útil sobre el testigo', n3TestigoTotal: 'profundidad según el testigo:', diagnosticoRapido: 'Diagnóstico rápido y orientativo: la confirmación la da el mecánico.',
  dondeSeVe: 'se ve en', 
  repLejos: 'Acerca el móvil al código del flanco (30-40 cm, que ocupe media foto) y repite la foto.', repBorrosa: 'La foto del flanco ha salido movida: aguanta el móvil quieto y repítela.',
  repOscura: 'La foto del flanco está oscura: busca luz de lado y repítela.', repSinTexto: 'No se ve ningún código: fotografía la zona del flanco donde está la medida (ej. 205/55 R16).',
  repetirFlanco: 'Repetir la foto del flanco', repManual: 'O escribe la medida a mano en la revisión.', repSeguir: 'Seguir sin repetir',
  dotFalta: 'No se ha leído la fecha DOT.', dotPista: 'La fecha completa (4 cifras, semana y año) solo está grabada en UN flanco: haz una foto de cerca del DOT; si no lo ves, mira el otro lado de la rueda.',
  fotoDot: 'Foto del DOT', dotOtraVez: 'Tampoco se ha leído el DOT: prueba el otro flanco o escríbelo con el lápiz.', dotLeido: 'DOT leído',
  n5NoDisponible: 'Análisis del vídeo no disponible.', n5Parcial: 'resultado parcial', n5ParcialInforme: 'Una parte del vídeo no se ha podido analizar: revisa la ficha y añade a mano lo que falte.',
  n5SinVeredicto: 'Sin comparación automática: el vídeo de salida no se ha analizado. Revisa el coche a ojo.',
  buscandoAyuda: 'Suele tardar unos 45 s. Puedes seguir: los daños llegarán solos a la ficha del informe.', buscandoInforme: 'Los daños aparecerán en la ficha en cuanto acabe el análisis del vídeo.',
  errVideo: 'Repite el vídeo o añade los daños a mano.', errVideoInforme: 'No se ha podido analizar el vídeo de la vuelta 360°: la ficha solo tiene los daños añadidos a mano.',
  vtofTitulo: 'Medición 3D con el sensor de profundidad', vtofConfianza: 'confianza', vtofMapa: 'Mapa de profundidad de la banda', vtofPerfil: 'Corte transversal de la banda con las 3 estrías', vtofNoResuelta: 'no resuelta', vtofLado: 'Interior a la izquierda, exterior a la derecha. Amarillo → rojo = más hundido.', vtofSinMapa: 'No hay mapa de profundidad para dibujar.', vtofNoResueltoTexto: 'El sensor no distingue las estrías en este escaneo: repítelo más cerca (17-23 cm) y centrado.', n3SinFaceId: 'Este móvil no tiene el escaneo Face ID (hace falta un iPhone con RodiDepth): puedes saltar el dibujo de esta rueda.', irSalidaCorto: 'Entrega del coche: comparar con la entrada', 
  n3ComoFoto: 'Cómo haces la foto del testigo', n3DeLado: 'De lado', n3Apoyado: 'Apoyado en la banda', n3Apoyado1: 'Apoya el móvil sobre la banda por el canto más cercano a la cámara, mirando a lo largo de la estría hacia el testigo.', n3Apoyado2: 'Testigo a 3-6 cm, en el centro de la pantalla; sin flash, con luz de lado si puedes.', n3Apoyado3: 'Haz la foto sin mover el móvil (si no enfoca, toca el testigo en la pantalla).', 
  n3TofEscaneando: 'Escaneando', n3TofQuieto: 'quieto, capturando…', n3TofDistancia: 'acerca o aleja el móvil (8-30 cm)', n3TofComo: 'Vertical, estrías de arriba abajo, flanco exterior a la derecha.', n3TofYa: 'Ya está', n3TofNoDisponible: 'Este móvil no da profundidad: haz la foto del testigo de desgaste.', 
  n3Tof: 'Escanear con el sensor de profundidad', n3QueEstria: '¿De qué estría es el testigo?', n3TofSub: 'medición 3D del dibujo · móvil con sensor de profundidad', n3SinTof: 'O, sin escaneo: una foto de lado del testigo de desgaste (1,6 mm); la app calcula la profundidad.', n3EjemploTxt: 'profundidad ≈ 1,6 mm × estría / testigo', n3Preparar: 'Ten a mano el escaneo Face ID de cada rueda o localiza su testigo de desgaste.', dibujoTitulo: 'Dibujo (escaneo Face ID)', masInfo: 'Más información', n3Titulo: 'Medir el dibujo', n3Ayuda: 'Escaneo 3D con el sensor de profundidad Face ID del iPhone (app RodiDepth) o una foto del testigo de desgaste.', n3Midiendo: 'Midiendo el dibujo…',
  n3Resultado: 'Resultado', n3Otro: 'Medir otro neumático', n3Repetir: 'Repetir las fotos', n3Como: 'Cómo se ha medido',
  datosEjemplo: 'Datos de ejemplo (sin vídeo)',
  o: 'o', irSalida: 'Entrega del coche (salida)', salida: 'Salida', salidaTitulo: 'Comparar entrada y salida',
  salidaAyuda: 'Busca la ficha de entrada y graba otra vuelta: la app marca los daños que no estaban.',
  buscarFicha: 'Buscar ficha de entrada', sinFicha: 'No hay ficha de entrada de esta matrícula en este móvil. Puedes grabar igualmente.',
  fichaDe: 'Ficha de entrada del', danosRegistrados: 'daños registrados', grabarSalida: 'Grabar la vuelta de salida',
  vueltaSalida: 'Vuelta de salida', comparar: 'Comparar con la entrada', comparando: 'Comparando…',
  entradaDel: 'Entrada:', salidaDel: 'salida:', danoNuevo1: 'daño nuevo: revisar con el cliente', danoNuevoN: 'daños nuevos: revisar con el cliente',
  agravadosN: 'daños han empeorado', sinNuevos: 'Sin daños nuevos respecto a la entrada',
  marcaNuevo: 'NUEVO', marcaAgravado: 'PEOR', marcaConfirmar: 'POR CONFIRMAR', tornarEscanejar: 'Volver a escanear', n3RepetirEscaneo: 'El escaneo no es lo bastante bueno: repítelo.', marcaRevisar: 'REVISAR', aRevisarN: 'a revisar: parecen algo más marcados que en la entrada, mirarlo con el cliente', porConfirmarN: 'por confirmar: la zona no se ve bien en la entrada, mirarlo con el cliente', marcaYa: 'ya estaba', comparadoLocal: 'Comparado en el móvil (por pieza y lado).',
  consejoGrabar: 'Empieza mirando el FRONTAL y da una vuelta completa a ritmo constante (20-40 s).',
  ayudaCaptura: 'Flanco y 3 fotos del dibujo; pasa solo al siguiente. La lectura se hace mientras sigues.',
  ayudaFlancoCorta: 'Toda la rueda en la foto, con la medida a la vista. Sin flash', ayudaBandaCorta: 'Dibujo, de frente',
  siguienteNeum: 'Siguiente neumático…', saltarNeum: 'Saltar este neumático', seguirSinDibujo: 'Siguiente neumático (sin dibujo)',
  revisa: 'Revisión', revisaTitulo: 'Revisa los 4 neumáticos', revisaAyuda: 'Toca un neumático para corregirlo.',
  procesando: 'Leyendo y midiendo', copiarMedida: 'Misma medida en los que faltan', falta: 'Falta',
  sinMedida: 'Sin medida', sinDibujo: 'Sin dibujo', editar: 'Corregir', cancelar: 'Cancelar', guardar: 'Guardar',
  continuar360: 'Continuar: vuelta 360°',
  errGrande: 'El archivo es demasiado grande: graba uno más corto.', reintentar: 'Reintentar', subirVideo: 'Grabar con la cámara del móvil', empezarGrabar: 'Empezar a grabar', pararGrabar: 'Parar', sinCamara: 'No se puede abrir la cámara desde la app: usa la cámara del móvil.', camaraNativa: 'Usar la cámara del móvil',
  sinDanos: 'No se han detectado daños. Añádelos a mano si ves alguno.',
  izquierda: 'izquierda', derecha: 'derecha', detras: 'detrás', leve: 'leve', media: 'media', grave: 'grave', idiomaLabel: 'Idioma', idiomaInforme: 'Idioma del informe', hecho: 'Hecho',
  motorAyuda_local: 'OCR en el portátil. Sin internet y gratis.', motorAyuda_barato: 'Modelo en la nube. Unos 0,0004 € por foto.',
  motorAyuda_auto: 'Primero el local; la nube solo si duda.',
  ajustesInfo: 'En la revisión, toca el icono de información de un neumático para ver cómo se ha leído.',
  pasos: 'Pasos de la recepción', quitarDano: 'Quitar el daño', anadir: 'Añadir', informeMovil: 'Informe en el móvil', ahora: 'Ahora',
  ladoCalle: 'lado de la calle', profundidad: 'profundidad', unPalmo: 'un palmo · 15 cm',
  // T-122: Face ID depth scan file (RodiDepth iPhone app) and how the result was measured
  n3Escaneo: 'Escaneo 3D (Face ID)', n3EscaneoSub: 'abre RodiDepth: pantalla hacia la banda a 17-23 cm; a cada pitido inclina o desplaza un poco el móvil; acaba solo', n3EscaneoFitxer: 'o elige un archivo de escaneo',
  n3Metodo: 'Medido con', n3MetodoFaceId: 'sensor de profundidad Face ID', n3MetodoTestigo: 'testigo de desgaste (1,6 mm)', n3MetodoPlantilla: 'plantilla impresa', n3MetodoOtro: 'otro método',
  n3Orientativa: 'Medida orientativa.', n3Lectura: 'lectura del sensor', n3Corregida: 'corregida', n3CalibradoCon: 'calibrado con', n3Neumatico: 'neumático', n3Neumaticos: 'neumáticos',
  vista2d: 'Plano', vista3d: 'Vista 3D', toca3d: 'Gira el coche con el dedo y toca un daño', generico3d: 'carrocería genérica (no es un escaneo de este coche)', real3d: 'Reconstrucción real', modeloGenerico3d: 'Modelo genérico', recerca3d: 'reconstrucción 3D del vídeo (modelo de investigación VGGT)', cargando3d: 'Cargando la reconstrucción…', capas3d: 'Capas', forma3d: 'Forma', formaNota3d: 'forma del coche ajustada a la reconstrucción (proporciones y color reales, superficie simplificada)', simetria3d: 'Completado por simetría', carcasa3d: 'Carrocería de referencia',
}
export type Clave = keyof typeof ES

const CA: Record<Clave, string> = {
  inicio: 'Inici', informe: 'Informe',
  cerrarCamara: 'Tancar la càmera', haciendoFoto: 'Fent la foto…', camaraAtascada: "La càmera de l'app no respon. Fes la foto amb la càmera del mòbil:", hacerFoto: 'Fer la foto', linterna: 'Llanterna', ruedaDe: 'Roda {n} de 4',
  visorFlanco: 'La roda sencera, que es llegeixi la mida', visorTestigo: 'El testimoni, al centre',
  rayaMinimo: 'La ratlla de cada barra marca el mínim legal: 1,6 mm',
  recepcion: 'Recepció', nueva: 'Nova revisió', intro: 'Diagnòstic ràpid: 4 pneumàtics i una volta al cotxe.',
  matricula: 'Matrícula', empezar: 'Començar',
  flanco: 'flanc', dibujo: 'dibuix',
  ayudaFlanco: 'Fes una foto del lateral del pneumàtic on es llegeix la mida (ex. 205/55 R16) i el DOT.',
  repetirFoto: 'Repetir foto', fotoFlanco: 'Foto del flanc', leyendo: 'Llegint…', leido: 'Llegit:',
  medida: 'Mida', dotLabel: 'DOT (setmana + any, 4 xifres)', igualAnterior: "Igual que l'anterior", confirmar: 'Confirmar',
  ayudaBanda: 'Foto de la banda de rodolament (de cara al dibuix). En pots fer diverses.',
  fotoBanda: 'Foto de la banda', midiendo: 'Mesurant…', medido: 'Mesurat',
  interior: 'interior', centro: 'centre', exterior: 'exterior',
  carroceria: 'Carrosseria', vuelta: 'Volta de 360°', ayudaVideo: 'Comença mirant el FRONTAL i fes una volta completa al cotxe a ritme constant (20-40 s).',
  grabar: 'Gravar vídeo', buscando: 'Buscant danys…', anadirDano: 'Afegir un dany a mà (ex. ratllada porta esq.)',
  verInforme: "Veure l'informe", saltar: "Saltar i veure l'informe",
  preparando: "Preparant l'informe…", informeCliente: 'Informe per al client', sinMatricula: 'Sense matrícula',
  revisionEn: 'revisió en', anyos: 'anys', anyo: 'any', menosAnyo: "menys d'1 any", fechaInforme: 'Data', recomendacion: 'Recomanació:', ficha: "Fitxa d'entrada · carrosseria",
  imprimir: 'Imprimir / PDF', delante: 'davant', manual: 'manual',
  errorRed: "No s'ha pogut connectar amb el portàtil: torna-ho a provar o introdueix les dades a mà.",
  DI: 'Davanter esquerre', DD: 'Davanter dret', TI: 'Posterior esquerre', TD: 'Posterior dret',
  ilegal: 'Il·legal', cambiar: 'Canviar', planificar: 'Planificar', correcto: 'Correcte',
  oscura: 'La foto és massa fosca: busca més llum o fes servir el flaix.', quemada: "La foto té massa llum o reflexos: aparta't del sol directe o treu el flaix.",
  borrosa: 'La foto ha sortit moguda o desenfocada: aguanta el mòbil quiet i repeteix-la.', repetir: 'Repetir', usarIgual: 'Fer-la servir igualment', analizando: 'Comprovant la foto…',
  qr: 'QR per al client', qrAyuda: "El client l'escaneja amb el seu mòbil i s'emporta l'informe.", abrirEnlace: "Obrir l'enllaç", fabricado: 'fabricat el',
  videoGrande: "El vídeo pesa {mb} MB i no es pot enviar: grava'n un de més curt (uns 20 s) o continua sense vídeo.",
  sinEsperar: 'Continuar sense esperar', errTimeout: 'El portàtil triga massa a respondre: torna-ho a provar o continua a mà.',
  pieInforme: 'Diagnòstic ràpid a la recepció amb Rodi Vision · el confirma el mecànic',
  grabarApp: "Gravar dins l'app (vídeo més lleuger)", pruebaApp: "Prova «Gravar dins l'app».",
  faltanDatos: 'Falta el dibuix de:',
  irInicio: "Tornar a l'inici", reiniciar: 'Reiniciar', confirmReiniciar: "Començar de zero? S'esborrarà tota aquesta revisió.", ajustes: 'Configuració', verMotor: "Veure quin motor s'ha fet servir",
  n3Cerca: "Testimoni al mig de la foto i nítid: es veuen la banda, el cim del testimoni i el fons de l'estria.",
  irN3: 'Mesurar un pneumàtic (dibuix)', motorN2: 'Lectura del flanc:', motor_local: 'Local (0 €)', motor_barato: 'Model barat', motor_auto: 'Auto',
  motorLocal: 'OCR local, sense internet', motorNube: 'model al núvol', n3Hecho: 'Fotos del dibuix fetes: mesurant…',
  n3Paso1: 'Busca el testimoni de desgast: segueix el triangle (o “TWI”) del flanc fins a la banda.', n3Paso2: "Neteja amb la mà l'estria al costat del testimoni (pedres, fang).",
  n3Paso3: "Mòbil arran de la goma, mirant al llarg de l'estria, amb el testimoni al mig de la foto i a un pam.", n3Paso4: "Foto en horitzontal, sense flaix directe. El testimoni fa 1,6 mm: l'app en treu la profunditat per proporció.",
  n3Entendido: 'Entesos', n3VerGuia: 'Com fer la foto', n3Toca: 'Ara:', n3EjemploAlt: 'Estria vista de costat amb el testimoni de desgast al centre', n3Testigo: 'Foto del testimoni de desgast', n3TestigoSub: 'de costat, arran, testimoni al mig de la foto', n3TestigoHecho: 'feta: es mesura mentre continues', n3TestigoUtil: 'Dibuix útil sobre el testimoni', n3TestigoTotal: 'profunditat segons el testimoni:', diagnosticoRapido: 'Diagnòstic ràpid i orientatiu: la confirmació la dona el mecànic.',
  dondeSeVe: 'es veu a', 
  repLejos: "Acosta el mòbil al codi del flanc (30-40 cm, que ocupi mitja foto) i repeteix la foto.", repBorrosa: "La foto del flanc ha sortit moguda: aguanta el mòbil quiet i repeteix-la.",
  repOscura: 'La foto del flanc és fosca: busca llum de costat i repeteix-la.', repSinTexto: "No es veu cap codi: fotografia la part del flanc on hi ha la mida (ex. 205/55 R16).",
  repetirFlanco: 'Repetir la foto del flanc', repManual: 'O escriu la mida a mà a la revisió.', repSeguir: 'Continuar sense repetir',
  dotFalta: "No s'ha llegit la data DOT.", dotPista: "La data completa (4 xifres, setmana i any) només està gravada en UN flanc: fes una foto de prop del DOT; si no el veus, mira l'altre costat de la roda.",
  fotoDot: 'Foto del DOT', dotOtraVez: "Tampoc s'ha llegit el DOT: prova l'altre flanc o escriu-lo amb el llapis.", dotLeido: 'DOT llegit',
  n5NoDisponible: 'Anàlisi del vídeo no disponible.', n5Parcial: 'resultat parcial', n5ParcialInforme: "Una part del vídeo no s'ha pogut analitzar: revisa la fitxa i afegeix a mà el que hi falti.",
  n5SinVeredicto: "Sense comparació automàtica: el vídeo de sortida no s'ha analitzat. Revisa el cotxe a ull.",
  buscandoAyuda: "Sol trigar uns 45 s. Pots continuar: els danys arribaran sols a la fitxa de l'informe.", buscandoInforme: "Els danys apareixeran a la fitxa quan s'acabi l'anàlisi del vídeo.",
  errVideo: 'Repeteix el vídeo o afegeix els danys a mà.', errVideoInforme: "No s'ha pogut analitzar el vídeo de la volta de 360°: la fitxa només té els danys afegits a mà.",
  vtofTitulo: 'Mesura 3D amb el sensor de profunditat', vtofConfianza: 'confiança', vtofMapa: 'Mapa de profunditat de la banda', vtofPerfil: 'Tall transversal de la banda amb les 3 estries', vtofNoResuelta: 'no resolta', vtofLado: "Interior a l'esquerra, exterior a la dreta. Groc → vermell = més enfonsat.", vtofSinMapa: 'No hi ha mapa de profunditat per dibuixar.', vtofNoResueltoTexto: "El sensor no distingeix les estries en aquest escaneig: repeteix-lo més a prop (17-23 cm) i centrat.", n3SinFaceId: "Aquest mòbil no té l'escaneig Face ID (cal un iPhone amb RodiDepth): pots saltar el dibuix d'aquesta roda.", irSalidaCorto: "Lliurament del cotxe: comparar amb l'entrada", 
  n3ComoFoto: 'Com fas la foto del testimoni', n3DeLado: 'De costat', n3Apoyado: 'Recolzat a la banda', n3Apoyado1: "Recolza el mòbil sobre la banda pel cantell més proper a la càmera, mirant al llarg de l'estria cap al testimoni.", n3Apoyado2: 'Testimoni a 3-6 cm, al centre de la pantalla; sense flaix, amb llum de costat si pots.', n3Apoyado3: 'Fes la foto sense moure el mòbil (si no enfoca, toca el testimoni a la pantalla).', 
  n3TofEscaneando: 'Escanejant', n3TofQuieto: 'quiet, capturant…', n3TofDistancia: 'acosta o allunya el mòbil (8-30 cm)', n3TofComo: 'Vertical, estries de dalt a baix, flanc exterior a la dreta.', n3TofYa: 'Ja està', n3TofNoDisponible: 'Aquest mòbil no dóna profunditat: fes la foto del testimoni de desgast.', 
  n3Tof: 'Escanejar amb el sensor de profunditat', n3QueEstria: 'De quina estria és el testimoni?', n3TofSub: 'mesura 3D del dibuix · mòbil amb sensor de profunditat', n3SinTof: "O, sense escaneig: una foto de costat del testimoni de desgast (1,6 mm); l'app calcula la profunditat.", n3EjemploTxt: 'profunditat ≈ 1,6 mm × estria / testimoni', n3Preparar: "Tingues a mà l'escaneig Face ID de cada roda o localitza'n el testimoni de desgast.", dibujoTitulo: 'Dibuix (escaneig Face ID)', masInfo: 'Més informació', n3Titulo: 'Mesurar el dibuix', n3Ayuda: "Escaneig 3D amb el sensor de profunditat Face ID de l'iPhone (app RodiDepth) o una foto del testimoni de desgast.", n3Midiendo: 'Mesurant el dibuix…',
  n3Resultado: 'Resultat', n3Otro: 'Mesurar un altre pneumàtic', n3Repetir: 'Repetir les fotos', n3Como: "Com s'ha mesurat",
  datosEjemplo: "Dades d'exemple (sense vídeo)",
  o: 'o', irSalida: 'Lliurament del cotxe (sortida)', salida: 'Sortida', salidaTitulo: 'Comparar entrada i sortida',
  salidaAyuda: "Busca la fitxa d'entrada i grava una altra volta: l'app marca els danys que no hi eren.",
  buscarFicha: "Buscar la fitxa d'entrada", sinFicha: "No hi ha fitxa d'entrada d'aquesta matrícula en aquest mòbil. Pots gravar igualment.",
  fichaDe: "Fitxa d'entrada del", danosRegistrados: 'danys registrats', grabarSalida: 'Gravar la volta de sortida',
  vueltaSalida: 'Volta de sortida', comparar: "Comparar amb l'entrada", comparando: 'Comparant…',
  entradaDel: 'Entrada:', salidaDel: 'sortida:', danoNuevo1: 'dany nou: revisar-ho amb el client', danoNuevoN: 'danys nous: revisar-ho amb el client',
  agravadosN: 'danys han empitjorat', sinNuevos: "Sense danys nous respecte a l'entrada",
  marcaNuevo: 'NOU', marcaAgravado: 'PITJOR', marcaConfirmar: 'PER CONFIRMAR', tornarEscanejar: 'Tornar a escanejar', n3RepetirEscaneo: "L'escaneig no és prou bo: repeteix-lo.", marcaRevisar: 'REVISAR', aRevisarN: "a revisar: semblen una mica més marcats que a l'entrada, mirar-ho amb el client", porConfirmarN: "per confirmar: la zona no es veu bé a l'entrada, mirar-ho amb el client", marcaYa: 'ja hi era', comparadoLocal: 'Comparat al mòbil (per peça i costat).',
  consejoGrabar: 'Comença mirant el FRONTAL i fes una volta completa a ritme constant (20-40 s).',
  ayudaCaptura: 'Flanc i 3 fotos del dibuix; passa sol al següent. La lectura es fa mentre continues.',
  ayudaFlancoCorta: 'Tota la roda a la foto, amb la mida a la vista. Sense flaix', ayudaBandaCorta: 'Dibuix, de cara',
  siguienteNeum: 'Següent pneumàtic…', saltarNeum: 'Saltar aquest pneumàtic', seguirSinDibujo: 'Següent pneumàtic (sense dibuix)',
  revisa: 'Revisió', revisaTitulo: 'Revisa els 4 pneumàtics', revisaAyuda: 'Toca un pneumàtic per corregir-lo.',
  procesando: 'Llegint i mesurant', copiarMedida: 'Mateixa mida als que falten', falta: 'Falta',
  sinMedida: 'Sense mida', sinDibujo: 'Sense dibuix', editar: 'Corregir', cancelar: 'Cancel·lar', guardar: 'Desar',
  continuar360: 'Continuar: volta de 360°',
  errGrande: "L'arxiu és massa gran: grava'n un de més curt.", reintentar: 'Tornar-ho a provar', subirVideo: 'Gravar amb la càmera del mòbil', empezarGrabar: 'Començar a gravar', pararGrabar: 'Aturar', sinCamara: "No es pot obrir la càmera des de l'app: fes servir la càmera del mòbil.", camaraNativa: 'Fer servir la càmera del mòbil',
  sinDanos: "No s'han detectat danys. Afegeix-los a mà si en veus algun.",
  izquierda: 'esquerra', derecha: 'dreta', detras: 'darrere', leve: 'lleu', media: 'mitjà', grave: 'greu', idiomaLabel: 'Idioma', idiomaInforme: "Idioma de l'informe", hecho: 'Fet',
  motorAyuda_local: 'OCR al portàtil. Sense internet i gratis.', motorAyuda_barato: 'Model al núvol. Uns 0,0004 € per foto.',
  motorAyuda_auto: 'Primer el local; el núvol només si dubta.',
  ajustesInfo: "A la revisió, toca la icona d'informació d'un pneumàtic per veure com s'ha llegit.",
  pasos: 'Passos de la recepció', quitarDano: 'Treure el dany', anadir: 'Afegir', informeMovil: 'Informe al mòbil', ahora: 'Ara',
  ladoCalle: 'costat carrer', profundidad: 'profunditat', unPalmo: 'un pam · 15 cm',
  n3Escaneo: 'Escaneig 3D (Face ID)', n3EscaneoSub: 'obre RodiDepth: pantalla cap a la banda a 17-23 cm; a cada xiulet inclina o desplaça una mica el mòbil; acaba sol', n3EscaneoFitxer: "o tria un fitxer d'escaneig",
  n3Metodo: 'Mesurat amb', n3MetodoFaceId: 'sensor de profunditat Face ID', n3MetodoTestigo: 'testimoni de desgast (1,6 mm)', n3MetodoPlantilla: 'plantilla impresa', n3MetodoOtro: 'un altre mètode',
  n3Orientativa: 'Mesura orientativa.', n3Lectura: 'lectura del sensor', n3Corregida: 'corregida', n3CalibradoCon: 'calibrat amb', n3Neumatico: 'pneumàtic', n3Neumaticos: 'pneumàtics',
  vista2d: 'Pla', vista3d: 'Vista 3D', toca3d: 'Gira el cotxe amb el dit i toca un dany', generico3d: 'carrosseria genèrica (no és un escaneig d’aquest cotxe)', real3d: 'Reconstrucció real', modeloGenerico3d: 'Model genèric', recerca3d: 'reconstrucció 3D del vídeo (model de recerca VGGT)', cargando3d: 'Carregant la reconstrucció…', capas3d: 'Capes', forma3d: 'Forma', formaNota3d: 'forma del cotxe ajustada a la reconstrucció (proporcions i color reals, superfície simplificada)', simetria3d: 'Completat per simetria', carcasa3d: 'Carrosseria de referència',
}

const DICC: Record<Idioma, Record<Clave, string>> = { es: ES, ca: CA }

let actual: Idioma = (localStorage.getItem('idioma') as Idioma) || 'ca'
export const idioma = () => actual
export function setIdioma(i: Idioma) { actual = i; localStorage.setItem('idioma', i); document.documentElement.lang = i }
document.documentElement.lang = actual

export const t = (k: Clave) => DICC[actual][k]
export const nombrePos = (p: Posicion) => DICC[actual][p]
export const textoEstado = (e: Estado) => DICC[actual][e]

// Level 5 part names (T-116): the canonical list of nivel5/api.py PIEZAS, after nivel5/postproceso.canonical.
const PIEZA: Record<string, [string, string]> = {   // [es, ca]
  parachoques_delantero: ['Parachoques delantero', 'Para-xocs davanter'], parachoques_trasero: ['Parachoques trasero', 'Para-xocs posterior'],
  capo: ['Capó', 'Capó'], parabrisas: ['Parabrisas', 'Parabrisa'], rejilla: ['Rejilla', 'Graella'], techo: ['Techo', 'Sostre'],
  faro_delantero: ['Faro delantero', 'Far davanter'], piloto_trasero: ['Piloto trasero', 'Pilot posterior'],
  luna_trasera: ['Luna trasera', 'Lluna posterior'], maletero: ['Maletero', 'Maleter'],
  aleta_delantera: ['Aleta delantera', 'Aleta davantera'], aleta_trasera: ['Aleta trasera', 'Aleta posterior'],
  puerta_delantera: ['Puerta delantera', 'Porta davantera'], puerta_trasera: ['Puerta trasera', 'Porta posterior'],
  llanta_delantera: ['Llanta delantera', 'Llanta davantera'], llanta_trasera: ['Llanta trasera', 'Llanta posterior'],
  cristal_delantero: ['Cristal delantero', 'Vidre davanter'], cristal_trasero: ['Cristal trasero', 'Vidre posterior'],
  retrovisor: ['Retrovisor', 'Retrovisor'], estribo: ['Estribo', 'Estrep'], otro: ['Otro', 'Altre'], otra: ['Otro', 'Altre'],
}
const LADO_PIEZA: Record<string, [string, string]> = { izquierd: ['izq.', 'esq.'], derech: ['der.', 'dta.'] }
/** "puerta_trasera_derecha" → "Porta posterior dta." (ca); an unknown part is shown as readable text, never dropped. */
export function nombrePieza(pieza?: string): string {
  const p = (pieza ?? '').trim().toLowerCase().replace(/\s+/g, '_')
  if (!p) return ''
  const k = actual === 'ca' ? 1 : 0
  const m = p.match(/^(.*)_(izquierd|derech)[ao]$/)
  const base = m ? m[1] : p
  const nombre = PIEZA[base]?.[k] ?? (base.charAt(0).toUpperCase() + base.slice(1)).replace(/_/g, ' ')
  return m ? `${nombre} ${LADO_PIEZA[m[2]][k]}` : nombre
}

// T-205: the backend writes its warnings in Spanish (D-028 exception). On Catalan screens the known ones are
// translated here by pattern (the variable part is kept); an unknown warning is shown as it came, never dropped.
const AVISOS_CA: [RegExp, string][] = [
  [/^Acerca el móvil al código del flanco \(30-40 cm, que ocupe media foto\) y repite la foto$/, "Apropa el mòbil al codi del flanc (30-40 cm, que ocupi mitja foto) i repeteix la foto"],
  [/^La foto está muy oscura: busca luz \(de lado si puedes, sin flash\) y repite la foto$/, 'La foto és molt fosca: busca llum (de costat si pots, sense flaix) i repeteix la foto'],
  [/^La foto ha salido movida: apoya el móvil, acércate al código \(30-40 cm\) y repite la foto$/, "La foto ha sortit moguda: recolza el mòbil, apropa't al codi (30-40 cm) i repeteix la foto"],
  [/^No se lee el código del flanco: acércate a la medida \(30-40 cm, sin flash\) y repite la foto$/, "No es llegeix el codi del flanc: apropa't a la mida (30-40 cm, sense flaix) i repeteix la foto"],
  [/^No se ve la fecha DOT en esta foto.*$/, "No es veu la data DOT en aquesta foto (pot ser a l'altra cara del pneumàtic): fes una foto de prop del codi DOT o escriu-la a mà"],
  [/^Fecha DOT dudosa: haz una foto de cerca del código DOT para confirmarla$/, 'Data DOT dubtosa: fes una foto de prop del codi DOT per confirmar-la'],
  [/^No se ha podido leer la medida: introdúcelo a mano$/, "No s'ha pogut llegir la mida: escriu-la a mà"],
  [/^No se ha podido leer carga\/velocidad: introdúcelo a mano$/, "No s'ha pogut llegir la càrrega/velocitat: escriu-la a mà"],
  [/^No se ha podido leer la fecha DOT: introdúcelo a mano$/, "No s'ha pogut llegir la data DOT: escriu-la a mà"],
  [/^La medida solo se ha leído una vez: comprobar$/, "La mida només s'ha llegit una vegada: comprovar"],
  [/^Carga\/velocidad solo se ha leído una vez: comprobar$/, "La càrrega/velocitat només s'ha llegit una vegada: comprovar"],
  [/^La fecha DOT solo se ha leído una vez: comprobar$/, "La data DOT només s'ha llegit una vegada: comprovar"],
  [/^Lectura dudosa: último dígito del DOT dudoso$/, "Lectura dubtosa: l'últim dígit del DOT és dubtós"],
  [/^Lectura dudosa(.*)$/, 'Lectura dubtosa$1'],
  [/^No se pudo leer el flanco \((.*)\): repite la foto o introduce el código a mano$/, "No s'ha pogut llegir el flanc ($1): repeteix la foto o escriu el codi a mà"],
  [/^No se encuentra la medida \(ej\. 205\/55 R16\)$/, 'No es troba la mida (ex. 205/55 R16)'],
  [/^No se encuentra el índice de carga y velocidad \(ej\. 91V\)$/, "No es troba l'índex de càrrega i velocitat (ex. 91V)"],
  [/^No se encuentra el DOT \(fecha de fabricación\)$/, 'No es troba el DOT (data de fabricació)'],
  [/^DOT sin código de fecha de 4 dígitos$/, 'DOT sense codi de data de 4 xifres'],
  [/^Fecha '(.*)' leída sin la palabra DOT, confirmar$/, "Data '$1' llegida sense la paraula DOT: confirmar"],
  [/^Neumático de (\S+) años: comprobar envejecimiento$/, 'Pneumàtic de $1 anys: comprovar-ne l\'envelliment'],
  [/^Neumático de (\S+) años: sustituir$/, 'Pneumàtic de $1 anys: substituir'],
  [/^DOT '(.*)': fecha en el futuro, revisar$/, "DOT '$1': data en el futur, revisar"],
  [/^DOT '(.*)': semana (\S+) no válida$/, "DOT '$1': setmana $2 no vàlida"],
  [/^Código Z: velocidad > 240 km\/h$/, 'Codi Z: velocitat > 240 km/h'],
  [/^El OCR local no reconoce medida ni DOT en el texto leído\.$/, "L'OCR local no reconeix ni la mida ni el DOT en el text llegit."],
  [/^(\d+) daño\(s\) nuevo\(s\) respecto a la entrada: revisar con el cliente$/, "$1 dany(s) nou(s) respecte a l'entrada: revisar-ho amb el client"],
  [/^(\d+) de ellos sin confirmar: esa zona no se ve bien en el vídeo de entrada$/, "$1 sense confirmar: aquella zona no es veu bé al vídeo d'entrada"],
  [/^No se han detectado daños en la parte analizada: revisa el resto a mano$/, "No s'han detectat danys a la part analitzada: revisa la resta a mà"],
  [/^No se han detectado daños: revisa el vídeo por si acaso$/, "No s'han detectat danys: revisa el vídeo per si de cas"],
  [/^Vídeo muy corto: da la vuelta completa al coche \(20-60 s\)$/, 'Vídeo molt curt: fes la volta completa al cotxe (20-60 s)'],
  [/^No se pudo leer la matrícula ni el recorrido del vídeo; los daños sí se han analizado\.$/, "No s'ha pogut llegir la matrícula ni el recorregut del vídeo; els danys sí que s'han analitzat."],
  [/^El sensor de profundidad no distingue las estrías en estas capturas.*$/, "El sensor de profunditat no distingeix les estries en aquestes captures: posa el mòbil de cara a la banda, a 17-23 cm, amb la banda omplint la pantalla, i repeteix l'escaneig."],
  [/^Las (vistas|capturas) no coinciden \(más de 1 mm entre ellas\): repite el escaneo\.$/, "Les captures no coincideixen (més d'1 mm entre elles): repeteix l'escaneig."],
  [/^El móvil estaba demasiado lejos de la banda \((\d+) cm\): acércalo a 17-23 cm y repite el escaneo\.$/, "El mòbil era massa lluny de la banda ($1 cm): apropa'l a 17-23 cm i repeteix l'escaneig."],
  [/^La banda se ha visto muy de lado \((\d+)°\): pon el móvil de frente a las estrías y repite el escaneo\.$/, "La banda s'ha vist molt de costat ($1°): posa el mòbil de cara a les estries i repeteix l'escaneig."],
  [/^entrada: (.*)$/, 'entrada: $1'], [/^salida: (.*)$/, 'sortida: $1'],
]
/** A backend warning in the screen's language (Catalan: known patterns translated, the rest as it came). */
export function traducirAviso(s: string): string {
  if (actual !== 'ca' || !s) return s
  for (const [re, ca] of AVISOS_CA) if (re.test(s)) {
    const r = s.replace(re, ca)
    return /^(entrada|sortida): /.test(r) ? r.replace(/: (.*)$/, (_, x) => ': ' + traducirAviso(x)) : r
  }
  return s
}

// T-205: Level 5 damage type names (TipoDano), [es, ca]: the Catalan line is built from part + type, never from
// the model's Spanish sentence.
const TIPO_DANO: Record<string, [string, string]> = {
  rayon: ['rayón', 'ratllada'], golpe: ['golpe', 'cop'], abolladura: ['abolladura', 'bony'], rotura: ['rotura', 'trencament'],
  llanta_rascada: ['llanta rascada', 'llanta rascada'], picotazo: ['impactos de piedra', 'impactes de pedra'],
  pintura: ['daño en la pintura', 'dany a la pintura'], optica_opaca: ['óptica opaca', 'òptica opaca'],
  falta_pieza: ['falta una pieza', 'falta una peça'], otro: ['otro daño', 'altre dany'],
}
export const nombreTipoDano = (tipo?: string) => (tipo && TIPO_DANO[tipo]?.[actual === 'ca' ? 1 : 0]) || ''

/** T-205: the damage line from the translated enum (type) instead of the model's Spanish sentence; the sentence
 *  stays as secondary text in Spanish only. A typed-by-hand damage ('otro'/no type) keeps its own words. */
export function textoDano(d: { tipo?: string; descripcion: string }): { linea: string; detalle?: string } {
  const tipo = d.tipo && d.tipo !== 'otro' ? nombreTipoDano(d.tipo) : ''
  if (!tipo) return { linea: d.descripcion }
  return { linea: tipo, detalle: actual === 'es' && d.descripcion ? d.descripcion : undefined }
}

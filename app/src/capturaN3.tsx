// Captura guiada del dibujo (N3) para el mecánico, según nivel3/protocolo/PROTOCOLO.md:
// 3 monedas de 1 € de pie (una por estría, escalonadas), foto desde fuera a ras de la goma · D-026: 1 foto por rueda.
// Marcado según el diseño (docs/DISENO.md): guía de las monedas y una sola captura.
import { useState } from 'react'
import { t } from './i18n'
import { Icono } from './ui'

/** Ilustración: la moneda de pie en el surco vista de cara (la goma tapa lo que mide el dibujo) y el
 *  móvil a ras de la goma, a un palmo. */
export function EjemploMoneda() {
  return (
    <svg viewBox="0 0 328 150" role="img" aria-label={t('n3EjemploAlt')}>
      <circle className="rv-il-oro" cx="112" cy="70" r="46" />
      <circle className="rv-il-plata" cx="112" cy="70" r="32" />
      <text className="rv-il-txt rv-il-tinta" x="112" y="64" textAnchor="middle" fontSize="20">1 €</text>
      <rect className="rv-il-goma" x="0" y="88" width="328" height="62" />
      <rect className="rv-il-tinta" x="18" y="88" width="12" height="14" />
      <rect className="rv-il-tinta" x="226" y="88" width="12" height="14" />
      <rect className="rv-il-tinta" x="298" y="88" width="12" height="14" />
      <path className="rv-il-medida rv-il-puntos" d="M69.7 88A46 46 0 0 0 154.3 88" />
      <path className="rv-il-medida" d="M174 88v28M168 88h12M168 116h12" />
      <text className="rv-il-txt rv-il-amarillo" x="186" y="107" fontSize="13">{t('profundidad')}</text>
      <rect className="rv-il-movil" x="272" y="30" width="30" height="56" rx="6" />
      <circle className="rv-il-tinta" cx="279" cy="74" r="3.5" />
      <path className="rv-il-mira" d="M266 74H170M178 68l-8 6 8 6" />
      <text className="rv-il-txt rv-il-tinta" x="218" y="64" textAnchor="middle" fontSize="13">{t('unPalmo')}</text>
      <text className="rv-il-txt rv-il-claro" x="270" y="130" textAnchor="middle" fontSize="13">{t('n3ARas')}</text>
    </svg>
  )
}

/** Encuadre de la foto (la cámara nativa no admite silueta encima): bien = moneda grande; mal = lejos o con dedos. */
export function EjemploEncuadre() {
  return (
    <svg viewBox="0 0 328 112" role="img" aria-label={t('n3EncuadreAlt')}>
      <rect className="rv-il-tinta" x="2" y="2" width="154" height="84" rx="10" />
      <circle className="rv-il-oro" cx="79" cy="42" r="30" /><circle className="rv-il-plata" cx="79" cy="42" r="21" />
      <path className="rv-il-goma" d="M2 54h154v22a10 10 0 0 1-10 10H12a10 10 0 0 1-10-10z" />
      <circle cx="138" cy="20" r="11" style={{ fill: 'var(--correcto)' }} /><path d="M133 20l4 4 7-8" style={{ fill: 'none', stroke: 'var(--sobre-oscuro)', strokeWidth: 2.5, strokeLinecap: 'round', strokeLinejoin: 'round' }} />
      <text className="rv-il-txt rv-il-tinta" x="79" y="105" textAnchor="middle" fontSize="13">{t('n3EncuadreBien')}</text>
      <rect className="rv-il-tinta" x="172" y="2" width="154" height="84" rx="10" />
      <circle className="rv-il-oro" cx="249" cy="46" r="10" /><circle className="rv-il-plata" cx="249" cy="46" r="7" />
      <path className="rv-il-goma" d="M172 54h154v22a10 10 0 0 1-10 10H182a10 10 0 0 1-10-10z" />
      <path d="M262 2c-2 20-6 34-10 44a8 8 0 0 0 14 6c8-14 14-30 16-50z" style={{ fill: 'var(--borde-fuerte)' }} />
      <circle cx="308" cy="20" r="11" style={{ fill: 'var(--ilegal)' }} /><path d="M304 16l8 8M312 16l-8 8" style={{ fill: 'none', stroke: 'var(--sobre-oscuro)', strokeWidth: 2.5, strokeLinecap: 'round' }} />
      <text className="rv-il-txt rv-il-tinta" x="249" y="105" textAnchor="middle" fontSize="13">{t('n3EncuadreMal')}</text>
    </svg>
  )
}

/** D-026: UNA foto por rueda con 3 monedas de 1 € (una de pie en cada estría, escalonadas);
 *  de esa foto el N3 saca interior, centro y exterior. Mide al momento; se repite desde el resultado.
 *  `destacar` = false deja el botón sin el amarillo (cuando en la pantalla hay otra acción antes). */
export function CapturaN3({ onFotos, Foto, destacar = true }: {
  /** `testigo`: optional side photo of the wear indicator, taken before the main photo (D-025). */
  onFotos: (fs: File[], testigo?: File) => void
  Foto: (p: { texto: React.ReactNode; onFoto: (f: File) => void; className?: string }) => JSX.Element
  destacar?: boolean
}) {
  const [hecha, setHecha] = useState(false)
  const [testigo, setTestigo] = useState<File>()
  // La guía se abre sola la primera vez; luego queda a un toque.
  const [verGuia, setVerGuia] = useState(() => !localStorage.getItem('rodi-guiaN3'))
  return (
    <div className="rv-pila">
      {verGuia
        ? <div className="rv-guia">
            <EjemploMoneda />
            <ol className="rv-guia-pasos">
              <li>{t('n3Paso1')}</li>
              <li>{t('n3Paso2')}</li>
              <li>{t('n3Paso3')}</li>
              <li>{t('n3Paso4')}</li>
            </ol>
            <EjemploEncuadre />
            <button className="rv-boton" onClick={() => { localStorage.setItem('rodi-guiaN3', '1'); setVerGuia(false) }}>{t('n3Entendido')}</button>
          </div>
        : <button className="rv-boton enlace" onClick={() => setVerGuia(true)}><Icono n="info" t="s" />{t('n3VerGuia')}</button>}
      <Foto className={'rv-captura' + (hecha ? ' ok' : destacar ? ' toca' : ' espera')}
        onFoto={f => { setHecha(true); onFotos([f], testigo) }}
        texto={<>
          <span className="rv-captura-num">{hecha ? <Icono n="check" /> : <Icono n="camara" />}</span>
          <span>{t('n3FotoRueda')}<small>{t('n3FotoRuedaSub')}</small></span>
        </>} />
      {/* Optional wear-indicator photo (D-025): taken first, sent together with the main photo. */}
      {!hecha && <Foto className={'rv-captura secundaria' + (testigo ? ' ok' : '')} onFoto={setTestigo}
        texto={<>
          <span className="rv-captura-num">{testigo ? <Icono n="check" /> : '+'}</span>
          <span>{t('n3Testigo')}<small>{testigo ? t('n3TestigoHecho') : t('n3TestigoSub')}</small></span>
        </>} />}
      {/* Lesson from the first real photos: far away, coins resting on top or fingers on them fail. */}
      {!hecha && <p className="ayuda"><b>{t('n3Cerca')}</b></p>}
    </div>
  )
}

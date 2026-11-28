// Captura guiada del dibujo (N3) para el mecánico, según nivel3/protocolo/PROTOCOLO.md:
// moneda de 1 € de pie en la estría EXTERIOR, móvil a ras de la goma, 1 foto (D-020: centro e interior, revisión del mecánico).
// Marcado según el diseño (docs/DISENO.md): guía de la moneda y una sola captura.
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

/** D-020: solo la estría EXTERIOR (centro e interior no se ven con el coche en el suelo).
 *  1 foto basta y mide al momento; si sale dudosa, se repite desde el resultado.
 *  `destacar` = false deja el botón sin el amarillo (cuando en la pantalla hay otra acción antes). */
export function CapturaN3({ onFotos, Foto, destacar = true }: {
  onFotos: (fs: File[]) => void
  Foto: (p: { texto: React.ReactNode; onFoto: (f: File) => void; className?: string }) => JSX.Element
  destacar?: boolean
}) {
  const [hecha, setHecha] = useState(false)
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
            <button className="rv-boton" onClick={() => { localStorage.setItem('rodi-guiaN3', '1'); setVerGuia(false) }}>{t('n3Entendido')}</button>
          </div>
        : <button className="rv-boton enlace" onClick={() => setVerGuia(true)}><Icono n="info" t="s" />{t('n3VerGuia')}</button>}
      <div className="rv-capturas">
        <Foto className={'rv-captura vertical' + (hecha ? ' ok' : destacar ? ' toca' : ' espera')}
          onFoto={f => { setHecha(true); onFotos([f]) }}
          texto={<>
            <span className="rv-captura-num">{hecha ? <Icono n="check" /> : <Icono n="camara" />}</span>
            {t('n3EstriaExterior')}
            <small>{t('ladoCalle')}</small>
          </>} />
      </div>
      {/* Lección de las primeras fotos reales: de lejos y con dedos encima fallan. Siempre visible. */}
      {!hecha && <p className="ayuda"><b>{t('n3Cerca')}</b></p>}
      <p className="rv-ayuda">{t('n3NoVisible')}</p>
    </div>
  )
}

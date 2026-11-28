// Captura guiada del dibujo (N3) para el mecánico, según nivel3/protocolo/PROTOCOLO.md:
// moneda de 1 € de pie en el surco, móvil a ras de la goma, 3 fotos (interior, centro, exterior) · D-023.
// Marcado según el diseño (docs/DISENO.md): guía de la moneda y una foto por estría.
import { useState } from 'react'
import { t } from './i18n'
import { Icono } from './ui'
import type { Zona } from './types'
import { ZONAS } from './types'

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

/** Hasta 3 fotos guiadas (interior, centro, exterior); con ≥ 1 ya se puede medir.
 *  `destacar` = false deja la zona que toca sin el amarillo (cuando en la pantalla hay otra acción antes). */
export function CapturaN3({ onFotos, Foto, destacar = true }: {
  onFotos: (fs: File[]) => void
  Foto: (p: { texto: React.ReactNode; onFoto: (f: File) => void; className?: string }) => JSX.Element
  destacar?: boolean
}) {
  const [fotos, setFotos] = useState<Partial<Record<Zona, File>>>({})
  // La guía se abre sola la primera vez; luego queda a un toque.
  const [verGuia, setVerGuia] = useState(() => !localStorage.getItem('rodi-guiaN3'))
  const siguiente = ZONAS.find(z => !fotos[z])
  const hechas = Object.keys(fotos).length
  const hacer = (z: Zona, f: File) => {
    const n = { ...fotos, [z]: f }; setFotos(n)
    if (ZONAS.every(x => n[x])) onFotos(ZONAS.map(x => n[x]!))
  }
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
      <div className="rv-capturas">{ZONAS.map((z, i) => {
        const ok = !!fotos[z]
        const toca = !ok && z === siguiente
        return (
          <Foto key={z} className={'rv-captura vertical' + (ok ? ' ok' : toca && destacar ? ' toca' : toca ? ' espera' : '')}
            onFoto={f => hacer(z, f)}
            texto={<>
              <span className="rv-captura-num">{ok ? <Icono n="check" /> : toca ? <Icono n="camara" /> : i + 1}</span>
              {t(z)}
              <small>{toca ? t('ahora') : !ok && z === 'exterior' ? t('ladoCalle') : ' '}</small>
            </>} />
        )
      })}</div>
      {/* Lección de las primeras fotos reales: de lejos y con dedos encima fallan. Siempre visible. */}
      {siguiente && <p className="ayuda"><b>{t('n3Cerca')}</b></p>}
      {/* Coche aparcado: a veces solo se llega a 1 zona. Se puede medir con las fotos que haya. */}
      {siguiente && hechas > 0 &&
        <button className="rv-boton secundario" onClick={() => onFotos(ZONAS.filter(x => fotos[x]).map(x => fotos[x]!))}>
          {t('n3MedirYa')} ({hechas} {hechas === 1 ? t('n3Foto1') : t('n3FotoN')})
        </button>}
      {siguiente && !hechas && <p className="rv-ayuda">{t('n3UnaBasta')}</p>}
    </div>
  )
}

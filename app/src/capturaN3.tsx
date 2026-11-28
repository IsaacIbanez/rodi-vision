// Captura guiada del dibujo (N3) para el mecánico, según nivel3/protocolo/PROTOCOLO.md:
// moneda de 1 € de pie en el surco, móvil a ras de la goma, 3 fotos (interior, centro, exterior).
import { useState } from 'react'
import { t } from './i18n'
import type { Zona } from './types'
import { ZONAS } from './types'

/** Ejemplo visual: banda vista de lado, moneda de pie en el surco y el móvil a ras de la goma. */
export function EjemploMoneda() {
  return (
    <svg className="ejemplo" viewBox="0 0 320 130" role="img" aria-label={t('n3EjemploAlt')}>
      {/* bloques de goma y fondo del surco */}
      <rect x="10" y="40" width="80" height="60" rx="6" fill="#35363a" />
      <rect x="130" y="40" width="80" height="60" rx="6" fill="#35363a" />
      <rect x="10" y="95" width="200" height="22" fill="#5d5e63" />
      {/* moneda de pie en el surco: borde dorado arriba */}
      <rect x="96" y="30" width="28" height="66" rx="4" fill="#c9a227" />
      <rect x="99" y="44" width="22" height="49" rx="3" fill="#b8bcc2" />
      <line x1="90" y1="40" x2="130" y2="40" stroke="#f6d100" strokeWidth="2" strokeDasharray="4 3" />
      <text x="110" y="24" fontSize="11" textAnchor="middle" fill="#35363a" fontWeight="700">1 €</text>
      {/* móvil a ras de la goma, mirando la cara de la moneda */}
      <rect x="250" y="38" width="22" height="40" rx="4" fill="#fff" stroke="#35363a" strokeWidth="2" />
      <circle cx="252" cy="58" r="3" fill="#35363a" />
      <line x1="245" y1="58" x2="135" y2="58" stroke="#3daa5c" strokeWidth="2" markerEnd="url(#fl)" />
      <text x="190" y="128" fontSize="10" textAnchor="middle" fill="#8a8a8a">~15 cm · {t('n3ARas')}</text>
      <defs><marker id="fl" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#3daa5c" /></marker></defs>
    </svg>
  )
}

/** Hasta 3 fotos guiadas (interior, centro, exterior); con ≥ 1 ya se puede medir. */
export function CapturaN3({ onFotos, Foto }: {
  onFotos: (fs: File[]) => void
  Foto: (p: { texto: React.ReactNode; onFoto: (f: File) => void; className?: string }) => JSX.Element
}) {
  const [fotos, setFotos] = useState<Partial<Record<Zona, File>>>({})
  // La guía se abre sola la primera vez; luego queda a un toque.
  const [verGuia, setVerGuia] = useState(() => !localStorage.getItem('rodi-guiaN3'))
  const siguiente = ZONAS.find(z => !fotos[z])
  const hacer = (z: Zona, f: File) => {
    const n = { ...fotos, [z]: f }; setFotos(n)
    if (ZONAS.every(x => n[x])) onFotos(ZONAS.map(x => n[x]!))
  }
  return (
    <div className="capturaN3">
      {verGuia
        ? <div className="guia">
            <EjemploMoneda />
            <ol>
              <li>{t('n3Paso1')}</li>
              <li>{t('n3Paso2')}</li>
              <li>{t('n3Paso3')}</li>
              <li>{t('n3Paso4')}</li>
            </ol>
            <button className="secundario" onClick={() => { localStorage.setItem('rodi-guiaN3', '1'); setVerGuia(false) }}>{t('n3Entendido')}</button>
          </div>
        : <button className="enlace" onClick={() => setVerGuia(true)}>ⓘ {t('n3VerGuia')}</button>}
      <div className="zonas3">{ZONAS.map(z => (
        <Foto key={z} className={'foto zona ' + (fotos[z] ? 'ok' : z === siguiente ? 'toca' : '')}
          onFoto={f => hacer(z, f)}
          texto={<><span className="icono">{fotos[z] ? '✓' : ZONAS.indexOf(z) + 1}</span>{t(z)}</>} />))}
      </div>
      {siguiente && <p className="ayuda">{t('n3Toca')} <b>{t(siguiente)}</b></p>}
      {/* Coche aparcado: a veces solo se llega a 1 zona. Se puede medir con las fotos que haya. */}
      {siguiente && Object.keys(fotos).length > 0 &&
        <button className="principal" onClick={() => onFotos(ZONAS.filter(x => fotos[x]).map(x => fotos[x]!))}>
          {t('n3MedirYa')} ({Object.keys(fotos).length} {Object.keys(fotos).length === 1 ? t('n3Foto1') : t('n3FotoN')})
        </button>}
      {siguiente && !Object.keys(fotos).length && <p className="ayuda">{t('n3UnaBasta')}</p>}
    </div>
  )
}

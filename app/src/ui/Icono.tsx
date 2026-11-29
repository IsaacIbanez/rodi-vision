// Iconos de trazo del sistema de diseño Rodi Vision (docs/DISENO.md): rejilla de 24 px, grosor 2,
// extremos redondos, color heredado del texto. Sustituyen a los emoji.
const TRAZOS = {
  camara: '<path d="M4 8h3l1.5-2h7L17 8h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z"/><circle cx="12" cy="13" r="3.5"/>',
  video: '<rect x="3" y="6.5" width="12.5" height="11" rx="2"/><path d="M15.5 10.5l5.5-3v9l-5.5-3"/>',
  check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  x: '<path d="M6 6l12 12M18 6L6 18"/>',
  mas: '<path d="M12 5v14M5 12h14"/>',
  flecha: '<path d="M5 12h14M13 6l6 6-6 6"/>',
  chevron: '<path d="M9 6l6 6-6 6"/>',
  volver: '<path d="M15 5l-7 7 7 7"/>',
  linterna: '<path d="M8 3h8v4l-2 3v10a1 1 0 0 1-1 1h-2a1 1 0 0 1-1-1V10L8 7V3z"/><path d="M8 7h8M12 13v2"/>',
  enlace: '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
  reiniciar: '<path d="M3.5 12a8.5 8.5 0 1 0 8.5-8.5 9.2 9.2 0 0 0-6.4 2.6L3.5 8"/><path d="M3.5 3.5V8H8"/>',
  ajustes: '<path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/>',
  crono: '<circle cx="12" cy="13" r="8"/><path d="M12 9v4l2.5 2M9.5 2.5h5"/>',
  espera: '<path d="M7 3.5h10M7 20.5h10M8 3.5V7l4 5 4-5V3.5M8 20.5V17l4-5 4 5v3.5"/>',
  alerta: '<path d="M12 3.5L2.5 20h19L12 3.5z"/><path d="M12 10v4.5M12 17.2v.3"/>',
  prohibido: '<circle cx="12" cy="12" r="8.5"/><path d="M6 6l12 12"/>',
  calendario: '<rect x="3.5" y="5" width="17" height="15" rx="2"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
  info: '<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5.5M12 7.8v.3"/>',
  lapiz: '<path d="M4 20l1-4L16.5 4.5l3 3L8 19l-4 1zM14.5 6.5l3 3"/>',
  coche: '<path d="M3 16v-3.5l2-5A2 2 0 0 1 6.9 6h10.2a2 2 0 0 1 1.9 1.5l2 5V16M3 16h18M3 16v2.5M21 16v2.5M3.5 12h17"/>',
  neumatico: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/><path d="M12 3v5M12 16v5M3 12h5M16 12h5"/>',
  regla: '<path d="M3 15.5L15.5 3l5.5 5.5L8.5 21 3 15.5zM7 12l2 2M10 9l2 2M13 6l2 2"/>',
  sensor: '<rect x="7" y="3" width="10" height="18" rx="2"/><path d="M10 7.5a3 3 0 0 1 4 0M8.5 5.5a5 5 0 0 1 7 0"/>',
  qr: '<path d="M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h2v2h-2zM18 14h2v2h-2zM14 18h2v2h-2zM18 18h2v2h-2z"/>',
  imprimir: '<path d="M7 8V3.5h10V8M7 17H4.5a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1h15a1 1 0 0 1 1 1v7a1 1 0 0 1-1 1H17M7 14h10v6.5H7z"/>',
  nube: '<path d="M7 18.5a4.5 4.5 0 0 1-.6-8.96 6 6 0 0 1 11.5 1.5A3.75 3.75 0 0 1 17.25 18.5H7z"/>',
  chip: '<rect x="6.5" y="6.5" width="11" height="11" rx="1.5"/><path d="M9.5 3v3.5M14.5 3v3.5M9.5 17.5V21M14.5 17.5V21M3 9.5h3.5M3 14.5h3.5M17.5 9.5H21M17.5 14.5H21"/>',
} as const

export type NombreIcono = keyof typeof TRAZOS

/** `t`: 's' = 18 px, sin valor = 24 px, 'l' = 32 px. Decorativo: el texto de al lado dice lo mismo. */
export function Icono({ n, t }: { n: NombreIcono; t?: 's' | 'l' }) {
  return <svg className={'rv-ico' + (t ? ' ' + t : '')} viewBox="0 0 24 24" aria-hidden="true"
    dangerouslySetInnerHTML={{ __html: TRAZOS[n] }} />
}

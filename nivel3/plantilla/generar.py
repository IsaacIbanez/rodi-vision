"""Plantilla imprimible del N3 (T-025): tarjeta que se apoya plana sobre la banda puenteando el
surco, con 2 marcadores ArUco (plano de la banda + escala), una ranura para meter la moneda de 1 €
de pie en el surco y una regla/cota de control para comprobar que se imprimió a escala 1:1.

    python -m nivel3.plantilla.generar        → plantilla.svg, plantilla.html, plantilla.json
    (y plantilla.pdf si encuentra Chrome/Edge para imprimir sin márgenes)

Todas las medidas en mm. `plantilla.json` lleva la geometría exacta para la medida (T-026):
origen = centro de la ranura, x a lo largo de la tarjeta (hacia el ArUco 1), y hacia arriba en el
papel; los ArUco están en el mismo plano que la banda (la tarjeta apoyada).
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import cv2

AQUI = Path(__file__).parent
DICCIONARIO = "DICT_4X4_50"
IDS = (0, 1)
LADO_ARUCO = 30.0           # mm, lado del marcador (sin el margen blanco)
SEP_CENTROS = 100.0         # mm entre centros de los dos ArUco
RANURA = (26.0, 3.2)        # mm (largo, ancho): moneda de 1 € = Ø 23,25 mm, 2,33 mm de grosor
TARJETA = (150.0, 56.0)     # mm, tarjeta a recortar
A4 = (210.0, 297.0)
ORIGEN = (A4[0] / 2, 60.0)  # centro de la ranura en la hoja (mm)
MONEDA_EUR = {"diametro_mm": 23.25, "grosor_mm": 2.33, "borde_dorado_mm": 3.5}


def _aruco_svg(id_: int, cx: float, cy: float, lado: float) -> str:
    dic = cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, DICCIONARIO))
    m = cv2.aruco.generateImageMarker(dic, id_, 6, borderBits=1)   # 4x4 + borde = 6 celdas
    n = m.shape[0]; c = lado / n
    x0, y0 = cx - lado / 2, cy - lado / 2
    rects = [f'<rect x="{x0 + j * c:.3f}" y="{y0 + i * c:.3f}" width="{c:.3f}" height="{c:.3f}"/>'
             for i in range(n) for j in range(n) if m[i, j] == 0]
    return f'<g fill="#000" shape-rendering="crispEdges">{"".join(rects)}</g>'


def _regla(x0: float, y: float, largo: int, arriba: bool = True) -> str:
    s = 1 if arriba else -1
    partes = [f'<line x1="{x0}" y1="{y}" x2="{x0 + largo}" y2="{y}" stroke="#000" stroke-width="0.25"/>']
    for mm in range(largo + 1):
        h = 4 if mm % 10 == 0 else 2.5 if mm % 5 == 0 else 1.5
        partes.append(f'<line x1="{x0 + mm}" y1="{y}" x2="{x0 + mm}" y2="{y - s * h}" stroke="#000" stroke-width="0.2"/>')
        if mm % 10 == 0:
            partes.append(f'<text x="{x0 + mm}" y="{y - s * 5.5}" font-size="2.6" text-anchor="middle">{mm // 10}</text>')
    return "".join(partes)


def generar() -> dict:
    ox, oy = ORIGEN
    tw, th = TARJETA
    cx0, cx1 = ox - SEP_CENTROS / 2, ox + SEP_CENTROS / 2
    rl, ra = RANURA
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{A4[0]}mm" height="{A4[1]}mm" viewBox="0 0 {A4[0]} {A4[1]}" font-family="Arial, sans-serif">
<rect width="{A4[0]}" height="{A4[1]}" fill="#fff"/>
<text x="{ox}" y="16" font-size="6" font-weight="bold" text-anchor="middle">RODI VISION · Plantilla de profunditat / profundidad (N3)</text>
<text x="{ox}" y="23" font-size="3.4" text-anchor="middle">Imprimeix al 100 % (sense «ajustar a la pàgina») · Imprime al 100 % (sin «ajustar a página»)</text>
<!-- tarjeta: línea de corte -->
<rect x="{ox - tw / 2}" y="{oy - th / 2}" width="{tw}" height="{th}" fill="none" stroke="#000" stroke-width="0.3" stroke-dasharray="2 1.5"/>
<text x="{ox - tw / 2}" y="{oy - th / 2 - 1.5}" font-size="2.6">✂ retalla / recorta</text>
{_aruco_svg(IDS[0], cx0, oy, LADO_ARUCO)}
{_aruco_svg(IDS[1], cx1, oy, LADO_ARUCO)}
<text x="{cx0}" y="{oy - LADO_ARUCO / 2 - 2}" font-size="2.6" text-anchor="middle">ArUco {IDS[0]}</text>
<text x="{cx1}" y="{oy - LADO_ARUCO / 2 - 2}" font-size="2.6" text-anchor="middle">ArUco {IDS[1]}</text>
<!-- ranura para la moneda (recortar el rectángulo gris) -->
<rect x="{ox - ra / 2}" y="{oy - rl / 2}" width="{ra}" height="{rl}" fill="#bbb" stroke="#000" stroke-width="0.3"/>
<line x1="{ox}" y1="{oy - th / 2 + 6}" x2="{ox}" y2="{oy - rl / 2 - 1}" stroke="#000" stroke-width="0.2"/>
<line x1="{ox}" y1="{oy + rl / 2 + 1}" x2="{ox}" y2="{oy + th / 2}" stroke="#000" stroke-width="0.2"/>
<text x="{ox}" y="{oy - th / 2 + 4}" font-size="2.4" text-anchor="middle">ranura 1 € · sobre el solc / surco</text>
<!-- regla de control dentro de la tarjeta (sirve también de escala en la foto) -->
{_regla(ox - 50, oy + th / 2 - 3, 100)}
<!-- cota de control fuera de la tarjeta -->
<text x="{ox}" y="{oy + th / 2 + 14}" font-size="3.4" font-weight="bold" text-anchor="middle">COTA DE CONTROL: aquesta barra ha de fer 100 mm / esta barra debe medir 100 mm</text>
<rect x="{ox - 50}" y="{oy + th / 2 + 17}" width="100" height="4" fill="#000"/>
{_regla(ox - 50, oy + th / 2 + 27, 100, arriba=False)}
<text x="{ox}" y="{oy + th / 2 + 36}" font-size="2.8" text-anchor="middle">Si no fa 100 mm (±1), torna a imprimir al 100 %. · Si no mide 100 mm (±1), vuelve a imprimir al 100 %.</text>
<!-- instrucciones -->
<g font-size="3.6">
<text x="20" y="{oy + th / 2 + 52}" font-weight="bold">Muntatge / Montaje</text>
<text x="20" y="{oy + th / 2 + 60}">1. Imprimeix al 100 % i comprova la cota de 100 mm. · Imprime al 100 % y comprueba la cota de 100 mm.</text>
<text x="20" y="{oy + th / 2 + 67}">2. Enganxa-la a un cartró pla i retalla la tarjeta i la ranura gris.</text>
<text x="24" y="{oy + th / 2 + 73}">Pégala a un cartón plano y recorta la tarjeta y la ranura gris.</text>
<text x="20" y="{oy + th / 2 + 81}">3. Posa-la plana sobre la banda, amb la ranura sobre el solc; moneda d'1 € dreta</text>
<text x="24" y="{oy + th / 2 + 87}">per la ranura fins al fons; foto a ras de la goma amb els 2 ArUco visibles.</text>
<text x="24" y="{oy + th / 2 + 94}">Ponla plana sobre la banda, con la ranura sobre el surco; moneda de 1 € de pie</text>
<text x="24" y="{oy + th / 2 + 100}">por la ranura hasta el fondo; foto a ras de la goma con los 2 ArUco visibles.</text>
</g>
</svg>'''
    geom = {
        "version": 1,
        "unidades": "mm",
        "origen": "centro de la ranura; x hacia el ArUco 1, y hacia arriba en el papel (perpendicular al surco)",
        "diccionario": DICCIONARIO,
        "lado_aruco_mm": LADO_ARUCO,
        "arucos": {str(IDS[0]): {"centro": [-SEP_CENTROS / 2, 0.0]}, str(IDS[1]): {"centro": [SEP_CENTROS / 2, 0.0]}},
        "esquinas_orden": "OpenCV: sup-izq, sup-der, inf-der, inf-izq (tal como se ve el papel)",
        "ranura": {"largo_mm": RANURA[0], "ancho_mm": RANURA[1], "eje": "y (la moneda entra perpendicular a la tarjeta, a lo largo del surco)"},
        "tarjeta_mm": list(TARJETA),
        "regla_control_mm": 100,
        "grosor_carton_mm": "medir y restar si la tarjeta va pegada a cartón (típico 1,5-2 mm)",
        "moneda_eur": MONEDA_EUR,
    }
    (AQUI / "plantilla.svg").write_text(svg, encoding="utf-8")
    (AQUI / "plantilla.json").write_text(json.dumps(geom, ensure_ascii=False, indent=2), encoding="utf-8")
    html = ('<!doctype html><meta charset="utf-8"><title>Plantilla N3</title>'
            '<style>@page{size:A4;margin:0}html,body{margin:0}svg{display:block}</style>' + svg)
    (AQUI / "plantilla.html").write_text(html, encoding="utf-8")
    _pdf()
    return geom


def _pdf() -> None:
    """PDF A4 sin márgenes con Chrome/Edge en modo headless (si hay)."""
    candidatos = [shutil.which(x) for x in ("chrome", "google-chrome", "msedge", "chromium")] + [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]
    exe = next((c for c in candidatos if c and Path(c).exists()), None)
    if not exe:
        print("Sin Chrome/Edge: imprime plantilla.html o plantilla.svg al 100 %.")
        return
    destino = AQUI / "plantilla.pdf"
    subprocess.run([exe, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={destino}", (AQUI / "plantilla.html").resolve().as_uri()],
                   check=False, capture_output=True, timeout=60)
    print("PDF:", destino if destino.exists() else "no se pudo generar")


if __name__ == "__main__":
    generar()
    print("ok:", ", ".join(p.name for p in sorted(AQUI.glob("plantilla.*"))))

"""Level 1: parses a tyre code written as text. No AI.

    from nivel1.api import interpretar
    interpretar("205/55 R16 91V DOT 3423")

Never raises: if something cannot be understood, the field is None and `avisos` explains why.
Contract: docs/CONTRATOS.md ("Nivel 1 y 2"). User-facing warnings stay in Spanish (D-028).
"""
from __future__ import annotations

import datetime as _dt
import re
from typing import Optional

# Load index (ETRTO/ISO 4000) -> kg per tyre.
CARGA_KG: dict[int, int] = {
    0: 45, 1: 46, 2: 47, 3: 48, 4: 50, 5: 51, 6: 53, 7: 54, 8: 56, 9: 58,
    10: 60, 11: 61, 12: 63, 13: 65, 14: 67, 15: 69, 16: 71, 17: 73, 18: 75, 19: 77,
    20: 80, 21: 82, 22: 85, 23: 87, 24: 90, 25: 92, 26: 95, 27: 97, 28: 100, 29: 103,
    30: 106, 31: 109, 32: 112, 33: 115, 34: 118, 35: 121, 36: 125, 37: 128, 38: 132, 39: 136,
    40: 140, 41: 145, 42: 150, 43: 155, 44: 160, 45: 165, 46: 170, 47: 175, 48: 180, 49: 185,
    50: 190, 51: 195, 52: 200, 53: 206, 54: 212, 55: 218, 56: 224, 57: 230, 58: 236, 59: 243,
    60: 250, 61: 257, 62: 265, 63: 272, 64: 280, 65: 290, 66: 300, 67: 307, 68: 315, 69: 325,
    70: 335, 71: 345, 72: 355, 73: 365, 74: 375, 75: 387, 76: 400, 77: 412, 78: 425, 79: 437,
    80: 450, 81: 462, 82: 475, 83: 487, 84: 500, 85: 515, 86: 530, 87: 545, 88: 560, 89: 580,
    90: 600, 91: 615, 92: 630, 93: 650, 94: 670, 95: 690, 96: 710, 97: 730, 98: 750, 99: 775,
    100: 800, 101: 825, 102: 850, 103: 875, 104: 900, 105: 925, 106: 950, 107: 975, 108: 1000,
    109: 1030, 110: 1060, 111: 1090, 112: 1120, 113: 1150, 114: 1180, 115: 1215, 116: 1250,
    117: 1285, 118: 1320, 119: 1360, 120: 1400, 121: 1450, 122: 1500, 123: 1550, 124: 1600,
    125: 1650, 126: 1700, 127: 1750, 128: 1800, 129: 1850, 130: 1900, 131: 1950, 132: 2000,
    133: 2060, 134: 2120, 135: 2180, 136: 2240, 137: 2300, 138: 2360, 139: 2430, 140: 2500,
    141: 2575, 142: 2650, 143: 2725, 144: 2800, 145: 2900, 146: 3000, 147: 3075, 148: 3150,
    149: 3250, 150: 3350,
}

# Speed symbol -> km/h. "ZR" in the size = >240 km/h (the service description wins).
VELOCIDAD_KMH: dict[str, int] = {
    "A1": 5, "A2": 10, "A3": 15, "A4": 20, "A5": 25, "A6": 30, "A7": 35, "A8": 40,
    "B": 50, "C": 60, "D": 65, "E": 70, "F": 80, "G": 90, "J": 100, "K": 110, "L": 120,
    "M": 130, "N": 140, "P": 150, "Q": 160, "R": 170, "S": 180, "T": 190, "U": 200,
    "H": 210, "V": 240, "W": 270, "Y": 300, "Z": 240,
}

# Size: 205/55 R16, 205/55R16, 205/55ZR16, 205/55 ZR 16, 205/55-16, 195/65 B 15, LT245/75R16...
_RE_SIZE = re.compile(
    r"(?<!\d)(?:P|LT|T)?\s*(\d{3})\s*[/\\]\s*(\d{2,3})\s*"
    r"(ZR|VR|HR|R|B|D|-)?\s*F?\s*(\d{2}(?:[.,]5)?)(?!\d)",
    re.I,
)
# Service description: 91V, 91 V, 91/89V, 91Y XL, (91Y)
_RE_SERVICE = re.compile(
    r"(?<![\d/])\(?(\d{2,3})(?:\s*/\s*(\d{2,3}))?\s*(A[1-8]|[B-HJ-NP-WYZ])\)?(?![A-Z0-9])",
    re.I,
)
# DOT: "DOT XXXX XXXX 3423", the date code is the last 4 digits of the DOT block.
_RE_DOT = re.compile(r"DOT\b[\s:.\-]*([A-Z0-9 ]{0,24}?)(\d{4})(?![\dA-Z])", re.I)
_RE_LONE_DATE = re.compile(r"(?<![\dA-Z])(\d{4})(?![\dA-Z])")


def _today() -> _dt.date:
    return _dt.date.today()


def _empty(texto: str) -> dict:
    return {
        "ancho_mm": None, "perfil_pct": None, "construccion": None, "llanta_pulgadas": None,
        "indice_carga": None, "carga_kg": None, "codigo_velocidad": None, "velocidad_kmh": None,
        "dot": None, "texto_leido": texto, "confianza": 0.0, "origen": "auto", "avisos": [],
    }


def _normalise(texto: str) -> str:
    t = texto.upper()
    # Typical OCR confusions inside numbers ("2O5/55" -> "205").
    t = re.sub(r"(?<=\d)[O](?=\d)|(?<=\d)O(?=[/\s])", "0", t)
    t = t.replace(" ", " ").replace("\\", "/")
    t = re.sub(r"\s+", " ", t).strip()
    if not re.search(r"\d{3}\s*/\s*\d{2}\s*(?:Z?R|-)\s*\d{2}", t):
        # OCR: the "/" read as "1", "l", "I" or "|" ("205155R16") or as a space ("205 55 R16").
        # (Even if there is a loose "205/55" elsewhere: OCR sometimes reads it twice.)
        def _slash(m: re.Match) -> str:
            ancho, perfil = int(m.group(1)), int(m.group(2))
            if 125 <= ancho <= 395 and 25 <= perfil <= 95 and perfil % 5 == 0:
                return f"{m.group(1)}/{m.group(2)} {m.group(3)}"
            return m.group(0)
        t = re.sub(r"(?<!\d)(\d{3})(?:[1LI|]| )(\d{2}) ?((?:Z?R|-) ?\d{2})", _slash, t, count=1)
    # OCR: rim stuck to the load index ("R1691V" -> "R16 91V").
    t = re.sub(r"(?<![A-Z0-9])(Z?R) ?(\d{2})(\d{2,3}) ?([A-HJ-NP-WYZ])(?![A-Z0-9])", r"\1\2 \3\4", t)
    return t


def _dot_date(cod: str, hoy: _dt.date) -> tuple[Optional[dict], Optional[str]]:
    semana, yy = int(cod[:2]), int(cod[2:])
    if not 1 <= semana <= 53:
        return None, f"DOT '{cod}': semana {semana} no válida"
    anyo = 2000 + yy
    if anyo > hoy.year or (anyo == hoy.year and semana > hoy.isocalendar()[1] + 1):
        return None, f"DOT '{cod}': fecha en el futuro, revisar"
    fabricado = _dt.date.fromisocalendar(anyo, min(semana, 52), 1)
    edad = (hoy - fabricado).days // 365
    return {"semana": semana, "anyo": anyo, "edad_anyos": max(edad, 0)}, None


def interpretar(texto, hoy: Optional[_dt.date] = None) -> dict:
    """Sidewall text -> N1/N2 contract dict. `hoy` is only for tests."""
    if not isinstance(texto, str):
        texto = "" if texto is None else str(texto)
    out = _empty(texto)
    avisos: list[str] = out["avisos"]
    hoy = hoy or _today()
    t = _normalise(texto)
    if not t:
        avisos.append("Texto vacío: no hay código que interpretar")
        return out

    found, expected = 0, 4  # size, service, DOT, (XL bonus)
    resto = t

    m = _RE_SIZE.search(t)
    if m:
        ancho, perfil, cons, llanta = int(m.group(1)), int(m.group(2)), m.group(3), m.group(4)
        cons = (cons or "R").upper()
        if cons == "-":
            cons = "D"
        elif cons in ("ZR", "VR", "HR"):
            cons = "R"
        llanta_n = float(llanta.replace(",", "."))
        out.update(
            ancho_mm=ancho, perfil_pct=perfil, construccion=cons,
            llanta_pulgadas=int(llanta_n) if llanta_n.is_integer() else llanta_n,
        )
        if not 105 <= ancho <= 395:
            avisos.append(f"Ancho {ancho} mm poco habitual, revisar")
        if not 20 <= perfil <= 95 or perfil % 5:
            avisos.append(f"Perfil {perfil} % poco habitual, revisar")
        if not 10 <= llanta_n <= 24:
            avisos.append(f"Llanta {llanta} pulgadas poco habitual, revisar")
        if m.group(3) and m.group(3).upper() == "ZR":
            out["zr"] = True
        found += 1
        resto = t[: m.start()] + " " + t[m.end():]
    else:
        avisos.append("No se encuentra la medida (ej. 205/55 R16)")

    # Remove the DOT block before looking for the service description (avoids false positives).
    d = _RE_DOT.search(resto)
    sin_dot = resto[: d.start()] + " " + resto[d.end():] if d else resto

    s = None
    for cand in _RE_SERVICE.finditer(sin_dot):
        ic = int(cand.group(1))
        if ic in CARGA_KG and ic >= 50:
            s = cand
            break
    if s:
        ic, ic2, vel = int(s.group(1)), s.group(2), s.group(3).upper()
        out.update(
            indice_carga=ic, carga_kg=CARGA_KG[ic],
            codigo_velocidad=vel, velocidad_kmh=VELOCIDAD_KMH.get(vel),
        )
        if ic2:
            out["indice_carga_doble"] = int(ic2)
        if vel == "Z":
            avisos.append("Código Z: velocidad > 240 km/h")
        found += 1
    else:
        avisos.append("No se encuentra el índice de carga y velocidad (ej. 91V)")

    if re.search(r"(?<![A-Z])(XL|EXTRA LOAD|RF|REINF(?:ORCED)?)(?![A-Z])", t):
        out["xl"] = True
    if re.search(r"(?<![A-Z])(RFT|RUN ?FLAT|ROF|SSR|ZP|DSST|EMT)(?![A-Z])", t):
        out["runflat"] = True
    if re.search(r"(?<![A-Z])(M\+S|M ?& ?S|M/S)(?![A-Z])", t):
        out["ms"] = True

    cod = None
    if d:
        cod = d.group(2)
    else:
        # No "DOT": accept a 4-digit number that looks like a date (wwyy) and is not part of the
        # size or the service description.
        for f in _RE_LONE_DATE.finditer(sin_dot):
            c = f.group(1)
            if 1 <= int(c[:2]) <= 53 and int(c[2:]) <= hoy.year % 100:
                cod = c
                avisos.append(f"Fecha '{c}' leída sin la palabra DOT, confirmar")
                break
    if cod:
        dot, aviso = _dot_date(cod, hoy)
        if aviso:
            avisos.append(aviso)
        if dot:
            out["dot"] = dot
            found += 1
            if dot["edad_anyos"] >= 10:
                avisos.append(f"Neumático de {dot['edad_anyos']} años: sustituir")
            elif dot["edad_anyos"] >= 6:
                avisos.append(f"Neumático de {dot['edad_anyos']} años: comprobar envejecimiento")
    elif re.search(r"DOT", t):
        avisos.append("DOT sin código de fecha de 4 dígitos")
    else:
        avisos.append("No se encuentra el DOT (fecha de fabricación)")

    # Confidence: fraction of blocks read, penalised by "check" warnings.
    revisar = sum("revisar" in a or "confirmar" in a for a in avisos)
    conf = found / (expected - 1) - 0.1 * revisar
    out["confianza"] = round(max(0.0, min(1.0, conf)), 2)
    return out

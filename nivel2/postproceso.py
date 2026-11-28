"""Corrige caracteres que el OCR (local o IA) confunde, usando el formato fijo del código (T-017).

    corregir(texto) -> texto        # antes de nivel1.interpretar; nunca lanza

El código del flanco tiene huecos de tipo conocido: `ancho/perfil R llanta carga velocidad` y
`DOT … SSAA`. En un hueco de dígitos, una letra parecida es casi seguro un dígito mal leído
(O→0, I→1, Z→2, S→5, B→8, G→6…). Solo se corrige si el resultado es una medida PLAUSIBLE
(ancho 125-355 acabado en 5, perfil 25-85 múltiplo de 5, llanta 10-24, carga 50-130,
DOT semana 01-53 y año ≤ el actual); si no, el texto se deja tal cual.
"""
from __future__ import annotations

import datetime as _dt
import re

# Letras que el OCR lee en lugar de dígitos (en huecos donde solo puede haber dígitos)
A_DIGITO = {"O": "0", "Q": "0", "D": "0", "U": "0", "I": "1", "L": "1", "|": "1", "!": "1", "J": "1",
            "Z": "2", "S": "5", "B": "8", "G": "6", "A": "4", "T": "7"}
D = "[0-9OQDUILJ|!ZSBGAT]"            # carácter que puede ser un dígito
DC = "[0-9OQDILJ|!ZSBG]"              # ídem para la carga (sin T/A/U, que son letras de velocidad)
VELOCIDADES = set("JKLMNPQRSTUHVWY")

_MEDIDA = re.compile(
    rf"(?P<a>{D}{{3}})\s*(?P<sep>[/71I|\\]?)\s*(?P<p>{D}{{2}})\s*[-–]?\s*(?P<c>Z?R)\s*(?P<ll>{D}{{2}})"
    rf"(?:\s*(?P<ic>{DC}{{2,3}}(?:/{DC}{{2,3}})?)\s*(?P<v>[A-Z])(?![0-9A-Z]))?")
_DOT = re.compile(r"\bDOT\s*((?:[0-9A-Z|!]{2,5}\s*){1,4})")


def _dig(s: str) -> str:
    return "".join(A_DIGITO.get(ch, ch) for ch in s)


def _medida_ok(a: str, p: str, ll: str) -> bool:
    if not (a.isdigit() and p.isdigit() and ll.isdigit()):
        return False
    a, p, ll = int(a), int(p), int(ll)
    return 125 <= a <= 355 and a % 5 == 0 and 25 <= p <= 85 and p % 5 == 0 and 10 <= ll <= 24


def _carga_ok(ic: str) -> bool:
    return all(x.isdigit() and 50 <= int(x) <= 130 for x in ic.split("/"))


def _fecha_ok(f: str, hoy: _dt.date) -> bool:
    return f.isdigit() and 1 <= int(f[:2]) <= 53 and int(f[2:]) <= hoy.year % 100


def _medida(t: str) -> str:
    """Primera medida plausible del texto, reescrita como `205/55 R16 91V`."""
    for i in range(len(t)):
        if i and t[i - 1].isdigit():
            continue  # no empezar a mitad de un número
        m = _MEDIDA.match(t, i)
        if not m:
            continue
        a, p, ll = _dig(m["a"]), _dig(m["p"]), _dig(m["ll"])
        if not _medida_ok(a, p, ll):
            continue
        nuevo = f"{a}/{p} {m['c']}{ll}"
        if m["ic"]:
            ic = _dig(m["ic"])
            if _carga_ok(ic) and m["v"] in VELOCIDADES:
                nuevo += f" {ic}{m['v']}"
            else:  # la carga no cuadra: se corrige solo la medida y el resto queda igual
                return t[:m.start()] + nuevo + t[m.end("ll"):]
        return t[:m.start()] + nuevo + t[m.end():]
    return t


def _dot(t: str, hoy: _dt.date) -> str:
    """Los 4 últimos caracteres tras `DOT` son la fecha SSAA: ahí solo hay dígitos."""
    m = _DOT.search(t)
    if not m:
        return t
    codigo = m.group(1).rstrip()
    if len(codigo.replace(" ", "")) < 4:
        return t
    fin = m.start(1) + len(codigo)
    fecha = codigo[-4:]
    if " " in fecha:
        return t
    nueva = _dig(fecha)
    if nueva == fecha or not _fecha_ok(nueva, hoy):
        return t
    resto = codigo[:-4]
    sep = "" if not resto or resto.endswith(" ") else " "
    return t[:m.start(1)] + resto + sep + nueva + t[fin:]


def corregir(texto: str, hoy: _dt.date | None = None) -> str:
    if not texto:
        return texto or ""
    try:
        hoy = hoy or _dt.date.today()
        t = re.sub(r"\s+", " ", str(texto).upper()).strip()
        t = re.sub(r"\b(?:D0T|DO7|D07|0OT|O0T|00T|DQT)\b", "DOT", t)
        t = _medida(t)
        t = _dot(t, hoy)
        return t
    except Exception:  # noqa: BLE001 — nunca romper la lectura por el postproceso
        return texto

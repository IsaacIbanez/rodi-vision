"""Fixes characters the OCR (local or AI) confuses, using the fixed format of the tyre code (T-017, by n3).

    corregir(texto) -> texto        # before nivel1.interpretar; never raises

The sidewall code has slots of a known type: `width/aspect R rim load speed` and `DOT … WWYY`. In a digit slot,
a look-alike letter is almost certainly a misread digit (O→0, I→1, Z→2, S→5, B→8, G→6…). It is only corrected if
the result is a PLAUSIBLE size (width 125-355 ending in 5, aspect 25-85 multiple of 5, rim 10-24, load 50-130,
DOT week 01-53 and year ≤ the current one); otherwise the text is left as it is.
"""
from __future__ import annotations

import datetime as _dt
import re

# Letters the OCR reads instead of digits (in slots that can only hold digits)
A_DIGITO = {"O": "0", "Q": "0", "D": "0", "U": "0", "I": "1", "L": "1", "|": "1", "!": "1", "J": "1",
            "Z": "2", "S": "5", "B": "8", "G": "6", "A": "4", "T": "7"}
D = "[0-9OQDUILJ|!ZSBGAT]"            # character that may be a digit
DC = "[0-9OQDILJ|!ZSBG]"              # same for the load index (without T/A/U, which are speed letters)
SPEEDS = set("JKLMNPQRSTUHVWY")

_SIZE = re.compile(
    rf"(?P<a>{D}{{3}})\s*(?P<sep>[/71I|\\]?)\s*(?P<p>{D}{{2}})\s*[-–]?\s*(?P<c>Z?R|8(?=[12][0-9]))\s*(?P<ll>{D}{{2}})"
    rf"(?:\s*(?P<ic>{DC}{{2,3}}(?:/{DC}{{2,3}})?)\s*(?P<v>[A-Z])(?![0-9A-Z]))?")
_DOT = re.compile(r"\bDOT\s*((?:[0-9A-Z|!]{2,5}\s*){1,4})")


def _dig(s: str) -> str:
    return "".join(A_DIGITO.get(ch, ch) for ch in s)


def _size_ok(a: str, p: str, ll: str) -> bool:
    if not (a.isdigit() and p.isdigit() and ll.isdigit()):
        return False
    a, p, ll = int(a), int(p), int(ll)
    return 125 <= a <= 355 and a % 5 == 0 and 25 <= p <= 85 and p % 5 == 0 and 10 <= ll <= 24


def _load_ok(ic: str) -> bool:
    return all(x.isdigit() and 50 <= int(x) <= 130 for x in ic.split("/"))


def _date_ok(f: str, hoy: _dt.date) -> bool:
    return f.isdigit() and 1 <= int(f[:2]) <= 53 and int(f[2:]) <= hoy.year % 100


def _size(t: str) -> str:
    """First plausible size in the text, rewritten as `205/55 R16 91V`."""
    for i in range(len(t)):
        if i and t[i - 1].isdigit():
            continue  # never start in the middle of a number
        m = _SIZE.match(t, i)
        if not m:
            continue
        a, p, ll = _dig(m["a"]), _dig(m["p"]), _dig(m["ll"])
        if not _size_ok(a, p, ll):
            continue
        nuevo = f"{a}/{p} {'R' if m['c'] == '8' else m['c']}{ll}"  # T-132: R read as 8
        if m["ic"]:
            ic = _dig(m["ic"])
            if _load_ok(ic) and m["v"] in SPEEDS:
                nuevo += f" {ic}{m['v']}"
            else:  # the load does not fit: fix only the size and leave the rest as it is
                return t[:m.start()] + nuevo + t[m.end("ll"):]
        return t[:m.start()] + nuevo + t[m.end():]
    return t


def _dot(t: str, hoy: _dt.date) -> str:
    """The last 4 characters after `DOT` are the WWYY date: only digits can be there."""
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
    if nueva == fecha or not _date_ok(nueva, hoy):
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
        # T-132: OCR junk inside the DOT code ("DOT 1CX4L@21HP2624") hides the date: drop non-code symbols there
        t = re.sub(r"(\bDOT\s*)(\S+(?:\s\S+){0,3})",
                   lambda m: m.group(1) + re.sub(r"[^0-9A-Z |!/]", "", m.group(2)), t, count=1)
        # T-132: size with the slash lost and a junk word before the rim ("18565 FICTENT R15 88H" -> 185/65 R15 88H)
        t = re.sub(r"\b((?:1[2-9]|2[0-9]|3[0-5])5)([2-8][05])\b(?:\s+[A-Z]{2,})?\s+(Z?R\s?(?:1[0-9]|2[0-4]))\b",
                   r"\1/\2 \3", t)
        t = _size(t)
        t = _dot(t, hoy)
        return t
    except Exception:  # noqa: BLE001 — post-processing must never break the read
        return texto

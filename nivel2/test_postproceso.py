"""Tests for nivel2/postproceso.py (T-017): real and synthetic wrong reads → correct code."""
import datetime as dt

import pytest

from nivel1.api import interpretar
from nivel2.postproceso import corregir

HOY = dt.date(2026, 11, 28)


def _fields(texto):
    p = interpretar(texto, hoy=HOY)
    dot = (p["dot"]["semana"], p["dot"]["anyo"]) if p["dot"] else None
    return (p["ancho_mm"], p["perfil_pct"], p["llanta_pulgadas"], p["indice_carga"], p["codigo_velocidad"], dot)


# (OCR read, real code). The ones marked "real" are rapidocr 1.2.3 outputs on n12's bench or from the app;
# the rest are typical confusions O↔0, S↔5, B↔8, I↔1, Z↔2, '/' lost or read as 7/1.
CASOS = [
    ("205/S5 R16 91V", "205/55 R16 91V"),
    ("205/55 RI6 91V", "205/55 R16 91V"),
    ("205/55 R16 9IV", "205/55 R16 91V"),
    ("Z05/55 R16 91V", "205/55 R16 91V"),
    ("205755R16 91V", "205/55 R16 91V"),
    ("205155R16 91V", "205/55 R16 91V"),                                  # real (app)
    ("2O5/55R16 9lV", "205/55 R16 91V"),
    ("205/55-R16 91V", "205/55 R16 91V"),
    ("2O5/S5 RI6 9IV", "205/55 R16 91V"),
    ("I95/65 R15 9IH", "195/65 R15 91H"),
    ("225/4S ZR17 94W XL", "225/45 ZR17 94W XL"),
    ("215/7O R15 IO2Y", "215/70 R15 102Y"),
    ("185/G5 R14 86T", "185/65 R14 86T"),
    ("245/50 RIA 101T", "245/50 R14 101T"),
    ("205/55 R16 91V DOT EJ8J 3RT1 34Z3", "205/55 R16 91V DOT EJ8J 3RT1 3423"),
    ("205/55 R16 91V DOT EJ8J 3RT1 O821", "205/55 R16 91V DOT EJ8J 3RT1 0821"),
    ("205/55 R16 91V D0T EJ8J 3RT1 3423", "205/55 R16 91V DOT EJ8J 3RT1 3423"),
    ("205/55 R16 91V DOT EJ8J 3RT1 I9Z1", "205/55 R16 91V DOT EJ8J 3RT1 1921"),
    ("205/55 R16 91V DOT EJ8J 3RT1 4S2S", "205/55 R16 91V DOT EJ8J 3RT1 4525"),
    ("TUBLE5 205/65 R16 93V DOT 3VOC 3MCW3522", "205/65 R16 93V DOT 3V0C 3MCW 3522"),   # real (1.2.3)
    ("UBLES205/50 R14 101T DOT K110 NEAM4325", "205/50 R14 101T DOT K140 NEAM 4325"),   # real (1.2.3)
    ("TUELE235 35 R16 92W XL DOT 225VKT9F2825", "235/35 R16 92W XL DOT 225V KT9F 2825"),  # real (1.2.3)
    ("TUBELESS 185/60 R18 98T DOT 8YYWR5XW4725", "185/60 R18 98T DOT 8YYW R5XW 4725"),    # real (1.4.4)
]


@pytest.mark.parametrize("leido,real", CASOS)
def test_fixes_reads(leido, real):
    assert _fields(corregir(leido, HOY)) == _fields(real)


def test_enough_cases_and_improvement():
    """≥ 20 wrong reads, and post-processing fixes most of those the N1 parser alone cannot understand."""
    assert len(CASOS) >= 20
    antes = sum(_fields(leido) == _fields(real) for leido, real in CASOS)
    despues = sum(_fields(corregir(leido, HOY)) == _fields(real) for leido, real in CASOS)
    assert despues == len(CASOS) and despues >= antes  # T-153: the N1 parser alone got better (T-149)


@pytest.mark.parametrize("texto", [
    "205/55 R16 91V DOT EJ8J 3RT1 3423",   # already right: untouched
    "TUBELESS",
    "MICHELIN PRIMACY 4",
    "",
    "POTENCIA 205/55 R16",
])
def test_does_not_break_correct_text(texto):
    assert _fields(corregir(texto, HOY)) == _fields(texto)


def test_does_not_invent_impossible_sizes():
    # 905/55 is not a plausible width: it is not "corrected" into anything
    assert corregir("9O5/S5 R16", HOY) == "9O5/S5 R16"
    # DOT date in the future: left as it is
    assert corregir("DOT EJ8J 3RT1 34Z9", HOY).endswith("34Z9")


def test_never_raises():
    assert corregir(None) == ""
    assert isinstance(corregir("|||///!!!"), str)


# --- T-132: patterns seen in Didac's real photos (local OCR) ---
def test_t132_junk_inside_dot_code():
    from nivel1.api import interpretar
    from nivel2.postproceso import corregir
    p = interpretar(corregir("205/45 R17 88Y STEEL DOT 1CX4L@21HP2624"))
    assert p["dot"]["semana"] == 26 and p["dot"]["anyo"] == 2024 and p["ancho_mm"] == 205


def test_t132_size_without_slash_and_junk_word_before_rim():
    from nivel1.api import interpretar
    from nivel2.postproceso import corregir
    p = interpretar(corregir("RADIAL 18565 FICTENT R15 88H"))
    assert (p["ancho_mm"], p["perfil_pct"], p["llanta_pulgadas"], p["indice_carga"]) == (185, 65, 15, 88)


def test_t132_dot_cleanup_keeps_a_following_size():
    from nivel1.api import interpretar
    from nivel2.postproceso import corregir
    p = interpretar(corregir("DOT XX@X 2826 205/55 R16 91V"))
    assert p["ancho_mm"] == 205 and p["dot"]["anyo"] == 2026


def test_t132_r_read_as_8_glued_size():
    from nivel1.api import interpretar
    from nivel2.postproceso import corregir
    p = interpretar(corregir("RADIAL 22575081798Y UHP"))
    assert (p["ancho_mm"], p["perfil_pct"], p["llanta_pulgadas"], p["indice_carga"], p["codigo_velocidad"]) == \
        (225, 50, 17, 98, "Y")

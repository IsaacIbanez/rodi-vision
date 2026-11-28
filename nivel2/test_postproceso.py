"""Tests de nivel2/postproceso.py (T-017): lecturas erróneas reales y sintéticas → código correcto."""
import datetime as dt

import pytest

from nivel1.api import interpretar
from nivel2.postproceso import corregir

HOY = dt.date(2026, 11, 28)


def _campos(texto):
    p = interpretar(texto, hoy=HOY)
    dot = (p["dot"]["semana"], p["dot"]["anyo"]) if p["dot"] else None
    return (p["ancho_mm"], p["perfil_pct"], p["llanta_pulgadas"], p["indice_carga"], p["codigo_velocidad"], dot)


# (lectura del OCR, código real). Las marcadas "real" son salidas de rapidocr 1.2.3 en el banco de n12
# o de la app; el resto, confusiones típicas O↔0, S↔5, B↔8, I↔1, Z↔2, '/' perdida o leída como 7/1.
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
def test_corrige_lecturas(leido, real):
    assert _campos(corregir(leido, HOY)) == _campos(real)


def test_casos_suficientes_y_mejora():
    """≥ 20 lecturas erróneas y el postproceso arregla la mayoría de las que el N1 solo no entiende."""
    assert len(CASOS) >= 20
    antes = sum(_campos(leido) == _campos(real) for leido, real in CASOS)
    despues = sum(_campos(corregir(leido, HOY)) == _campos(real) for leido, real in CASOS)
    assert despues == len(CASOS) and antes < len(CASOS) // 2


@pytest.mark.parametrize("texto", [
    "205/55 R16 91V DOT EJ8J 3RT1 3423",   # ya bien: no se toca
    "TUBELESS",
    "MICHELIN PRIMACY 4",
    "",
    "POTENCIA 205/55 R16",
])
def test_no_rompe_lo_correcto(texto):
    assert _campos(corregir(texto, HOY)) == _campos(texto)


def test_no_inventa_medidas_imposibles():
    # 905/55 no es un ancho plausible: no se "corrige" a nada
    assert corregir("9O5/S5 R16", HOY) == "9O5/S5 R16"
    # fecha DOT del futuro: se deja tal cual
    assert corregir("DOT EJ8J 3RT1 34Z9", HOY).endswith("34Z9")


def test_nunca_lanza():
    assert corregir(None) == ""
    assert isinstance(corregir("|||///!!!"), str)

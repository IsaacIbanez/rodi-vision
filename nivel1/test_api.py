import datetime as dt

import pytest

from core.esquemas import validar
from nivel1.api import CARGA_KG, VELOCIDAD_KMH, interpretar

HOY = dt.date(2026, 11, 28)


def f(texto):
    return interpretar(texto, hoy=HOY)


def test_contract_case():
    r = f("205/55 R16 91V DOT 3423")
    assert r["ancho_mm"] == 205 and r["perfil_pct"] == 55
    assert r["construccion"] == "R" and r["llanta_pulgadas"] == 16
    assert r["indice_carga"] == 91 and r["carga_kg"] == 615
    assert r["codigo_velocidad"] == "V" and r["velocidad_kmh"] == 240
    assert r["dot"] == {"semana": 34, "anyo": 2023, "edad_anyos": 3}
    assert r["texto_leido"] == "205/55 R16 91V DOT 3423"
    assert r["origen"] == "auto" and r["avisos"] == []
    assert r["confianza"] == 1.0
    _, errores = validar(1, r)
    assert errores == []


# (text, width, aspect, rim, load index, speed, (week, year) | None)
CASOS = [
    ("205/55R16 91V DOT 3423", 205, 55, 16, 91, "V", (34, 2023)),
    ("205/55 R 16 91 V", 205, 55, 16, 91, "V", None),
    ("205/55r16 91v dot 3423", 205, 55, 16, 91, "V", (34, 2023)),
    ("  205 / 55  R16   91V  ", 205, 55, 16, 91, "V", None),
    ("225/45ZR17 94W XL", 225, 45, 17, 94, "W", None),
    ("225/45 ZR 17 94Y XL DOT 0120", 225, 45, 17, 94, "Y", (1, 2020)),
    ("195/65 R15 91H M+S", 195, 65, 15, 91, "H", None),
    ("175/65R14 82T", 175, 65, 14, 82, "T", None),
    ("235/35 R19 91Y XL", 235, 35, 19, 91, "Y", None),
    ("155/80 R13 79T", 155, 80, 13, 79, "T", None),
    ("315/35 R20 110Y XL", 315, 35, 20, 110, "Y", None),
    ("LT245/75R16 120/116S", 245, 75, 16, 120, "S", None),
    ("P215/65R15 95H", 215, 65, 15, 95, "H", None),
    ("215/65 R16C 109/107T", 215, 65, 16, 109, "T", None),
    ("205/55 R16 91V DOT EJ8J 3RT1 3423", 205, 55, 16, 91, "V", (34, 2023)),
    ("DOT B3XY 4521 205/55R16 91V", 205, 55, 16, 91, "V", (45, 2021)),
    ("MICHELIN PRIMACY 4 205/55 R16 91V TUBELESS DOT 3423", 205, 55, 16, 91, "V", (34, 2023)),
    ("Continental 225/40R18 92Y XL ContiSportContact 5 DOT 1219", 225, 40, 18, 92, "Y", (12, 2019)),
    ("205/55 R16 91V\nDOT 3423", 205, 55, 16, 91, "V", (34, 2023)),
    ("185/60 R14 82H 0524", 185, 60, 14, 82, "H", (5, 2024)),
    ("2O5/55 R16 91V", 205, 55, 16, 91, "V", None),
    ("205/55 R16 (91V)", 205, 55, 16, 91, "V", None),
    ("245/40 R18 97Y RFT DOT 2622", 245, 40, 18, 97, "Y", (26, 2022)),
    ("165/70R13 79T DOT 5225", 165, 70, 13, 79, "T", (52, 2025)),
    ("265/70 R16 112H", 265, 70, 16, 112, "H", None),
    ("145/80 R12 74Q", 145, 80, 12, 74, "Q", None),
]


@pytest.mark.parametrize("texto,ancho,perfil,llanta,ic,vel,dot", CASOS)
def test_variants(texto, ancho, perfil, llanta, ic, vel, dot):
    r = f(texto)
    assert (r["ancho_mm"], r["perfil_pct"], r["llanta_pulgadas"]) == (ancho, perfil, llanta)
    assert (r["indice_carga"], r["codigo_velocidad"]) == (ic, vel)
    assert r["carga_kg"] == CARGA_KG[ic] and r["velocidad_kmh"] == VELOCIDAD_KMH[vel]
    if dot:
        assert (r["dot"]["semana"], r["dot"]["anyo"]) == dot
    else:
        assert r["dot"] is None
    assert validar(1, r)[1] == []


def test_zr_construction_r():
    r = f("225/45ZR17 94W")
    assert r["construccion"] == "R" and r.get("zr") is True


def test_bias_ply():
    r = f("5.00-16")  # no "/": not a metric size -> does not invent
    assert r["ancho_mm"] is None
    r = f("195/80-15 96Q")
    assert r["construccion"] == "D" and r["llanta_pulgadas"] == 15


def test_xl_runflat_ms():
    r = f("245/40 R18 97Y XL RFT M+S")
    assert r["xl"] and r["runflat"] and r["ms"]


def test_dual_load_index():
    r = f("215/65 R16C 109/107T")
    assert r["indice_carga_doble"] == 107


def test_half_inch_rim():
    r = f("215/75 R17.5 126/124M")
    assert r["llanta_pulgadas"] == 17.5 and r["indice_carga"] == 126


def test_complete_tables():
    assert all(i in CARGA_KG for i in range(60, 126))
    assert CARGA_KG[60] == 250 and CARGA_KG[100] == 800 and CARGA_KG[125] == 1650
    assert {"L", "M", "N", "P", "Q", "R", "S", "T", "U", "H", "V", "W", "Y"} <= VELOCIDAD_KMH.keys()


def test_age_and_old_tyre_warnings():
    r = f("205/55 R16 91V DOT 0115")
    assert r["dot"]["edad_anyos"] == 11
    assert any("sustituir" in a for a in r["avisos"])


@pytest.mark.parametrize("texto", ["", "   ", None, 12345, "hola que tal", "@@@///***"])
def test_invalid_do_not_raise(texto):
    r = f(texto)
    assert r["ancho_mm"] is None and r["indice_carga"] is None and r["dot"] is None
    assert r["avisos"] and r["confianza"] == 0.0
    assert validar(1, r)[1] == []


def test_dot_invalid_week():
    r = f("205/55 R16 91V DOT 6023")
    assert r["dot"] is None and any("semana" in a for a in r["avisos"])


def test_dot_in_the_future():
    r = f("205/55 R16 91V DOT 1030")
    assert r["dot"] is None and any("futuro" in a for a in r["avisos"])


def test_partial_low_confidence():
    r = f("205/55 R16")
    assert r["ancho_mm"] == 205 and r["indice_carga"] is None
    assert 0 < r["confianza"] < 0.5


def test_ocr_noise():
    r = f("..TUBELESS.. 205/55 R16 91V ~~ DOT: EJ8J 3423 | MADE IN SPAIN")
    assert r["indice_carga"] == 91 and r["dot"]["anyo"] == 2023


def test_without_today_does_not_fail():
    assert interpretar("205/55 R16 91V DOT 3423")["dot"]["anyo"] == 2023


# T-016: typical OCR errors (real photo from Didac: "205155R16 91V").
@pytest.mark.parametrize("texto,ancho,perfil,llanta,ic,vel", [
    ("RADIAL 205155R16 91V DOT 2826", 205, 55, 16, 91, "V"),
    ("RADIAL 205/55 TUBELESS 205155R16 91V DOT EJ8J 2826", 205, 55, 16, 91, "V"),  # T-020
    ("205l55 R16 91V", 205, 55, 16, 91, "V"),
    ("225|45ZR17 94W", 225, 45, 17, 94, "W"),
    ("205 55 R16 91V", 205, 55, 16, 91, "V"),
    ("195/65 R1591H", 195, 65, 15, 91, "H"),
    ("TUBELESS 185/65 R18101W XL", 185, 65, 18, 101, "W"),
])
def test_ocr_glued(texto, ancho, perfil, llanta, ic, vel):
    r = f(texto)
    assert (r["ancho_mm"], r["perfil_pct"], r["llanta_pulgadas"]) == (ancho, perfil, llanta)
    assert (r["indice_carga"], r["codigo_velocidad"]) == (ic, vel)


def test_ocr_does_not_invent_slash():
    # A 6-digit number that is not a plausible size is not converted.
    r = f("123199R16")
    assert r["ancho_mm"] is None

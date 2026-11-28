"""Tests for nivel5/evaluar.py part normalisation of Rodi's sheets (T-125)."""
from nivel5.evaluar import _base, pieza_real


def test_plural_parts_are_not_otro():
    p, _ = pieza_real("faros delanteros", "delante")
    assert _base(p) == "faro"


def test_both_sides():
    p, lado = pieza_real("retrovisores", "ambos")
    assert p.startswith("retrovisor_") and lado is None


def test_singular_unchanged():
    assert pieza_real("puerta trasera", "izquierda") == ("puerta_trasera_izquierda", "izquierda")
    assert pieza_real("paragolpes trasero", "detras")[0] == "parachoques_trasero"
    assert pieza_real("rueda delantera", "izquierda")[0] == "llanta_delantera_izquierda"


def test_free_text_zones_of_rodis_sheets():
    assert pieza_real("Borde del techo", "izquierda")[0] == "techo"
    assert pieza_real("Portón trasero", "izquierda")[0] == "maletero"
    assert pieza_real("Bajo de puerta / estribo izquierdo", "izquierda")[0] == "estribo_izquierdo"
    assert pieza_real("cosa rara", "")[0] == "otro"


def test_all_rodi_sheets_have_a_part():
    from pathlib import Path
    from nivel5.evaluar import leer_ficha
    fichas = sorted(Path("data/rodi/nivel5").glob("*.txt"))
    if not fichas:
        return
    otro = [d["texto"] for f in fichas for d in leer_ficha(f)["danos"] if d["pieza"] == "otro"]
    assert otro == []

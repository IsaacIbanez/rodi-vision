"""Tests de T-045 (D-026): 3 estrías desde una foto con 3 monedas escalonadas."""
import numpy as np

from nivel3 import estrias, moneda


def test_tres_monedas_tres_estrias():
    errores = []
    for i in range(8):
        mms = tuple(float(v) for v in np.random.default_rng(40 + i).uniform(1.8, 8.0, 3))
        img, verdad = estrias.sintetica(mms, semilla=200 + i)
        r = estrias.medir_foto(img)
        for z in estrias.ZONAS:
            assert r["profundidad_mm"][z] is not None, (i, z, r["avisos"])
            errores.append(abs(r["profundidad_mm"][z] - verdad[z]))
        assert {m["zona"] for m in r["monedas"]} == set(estrias.ZONAS)
    assert np.mean(errores) < 0.2


def test_asigna_por_tamano_no_por_valor():
    # la exterior (más cerca, más grande) es la más gastada aquí: la asignación no depende de los mm
    img, verdad = estrias.sintetica((7.5, 6.0, 2.0), semilla=3)
    r = estrias.medir_foto(img)
    assert abs(r["profundidad_mm"]["exterior"] - 2.0) < 0.3
    assert abs(r["profundidad_mm"]["interior"] - 7.5) < 0.3


def test_falta_una_moneda_avisa(monkeypatch):
    img, _ = estrias.sintetica((5.0, 4.0, 3.0), semilla=9)
    cajas = estrias._candidatos(img)
    monkeypatch.setattr(estrias, "_candidatos", lambda im, maximo=3: cajas[:2])
    r = estrias.medir_foto(img)
    assert sum(v is not None for v in r["profundidad_mm"].values()) == 2
    assert any("2 monedas" in a for a in r["avisos"])
    assert any("sin medida" in a for a in r["avisos"])


def test_sin_monedas():
    r = estrias.medir_foto(np.full((900, 1200, 3), 50, np.uint8))
    assert all(v is None for v in r["profundidad_mm"].values())
    assert moneda.AVISO_SIN_MONEDA in r["avisos"]

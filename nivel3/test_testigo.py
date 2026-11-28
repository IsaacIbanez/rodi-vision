"""Tests de T-040 (D-024): profundidad proporcional con el testigo de desgaste (TWI = 1,6 mm)."""
import numpy as np
import pytest

from nivel3 import testigo as t


def test_mae_sintetico():
    errores = []
    for i in range(15):
        mm = float(np.random.default_rng(900 + i).uniform(1.8, 8.5))
        img, verdad = t.sintetica(mm, semilla=100 + i)
        r = t.medir_foto(img, metodo="clasico")
        assert r["mm"] is not None, i
        errores.append(abs(r["mm"] - verdad))
        assert abs(r["util_mm"] - max(0.0, r["mm"] - 1.6)) < 1e-9
    assert np.mean(errores) < 0.2, np.round(errores, 2)


@pytest.mark.parametrize("ruido,desenfoque", [(12.0, 1.0), (6.0, 2.5)])
def test_robusto_a_ruido_y_desenfoque(ruido, desenfoque):
    img, verdad = t.sintetica(5.0, semilla=7, ruido=ruido, desenfoque=desenfoque)
    r = t.medir_foto(img, metodo="clasico")
    assert r["mm"] is not None and abs(r["mm"] - verdad) < 0.5


def test_a_ras_del_testigo_avisa_ilegal():
    img, _ = t.sintetica(1.75, semilla=3)
    r = t.medir_foto(img, metodo="clasico")
    assert r["mm"] is not None and r["mm"] < 2.0 and r["aviso"] and "ilegal" in r["aviso"]


def test_sin_testigo_no_inventa(monkeypatch):
    monkeypatch.setenv("RODI_N3_SIN_LLM", "1")
    rnd = np.random.default_rng(1)
    img = (rnd.random((900, 1200, 3)) * 30 + 60).astype(np.uint8)
    r = t.medir_foto(img, metodo="clasico")
    assert r["mm"] is None and "testigo" in r["aviso"]


def test_comprobacion_cruzada():
    assert t.comprobar(4.0, 4.6) is None
    aviso = t.comprobar(4.0, 5.6, "la plantilla")
    assert aviso and "1,6 mm" in aviso and "la plantilla" in aviso
    assert t.comprobar(None, 5.0) is None

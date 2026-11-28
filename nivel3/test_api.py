"""Tests del nivel 3: contrato de medir(), combo y calibración.  py -m pytest nivel3 -q"""
import json

import numpy as np
import pytest

from nivel3 import api, evaluar


@pytest.fixture
def foto(tmp_path):
    import cv2
    # banda sintética nítida (rayas) para que el control de calidad no la descarte
    img = np.zeros((600, 800, 3), np.uint8)
    img[:, ::20] = 255
    ruta = tmp_path / "banda.jpg"
    cv2.imwrite(str(ruta), img)
    return str(ruta)


@pytest.fixture
def sin_cal(monkeypatch, tmp_path):
    monkeypatch.setattr(api, "CALIBRACION_JSON", str(tmp_path / "cal.json"))
    return tmp_path / "cal.json"


def _fijo(mm, conf, avisos=()):
    return lambda rutas: {"profundidad_mm": dict(mm), "confianza": conf, "avisos": list(avisos)}


def test_contrato_sin_fotos():
    r = api.medir([], "DI")
    assert r["posicion"] == "DI" and r["origen"] == "auto"
    assert r["profundidad_mm"] == {"interior": None, "centro": None, "exterior": None}
    assert api.AVISO_REPETIR in r["avisos"]


def test_metodo_que_explota_no_propaga(foto, sin_cal, monkeypatch):
    def boom(rutas):
        raise RuntimeError("x")
    monkeypatch.setitem(api.METODOS, "boom", boom)
    r = api.medir([foto], "TD", metodo="boom")
    assert all(v is None for v in r["profundidad_mm"].values())


def test_redondeo_1_decimal(foto, sin_cal, monkeypatch):
    monkeypatch.setitem(api.METODOS, "f", _fijo({"interior": 4.26, "centro": 4.24, "exterior": None}, 0.7))
    r = api.medir([foto], metodo="f")
    assert r["profundidad_mm"] == {"interior": 4.3, "centro": 4.2, "exterior": None}


def test_combo_media_ponderada(foto, sin_cal, monkeypatch):
    monkeypatch.setitem(api.METODOS, "a", _fijo({z: 4.0 for z in api.ZONAS}, 0.6))
    monkeypatch.setitem(api.METODOS, "b", _fijo({"interior": 5.0, "centro": 5.0, "exterior": None}, 0.2))
    monkeypatch.setenv("RODI_N3_COMBO", "a,b")
    r = api.medir([foto], metodo="combo")
    assert r["profundidad_mm"] == {"interior": 4.2, "centro": 4.2, "exterior": 4.0}
    assert 0 < r["confianza"] <= 1


def test_combo_avisa_si_discrepan(foto, sin_cal, monkeypatch):
    monkeypatch.setitem(api.METODOS, "a", _fijo({z: 2.0 for z in api.ZONAS}, 0.5))
    monkeypatch.setitem(api.METODOS, "b", _fijo({z: 6.0 for z in api.ZONAS}, 0.5))
    monkeypatch.setenv("RODI_N3_COMBO", "a,b")
    r = api.medir([foto], metodo="combo")
    assert any("discrepan" in a for a in r["avisos"])


def test_calibracion_se_aplica(foto, sin_cal, monkeypatch):
    monkeypatch.setitem(api.METODOS, "f", _fijo({z: 4.0 for z in api.ZONAS}, 0.7))
    sin_cal.write_text(json.dumps({"f": {"a": 1.0, "b": 0.5}}), encoding="utf-8")
    assert api.medir([foto], metodo="f")["profundidad_mm"]["centro"] == 4.5
    assert api.medir([foto], metodo="f", calibrar=False)["profundidad_mm"]["centro"] == 4.0


def test_ajustar_y_loo():
    assert evaluar.ajustar([(5, 6), (4, 5)]) == {"a": 1.0, "b": 1.0}  # pocos pares: solo sesgo
    trios = [(f"N{i}", p, 0.9 * p + 0.5) for i, p in enumerate([2, 3, 4, 5, 6, 7, 8])]
    c = evaluar.ajustar([(p, r) for _, p, r in trios])
    assert c == {"a": 0.9, "b": 0.5}
    assert max(abs(e) for e in evaluar.loo_por_neumatico(trios)) < 1e-6


def test_evaluar_csv_extremo_a_extremo(foto, sin_cal, monkeypatch, tmp_path, capsys):
    monkeypatch.setitem(api.METODOS, "f", _fijo({z: 4.0 for z in api.ZONAS}, 0.7))
    monkeypatch.setitem(evaluar.METODOS, "f", api.METODOS["f"])
    csv = tmp_path / "medidas.csv"
    csv.write_text("neumatico_id,foto,variante,zona,mm_real,punto_medida,notas\n"
                   f"N01,{foto},moneda,centro,4.6,1,\nN01,{foto},moneda,centro,4.4,2,\n", encoding="utf-8")
    assert evaluar.main(["--csv", str(csv), "--metodo", "base"]) == 0
    assert "0.50" in capsys.readouterr().out  # base 5.0 vs verdad 4.5

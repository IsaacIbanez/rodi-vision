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


def test_api_una_foto_tres_monedas(tmp_path, monkeypatch):
    import cv2
    from nivel3 import anotar, api
    monkeypatch.setenv("RODI_N3_SIN_LLM", "1")
    monkeypatch.setattr(api, "CALIBRACION_JSON", str(tmp_path / "cal.json"))
    monkeypatch.setattr(anotar, "DIR", tmp_path / "anotadas")
    img, verdad = estrias.sintetica((6.4, 4.6, 2.4), semilla=12)
    ruta = tmp_path / "rueda.jpg"
    cv2.imwrite(str(ruta), img)
    r = api.medir([str(ruta)], "TI", metodo="auto")  # coin path only on request (D-030)
    assert r["metodo_usado"] == "3_monedas"
    for z in estrias.ZONAS:
        assert abs(r["profundidad_mm"][z] - verdad[z]) <= 0.3
    assert "exterior" in r["explicacion"] and (tmp_path / "anotadas" / r["anotada"].split("/", 1)[1]).is_file()


def test_api_tope_de_plausibilidad(tmp_path, monkeypatch):
    from nivel3 import api
    monkeypatch.setattr(api, "CALIBRACION_JSON", str(tmp_path / "cal.json"))
    monkeypatch.setitem(api.METODOS, "f", lambda rutas: {"profundidad_mm": {"interior": 11.8, "centro": 5.0,
                                                                            "exterior": 5.1}, "confianza": 0.9, "avisos": []})
    import cv2
    ruta = tmp_path / "x.jpg"
    cv2.imwrite(str(ruta), np.tile(np.arange(800, dtype=np.uint8) % 255, (600, 1))[..., None].repeat(3, 2))
    r = api.medir([str(ruta)], metodo="f")
    assert r["profundidad_mm"]["interior"] is None and r["profundidad_mm"]["centro"] == 5.0
    assert any("no es creíble" in a for a in r["avisos"])

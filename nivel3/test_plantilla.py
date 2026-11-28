"""Tests de T-026: profundidad con la plantilla (2 ArUco + moneda de pie en la ranura)."""
import numpy as np
import pytest

from nivel3 import plantilla_medir as pm


def test_mae_sintetico_menor_de_0_2_mm():
    errores = []
    for i in range(12):
        mm = float(np.random.default_rng(2000 + i).uniform(1.5, 8.5))
        img, verdad = pm.sintetica(mm, semilla=50 + i)
        r = pm.medir_foto(img)
        assert r is not None and r["mm"] is not None, (i, r and r.get("aviso"))
        errores.append(abs(r["mm"] - verdad))
    assert np.mean(errores) < 0.2, np.round(errores, 2)


def test_focal_y_pose_desde_los_aruco():
    img, _ = pm.sintetica(4.0, semilla=3)
    r = pm.medir_foto(img)
    assert abs(r["K"][0, 0] / (1.1 * img.shape[1]) - 1) < 0.05  # focal real del banco: 1,1 × ancho
    assert r["error_px"] < 1.0 and set(r["arucos"]) == {0, 1}


def test_grosor_de_carton_se_resta():
    img, verdad = pm.sintetica(5.0, semilla=8, grosor_mm=2.0)  # tarjeta pegada a cartón de 2 mm
    sin, con = pm.medir_foto(img, grosor_mm=0.0), pm.medir_foto(img, grosor_mm=2.0)
    assert abs(con["mm"] - verdad) < 0.3
    assert abs(sin["mm"] - con["mm"] - 2.0) < 0.05


def test_sin_aruco_devuelve_none():
    rnd = np.random.default_rng(0)
    img = (rnd.random((900, 1200, 3)) * 80).astype(np.uint8)
    assert pm.medir_foto(img) is None


def test_foto_muy_desde_arriba_avisa():
    img, _ = pm.sintetica(4.0, semilla=4, elevacion=88, distancia=500)
    r = pm.medir_foto(img)
    assert r is not None
    assert r["mm"] is None or (r.get("aviso") and "arriba" in r["aviso"].lower())


def test_medir_tres_zonas_y_sin_plantilla():
    import cv2
    rutas = []
    import tempfile, os
    d = tempfile.mkdtemp()
    for i, mm in enumerate((6.0, 4.0, 2.5)):  # D-023: una foto por estría (interior, centro, exterior)
        img, _ = pm.sintetica(mm, semilla=30 + i)
        ruta = os.path.join(d, f"z{i}.jpg")
        cv2.imwrite(ruta, img, [cv2.IMWRITE_JPEG_QUALITY, 95])
        rutas.append(ruta)
    r = pm.medir(rutas)
    p = r["profundidad_mm"]
    assert p["exterior"] < p["centro"] < p["interior"] and r["confianza"] > 0.5
    assert abs(p["interior"] - 6.0) < 0.3 and abs(p["exterior"] - 2.5) < 0.3
    vacio = os.path.join(d, "x.jpg")
    cv2.imwrite(vacio, np.full((600, 800, 3), 40, np.uint8))
    r = pm.medir([vacio])
    assert all(v is None for v in r["profundidad_mm"].values()) and any("ArUco" in a for a in r["avisos"])


def test_api_auto_usa_la_plantilla_y_cae_a_la_moneda(tmp_path, monkeypatch):
    import cv2
    from nivel3 import anotar, api, sintetico
    monkeypatch.setenv("RODI_N3_SIN_LLM", "1")
    monkeypatch.setattr(api, "CALIBRACION_JSON", str(tmp_path / "cal.json"))
    monkeypatch.setattr(anotar, "DIR", tmp_path / "anotadas")
    con = tmp_path / "plantilla.jpg"
    img, verdad = pm.sintetica(3.3, semilla=21)
    cv2.imwrite(str(con), img, [cv2.IMWRITE_JPEG_QUALITY, 95])
    r = api.medir([str(con)], "DI", metodo="auto")  # coin/template path only on request (D-030)
    assert r["metodo_usado"] == "plantilla"
    # D-026: 1 foto con 1 sola moneda → exterior; las otras dos piden las 3 monedas (no se repite el valor)
    p = r["profundidad_mm"]
    assert abs(p["exterior"] - verdad) <= 0.3 and p["interior"] is None and p["centro"] is None
    assert "ArUco" in r["explicacion"] and (tmp_path / "anotadas" / r["anotada"].split("/", 1)[1]).is_file()
    sin = tmp_path / "moneda.jpg"
    cv2.imwrite(str(sin), sintetico.generar(5.0, "limpia", semilla=1))
    r = api.medir([str(sin)], "TD", metodo="auto")
    assert r["metodo_usado"] == "moneda" and abs(r["profundidad_mm"]["exterior"] - 5.0) <= 0.3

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
    monkeypatch.setitem(api.METODOS, "f", _fijo({"interior": 4.26, "centro": 4.24, "exterior": 4.26}, 0.7))
    r = api.medir([foto], metodo="f")
    assert r["profundidad_mm"] == {"interior": 4.3, "centro": 4.2, "exterior": 4.3}


def test_combo_media_ponderada(foto, sin_cal, monkeypatch):
    monkeypatch.setitem(api.METODOS, "a", _fijo({z: 4.0 for z in api.ZONAS}, 0.6))
    monkeypatch.setitem(api.METODOS, "b", _fijo({"interior": 5.0, "centro": 5.0, "exterior": 5.0}, 0.2))
    monkeypatch.setenv("RODI_N3_COMBO", "a,b")
    r = api.medir([foto], metodo="combo")
    assert r["profundidad_mm"] == {"interior": 4.2, "centro": 4.2, "exterior": 4.2}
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
    assert api.medir([foto], metodo="f")["profundidad_mm"]["exterior"] == 4.5
    assert api.medir([foto], metodo="f", calibrar=False)["profundidad_mm"]["exterior"] == 4.0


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
                   f"N01,{foto},moneda,exterior,4.6,1,\nN01,{foto},moneda,exterior,4.4,2,\n", encoding="utf-8")
    assert evaluar.main(["--csv", str(csv), "--metodo", "base"]) == 0
    assert "0.50" in capsys.readouterr().out  # base 5.0 vs verdad 4.5


def test_ingesta_exif_y_acentos(tmp_path, monkeypatch):
    from PIL import Image
    from nivel3 import imagen
    monkeypatch.setattr(imagen, "CACHE", tmp_path / "cache")
    d = tmp_path / "neumático 1"
    d.mkdir()
    ruta = d / "foto.jpg"
    im = Image.new("RGB", (400, 200), "white")
    exif = im.getexif()
    exif[0x0112] = 6  # móvil en vertical: hay que girar 90°
    im.save(ruta, exif=exif)
    util, aviso = imagen.normalizar(ruta)
    assert aviso is None and util.isascii()
    assert Image.open(util).size == (200, 400)
    heic = tmp_path / "x.heic"
    heic.write_bytes(b"no")
    util, aviso = imagen.normalizar(heic)
    assert util is None and (aviso is None or "HEIC" in aviso)


def test_csv_excel_espanol(foto, sin_cal, tmp_path, capsys):
    import shutil
    (tmp_path / "n01").mkdir()
    shutil.copy(foto, tmp_path / "n01" / "IMG_001.JPG")
    csv = tmp_path / "medidas.csv"
    csv.write_text("Neumatico_ID;Foto;Variante;Zona;mm_real;punto_medida;notas\n"
                   "N01;img_001;moneda;int;4,5;1;\nN01;img_001;moneda;C;4,5;1;\n", encoding="utf-8-sig")
    lecturas, fotos = evaluar.cargar(csv)
    assert set(lecturas) == {("N01", "interior"), ("N01", "centro")}
    (ruta, (nid, var, zs)), = fotos.items()
    assert ruta.endswith("IMG_001.JPG") and zs == {"interior", "centro"}


@pytest.mark.parametrize("deg", ["limpia", "desenfoque", "sombra", "torcida", "oscura", "ruido", "reflejo", "lejos",
                                 "perspectiva", "perspectiva_torcida"])
def test_moneda_sintetica_robusta(deg):
    """Banco sintético (nivel3/sintetico.py): error ≤ 0,5 mm con cada degradación."""
    import cv2
    from nivel3 import moneda, sintetico
    for i, mm in enumerate((1.8, 4.4, 7.6)):
        img = sintetico.generar(mm, deg, semilla=100 + i)
        escala = moneda.LADO_TRABAJO / max(img.shape[:2])
        img = cv2.resize(img, None, fx=escala, fy=escala, interpolation=cv2.INTER_AREA)
        medido, _, _ = moneda.evaluar_geometria(moneda.detectar(img))
        assert medido is not None and abs(medido - mm) <= 0.5, (deg, mm, medido)


def test_auto_explica_y_anota(tmp_path, sin_cal, monkeypatch):
    """D-023: una foto por estría → interior, centro, exterior; la más gastada en la explicación."""
    import cv2
    from nivel3 import anotar, sintetico
    monkeypatch.setattr(anotar, "DIR", tmp_path / "anotadas")
    rutas = []
    for z, mm in (("i", 6.0), ("c", 4.0), ("e", 2.2)):
        ruta = tmp_path / f"{z}.jpg"
        cv2.imwrite(str(ruta), sintetico.generar(mm, "limpia", semilla=7))
        rutas.append(str(ruta))
    r = api.medir(rutas, "TI", metodo="auto")
    p = r["profundidad_mm"]
    assert p["exterior"] < p["centro"] < p["interior"]
    assert abs(p["interior"] - 6.0) <= 0.3 and abs(p["exterior"] - 2.2) <= 0.3
    assert "exterior" in r["explicacion"] and "mecánico" in r["explicacion"]
    assert (tmp_path / "anotadas" / r["anotada"].split("/", 1)[1]).is_file()


def test_estria_sin_medida_pide_repetir(tmp_path, sin_cal, monkeypatch):
    """D-023: si una estría concreta no se mide, null + 'repite su foto' (no 'revisión del mecánico')."""
    import cv2
    from nivel3 import anotar, sintetico
    monkeypatch.setenv("RODI_N3_SIN_LLM", "1")
    monkeypatch.setattr(anotar, "DIR", tmp_path / "anotadas")
    rutas = []
    for z, img in (("i", sintetico.generar(5.0, "limpia", semilla=3)),
                   ("c", np.full((900, 1200, 3), 60, np.uint8)),          # sin moneda
                   ("e", sintetico.generar(4.0, "limpia", semilla=4))):
        ruta = tmp_path / f"{z}.jpg"
        cv2.imwrite(str(ruta), img)
        rutas.append(str(ruta))
    r = api.medir(rutas, "DD", metodo="auto")
    p = r["profundidad_mm"]
    assert p["centro"] is None and p["interior"] is not None and p["exterior"] is not None
    assert any("centro" in a and "repite" in a for a in r["avisos"])


def test_auto_sin_moneda_ni_llm(foto, sin_cal, monkeypatch):
    monkeypatch.setenv("RODI_N3_SIN_LLM", "1")
    r = api.medir([foto], "DD", metodo="auto")
    assert all(v is None for v in r["profundidad_mm"].values())
    assert any("moneda" in a for a in r["avisos"]) and r["confianza"] == 0.0


def test_lone_wear_indicator_photo_is_the_measurement(tmp_path):
    """T-072 / D-030: the app sends the TWI photo as the only image and as `testigo` → TWI depth, no coins."""
    import cv2
    from core.esquemas import validar
    from nivel3 import testigo as tw
    from nivel3.api import medir
    img = tw.sintetica(4.2, semilla=3)
    img = img[0] if isinstance(img, tuple) else img
    ruta = str(tmp_path / "twi.jpg")
    cv2.imwrite(ruta, img)
    copia = str(tmp_path / "twi_copy.jpg")
    cv2.imwrite(copia, img)
    r = medir([ruta], "DI", testigo=copia)
    assert r["metodo_usado"] == "testigo"
    assert abs(r["profundidad_mm"]["centro"] - 4.2) < 0.6          # default groove: centre
    assert r["profundidad_mm"]["interior"] is None and r["profundidad_mm"]["exterior"] is None
    assert not any("moneda" in a.lower() for a in r["avisos"])
    assert validar(3, r)[1] == []
    r = medir([ruta], "DI", testigo=copia, testigo_estria="exterior")
    assert r["profundidad_mm"]["exterior"] is not None and r["profundidad_mm"]["centro"] is None


def test_lone_unreadable_photo_does_not_talk_about_coins(tmp_path):
    import numpy as np, cv2
    from nivel3.api import medir
    ruta = str(tmp_path / "negra.jpg")
    cv2.imwrite(ruta, np.zeros((480, 640, 3), np.uint8))
    r = medir([ruta], "DI", testigo=ruta)
    assert r["metodo_usado"] == "testigo" and r["profundidad_mm"]["centro"] is None
    assert r["avisos"] and not any("moneda" in a.lower() for a in r["avisos"])

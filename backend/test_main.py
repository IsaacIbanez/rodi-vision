"""Tests del backend: los 5 endpoints responden (reales o simulados) y cumplen contrato."""
from fastapi.testclient import TestClient

from backend.main import app

c = TestClient(app)
IMG = ("f.jpg", b"\xff\xd8\xff\xe0falsa", "image/jpeg")


def _ok(r):
    assert r.status_code in (200, 500), r.text
    d = r.json()
    if r.status_code == 200:
        assert "avisos_contrato" not in d or d.get("_simulado") is None, d
    else:
        assert "error" in d
    return d


def test_salud():
    d = c.get("/api/salud").json()
    assert d["ok"] and set(d["niveles"]) == {"n1", "n2", "n3", "n4", "n5"}


def test_n1():
    _ok(c.post("/api/n1", json={"texto": "205/55 R16 91V"}))
    assert c.post("/api/n1", json={}).status_code == 400


def test_n2():
    # motor=local: OCR en CPU, sin llamar a Gemini (rápido y sin gastar cuota).
    _ok(c.post("/api/n2", files={"imagen": IMG}, data={"motor": "local"}))
    assert c.post("/api/n2", files={"imagen": IMG}, data={"motor": "xx"}).status_code == 400


def test_n3():
    _ok(c.post("/api/n3", files=[("imagenes[]", IMG), ("imagenes[]", IMG)], data={"posicion": "di"}))
    _ok(c.post("/api/n3", files=[("imagenes", IMG)]))
    assert c.post("/api/n3", files=[("imagenes[]", IMG)], data={"posicion": "XX"}).status_code == 400
    assert c.post("/api/n3", data={"posicion": "DI"}).status_code == 400


def test_n4():
    _ok(c.post("/api/n4", json={"neumaticos": {}}))


def test_n5():
    _ok(c.post("/api/n5", files={"video": ("v.mp4", b"\x00\x00\x00 ftyp", "video/mp4")}))


# ---------------------------------------------------------------- D-017: paralelo y trabajos
import threading  # noqa: E402
import time  # noqa: E402
from concurrent.futures import ThreadPoolExecutor  # noqa: E402

import backend.main as bm  # noqa: E402


def _nivel_lento(segundos=0.5):
    def medir(rutas, posicion=None):
        time.sleep(segundos)
        return {"posicion": posicion, "profundidad_mm": {"interior": 4.0, "centro": 4.0, "exterior": 4.0},
                "confianza": 0.8, "origen": "auto", "avisos": [], "_hilo": threading.current_thread().name}
    return medir


def _esperar(ident, limite=10):
    t0 = time.time()
    while time.time() - t0 < limite:
        d = c.get(f"/api/trabajo/{ident}").json()
        if d["estado"] != "pendiente":
            return d
        time.sleep(0.05)
    raise AssertionError("el trabajo no acaba")


def test_trabajos_asincronos_en_paralelo(monkeypatch):
    monkeypatch.setattr(bm, "_funcion", lambda nivel: _nivel_lento(0.5))
    t0 = time.time()
    ids = []
    for _ in range(4):
        r = c.post("/api/n3", files=[("imagenes[]", IMG)], data={"posicion": "DI", "asincrono": "1"})
        assert r.status_code == 202 and r.json()["estado"] == "pendiente"
        ids.append(r.json()["id"])
    assert time.time() - t0 < 0.4  # responde al momento, sin esperar al cálculo
    hechos = [_esperar(i) for i in ids]
    assert all(h["estado"] == "hecho" and h["resultado"]["profundidad_mm"]["centro"] == 4.0 for h in hechos)
    assert time.time() - t0 < 1.5  # 4 × 0,5 s en serie serían 2 s
    assert len({h["resultado"]["_hilo"] for h in hechos}) > 1


def test_trabajo_borra_las_subidas_y_404(monkeypatch):
    monkeypatch.setattr(bm, "_funcion", lambda nivel: _nivel_lento(0.0))
    antes = set(bm.DIR_SUBIDAS.iterdir()) if bm.DIR_SUBIDAS.exists() else set()
    r = c.post("/api/n3", files=[("imagenes[]", IMG)], data={"asincrono": "true"})
    assert _esperar(r.json()["id"])["estado"] == "hecho"
    time.sleep(0.05)
    assert set(bm.DIR_SUBIDAS.iterdir()) - antes == set()  # carpeta temporal borrada al acabar
    assert c.get("/api/trabajo/noexiste").status_code == 404


def test_trabajo_con_error(monkeypatch):
    def roto(rutas, posicion=None):
        raise RuntimeError("foto rara")
    monkeypatch.setattr(bm, "_funcion", lambda nivel: roto)
    r = c.post("/api/n3", files=[("imagenes[]", IMG)], data={"asincrono": "1"})
    d = _esperar(r.json()["id"])
    assert d["estado"] == "error" and d["codigo"] == 500 and "foto rara" in d["resultado"]["error"]


def test_peticiones_sincronas_simultaneas_no_se_bloquean(monkeypatch):
    monkeypatch.setattr(bm, "_funcion", lambda nivel: _nivel_lento(0.5))
    t0 = time.time()
    with ThreadPoolExecutor(4) as ex:
        rs = list(ex.map(lambda _: c.post("/api/n3", files=[("imagenes[]", IMG)]), range(4)))
    assert all(r.status_code == 200 for r in rs)
    assert time.time() - t0 < 1.5


# ---------------------------------------------------------------- D-024/D-025: foto del testigo
def _jpg(img):
    import cv2
    ok, buf = cv2.imencode(".jpg", img)
    return buf.tobytes()


def test_n3_con_testigo(monkeypatch):
    monkeypatch.setenv("RODI_N3_SIN_LLM", "1")
    from nivel3 import sintetico, testigo
    moneda = _jpg(sintetico.generar(4.0, "limpia", semilla=2))
    twi, verdad = testigo.sintetica(4.2, semilla=5)
    r = c.post("/api/n3", files=[("imagenes[]", ("m.jpg", moneda, "image/jpeg")),
                                 ("testigo", ("t.jpg", _jpg(twi), "image/jpeg"))],
               data={"posicion": "DI", "testigo_estria": "centro"})
    d = _ok(r)
    assert abs(d["testigo_mm"] - verdad) <= 0.3 and abs(d["dibujo_util_mm"] - (verdad - 1.6)) <= 0.3
    assert not any("no coinciden" in a for a in d["avisos"])  # 4,0 frente a 4,2: coinciden

    twi2, _ = testigo.sintetica(6.5, semilla=6)  # discrepa > 1 mm de la moneda (4,0)
    d = _ok(c.post("/api/n3", files=[("imagenes[]", ("m.jpg", moneda, "image/jpeg")),
                                     ("testigo", ("t.jpg", _jpg(twi2), "image/jpeg"))]))
    assert any("no coinciden" in a for a in d["avisos"])


def test_n3_foto_suelta_es_testigo():
    # D-030 / T-079: no coins; a plain photo IS the wear-indicator (TWI) measurement. An unreadable photo
    # gives null depths and a clear warning, never a 500.
    d = _ok(c.post("/api/n3", files=[("imagenes[]", IMG)]))
    assert d.get("metodo_usado") == "testigo"
    assert all(v is None for v in d["profundidad_mm"].values()) and d["avisos"]
    assert c.post("/api/n3", files=[("imagenes[]", IMG)], data={"testigo_estria": "xx"}).status_code == 400


def test_n3_tof_capturas_xr():
    # T-064: the ToF depth JSON from escaneo.html is the main N3 method; photos become optional.
    import json
    from nivel3.profundidad_xr import synthetic_capture
    caps = {"capturas": [synthetic_capture((6.0, 4.5, 3.0), seed=s) for s in range(4)]}
    xr = ("escaneo.json", json.dumps(caps).encode(), "application/json")
    d = _ok(c.post("/api/n3", files=[("capturas_xr", xr)], data={"posicion": "DI"}))
    assert d.get("metodo_usado") == "tof" and d["posicion"] == "DI"
    assert set(d["profundidad_mm"]) == {"interior", "centro", "exterior"}
    assert any(v is not None for v in d["profundidad_mm"].values())


def test_n3_tof_json_roto_y_sin_nada():
    bad = ("escaneo.json", b"{no es json", "application/json")
    assert c.post("/api/n3", files=[("capturas_xr", bad)]).status_code == 400
    assert c.post("/api/n3", data={"posicion": "DI"}).status_code in (400, 422)



# ---------------------------------------------------------------- T-084: phone resting on the tread
def test_n3_wear_indicator_resting_flag(monkeypatch):
    """`apoyado=1` reaches nivel3.testigo.medir_foto(..., apoyado=True); without it, False. Both measure."""
    monkeypatch.setenv("RODI_N3_SIN_LLM", "1")
    import nivel3.testigo as tw
    vistos = []
    original = tw.medir_foto

    def espia(ruta, metodo="auto", apoyado=False):
        vistos.append(apoyado)
        return original(ruta, metodo=metodo, apoyado=apoyado)

    monkeypatch.setattr(tw, "medir_foto", espia)
    img, verdad = tw.sintetica(4.6, semilla=31, apoyado=True)
    foto = ("twi.jpg", _jpg(img), "image/jpeg")
    for flag, esperado in (({"apoyado": "1"}, True), ({}, False)):
        d = _ok(c.post("/api/n3", files=[("imagenes[]", foto)], data={"posicion": "DI", "testigo_estria": "centro", **flag}))
        assert d["metodo_usado"] == "testigo" and abs(d["profundidad_mm"]["centro"] - verdad) < 0.4
        assert vistos[-1] is esperado

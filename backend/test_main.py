"""Backend tests: the 5 endpoints answer (real or simulated) and keep the contract."""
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


def test_health():
    d = c.get("/api/salud").json()
    assert d["ok"] and set(d["niveles"]) == {"n1", "n2", "n3", "n4", "n5"}


def test_n1():
    _ok(c.post("/api/n1", json={"texto": "205/55 R16 91V"}))
    assert c.post("/api/n1", json={}).status_code == 400


def test_n2():
    # motor=local: CPU OCR, no Gemini call (fast and no quota used).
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


# ---------------------------------------------------------------- D-017: parallel work and jobs
import threading  # noqa: E402
import time  # noqa: E402
from concurrent.futures import ThreadPoolExecutor  # noqa: E402

import backend.main as bm  # noqa: E402


def _slow_level(seconds=0.5):
    def medir(rutas, posicion=None):
        time.sleep(seconds)
        return {"posicion": posicion, "profundidad_mm": {"interior": 4.0, "centro": 4.0, "exterior": 4.0},
                "confianza": 0.8, "origen": "auto", "avisos": [], "_hilo": threading.current_thread().name}
    return medir


def _wait(job_id, limit=10):
    t0 = time.time()
    while time.time() - t0 < limit:
        d = c.get(f"/api/trabajo/{job_id}").json()
        if d["estado"] != "pendiente":
            return d
        time.sleep(0.05)
    raise AssertionError("the job never finishes")


def test_async_jobs_run_in_parallel(monkeypatch):
    # The web layer runs jobs in parallel; the image levels are serialised by _HEAVY (T-144), so open it here.
    monkeypatch.setattr(bm, "_HEAVY", threading.BoundedSemaphore(4))
    monkeypatch.setattr(bm, "_level_fn", lambda level: _slow_level(0.5))
    t0 = time.time()
    ids = []
    for _ in range(4):
        r = c.post("/api/n3", files=[("imagenes[]", IMG)], data={"posicion": "DI", "asincrono": "1"})
        assert r.status_code == 202 and r.json()["estado"] == "pendiente"
        ids.append(r.json()["id"])
    assert time.time() - t0 < 0.4  # answers at once, without waiting for the computation
    done = [_wait(i) for i in ids]
    assert all(h["estado"] == "hecho" and h["resultado"]["profundidad_mm"]["centro"] == 4.0 for h in done)
    assert time.time() - t0 < 1.5  # 4 × 0.5 s in series would be 2 s
    assert len({h["resultado"]["_hilo"] for h in done}) > 1


def test_job_deletes_uploads_and_404(monkeypatch):
    monkeypatch.setattr(bm, "_level_fn", lambda level: _slow_level(0.0))
    before = set(bm.UPLOAD_DIR.iterdir()) if bm.UPLOAD_DIR.exists() else set()
    r = c.post("/api/n3", files=[("imagenes[]", IMG)], data={"asincrono": "true"})
    assert _wait(r.json()["id"])["estado"] == "hecho"
    time.sleep(0.05)
    assert set(bm.UPLOAD_DIR.iterdir()) - before == set()  # temporary folder deleted when the job ends
    assert c.get("/api/trabajo/noexiste").status_code == 404


def test_job_with_error(monkeypatch):
    def broken(rutas, posicion=None):
        raise RuntimeError("weird photo")
    monkeypatch.setattr(bm, "_level_fn", lambda level: broken)
    r = c.post("/api/n3", files=[("imagenes[]", IMG)], data={"asincrono": "1"})
    d = _wait(r.json()["id"])
    assert d["estado"] == "error" and d["codigo"] == 500 and "weird photo" in d["resultado"]["error"]


def test_simultaneous_sync_requests_do_not_block(monkeypatch):
    monkeypatch.setattr(bm, "_HEAVY", threading.BoundedSemaphore(4))
    monkeypatch.setattr(bm, "_level_fn", lambda level: _slow_level(0.5))
    t0 = time.time()
    with ThreadPoolExecutor(4) as ex:
        rs = list(ex.map(lambda _: c.post("/api/n3", files=[("imagenes[]", IMG)]), range(4)))
    assert all(r.status_code == 200 for r in rs)
    assert time.time() - t0 < 1.5


# ---------------------------------------------------------------- D-024/D-025: wear-indicator photo
def _jpg(img):
    import cv2
    ok, buf = cv2.imencode(".jpg", img)
    return buf.tobytes()


def test_n3_with_wear_indicator(monkeypatch):
    monkeypatch.setenv("RODI_N3_SIN_LLM", "1")
    from nivel3 import sintetico, testigo
    coin = _jpg(sintetico.generar(4.0, "limpia", semilla=2))
    twi, truth = testigo.sintetica(4.2, semilla=5)
    r = c.post("/api/n3", files=[("imagenes[]", ("m.jpg", coin, "image/jpeg")),
                                 ("testigo", ("t.jpg", _jpg(twi), "image/jpeg"))],
               data={"posicion": "DI", "testigo_estria": "centro"})
    d = _ok(r)
    assert abs(d["testigo_mm"] - truth) <= 0.3 and abs(d["dibujo_util_mm"] - (truth - 1.6)) <= 0.3
    assert not any("no coinciden" in a for a in d["avisos"])  # 4.0 vs 4.2: they agree

    twi2, _ = testigo.sintetica(6.5, semilla=6)  # > 1 mm away from the coin (4.0)
    d = _ok(c.post("/api/n3", files=[("imagenes[]", ("m.jpg", coin, "image/jpeg")),
                                     ("testigo", ("t.jpg", _jpg(twi2), "image/jpeg"))]))
    assert any("no coinciden" in a for a in d["avisos"])


def test_n3_lone_photo_is_wear_indicator():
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


def test_n3_tof_broken_json_and_nothing_sent():
    bad = ("escaneo.json", b"{no es json", "application/json")
    assert c.post("/api/n3", files=[("capturas_xr", bad)]).status_code == 400
    assert c.post("/api/n3", data={"posicion": "DI"}).status_code in (400, 422)


# ---------------------------------------------------------------- T-084: phone resting on the tread
def test_n3_wear_indicator_resting_flag(monkeypatch):
    """`apoyado=1` reaches nivel3.testigo.medir_foto(..., apoyado=True); without it, False. Both measure."""
    monkeypatch.setenv("RODI_N3_SIN_LLM", "1")
    import nivel3.testigo as tw
    seen = []
    original = tw.medir_foto

    def spy(ruta, metodo="auto", apoyado=False):
        seen.append(apoyado)
        return original(ruta, metodo=metodo, apoyado=apoyado)

    monkeypatch.setattr(tw, "medir_foto", spy)
    img, truth = tw.sintetica(4.6, semilla=31, apoyado=True)
    photo = ("twi.jpg", _jpg(img), "image/jpeg")
    for flag, expected in (({"apoyado": "1"}, True), ({}, False)):
        d = _ok(c.post("/api/n3", files=[("imagenes[]", photo)], data={"posicion": "DI", "testigo_estria": "centro", **flag}))
        assert d["metodo_usado"] == "testigo" and abs(d["profundidad_mm"]["centro"] - truth) < 0.4
        assert seen[-1] is expected


def _xyz_bytes(depths=(6.0, 4.5, 3.0)):
    import io
    import numpy as np
    from nivel3.profundidad_xr import synthetic_cloud
    buf = io.StringIO()
    np.savetxt(buf, synthetic_cloud(depths, seed=1, n=60_000), fmt="%.6f")
    return buf.getvalue().encode()


def test_n3_truedepth_scan():
    # T-099 / D-035: a Face ID (TrueDepth) scan file is the main N3 method; photos become optional.
    d = _ok(c.post("/api/n3", files=[("escaneo", ("rueda.xyz", _xyz_bytes(), "text/plain"))],
                   data={"posicion": "DD"}))
    assert d["posicion"] == "DD" and d.get("metodo_usado") == "truedepth"
    got = d["profundidad_mm"]
    assert all(got[z] is not None for z in ("interior", "centro", "exterior")), d
    assert abs(got["interior"] - 6.0) < 1.0 and abs(got["exterior"] - 3.0) < 1.0, got


def test_n3_truedepth_scan_broken_and_async():
    bad = ("rueda.ply", b"ply\nformat nonsense", "application/octet-stream")
    d = _ok(c.post("/api/n3", files=[("escaneo", bad)]))
    assert all(v is None for v in d["profundidad_mm"].values()) and d["avisos"]
    r = c.post("/api/n3", files=[("escaneo", ("r.xyz", _xyz_bytes(), "text/plain"))], data={"asincrono": "1"})
    assert r.status_code == 202 and r.json()["id"]


# ---------------------------------------------------------------- T-144: endurance / parallel safety
def test_heavy_levels_run_one_at_a_time_and_do_not_mix_inputs(monkeypatch):
    """Default RODI_PESADOS=1: N2/N3 calls never overlap (bounded peak RAM) and each answer is for its own file."""
    state = {"now": 0, "max": 0}
    lock = threading.Lock()

    def level(rutas, posicion=None, **kw):
        with lock:
            state["now"] += 1
            state["max"] = max(state["max"], state["now"])
        time.sleep(0.1)
        tag = open(rutas[0], "rb").read()[-1]  # last byte = which request this file came from
        with lock:
            state["now"] -= 1
        return {"posicion": posicion, "profundidad_mm": {"interior": None, "centro": float(tag), "exterior": None},
                "confianza": 0.8, "origen": "auto", "avisos": []}
    monkeypatch.setattr(bm, "_HEAVY", threading.BoundedSemaphore(1))
    monkeypatch.setattr(bm, "_level_fn", lambda lv: level)
    with ThreadPoolExecutor(4) as ex:
        rs = list(ex.map(lambda k: c.post("/api/n3", files=[("imagenes[]", ("f.jpg", b"\xff\xd8x" + bytes([k]), "image/jpeg"))]),
                         range(1, 5)))
    assert [r.json()["profundidad_mm"]["centro"] for r in rs] == [1.0, 2.0, 3.0, 4.0]
    assert state["max"] == 1


def test_upload_cap_is_checked_while_streaming(monkeypatch):
    monkeypatch.setattr(bm, "MAX_MB", 1)
    before = set(bm.UPLOAD_DIR.iterdir()) if bm.UPLOAD_DIR.exists() else set()
    r = c.post("/api/n5", files={"video": ("v.mp4", b"\0" * (3 * 1024 * 1024), "video/mp4")})
    assert r.status_code == 413
    assert set(bm.UPLOAD_DIR.iterdir()) - before == set()  # nothing left behind


def test_diagnostico():
    d = c.get("/api/diagnostico").json()
    assert set(d) >= {"memoria", "trabajos", "hilos", "carpetas"}
    assert d["trabajos"]["max"] == bm.MAX_JOBS
    assert set(d["carpetas"]) == {"subidas", "frames_n5", "imagenes_n3", "n3_normalizadas"}


# --- T-156: /api/n5 adds the 3D car with pins (nivel5.modelo3d), no LLM ---
def _fake_n5(monkeypatch, tmp_path):
    import backend.main as main
    fake = lambda path, *a, **k: {"danos": [{"id": 1, "pieza": "puerta_delantera_izquierda", "lado": "izquierda",  # noqa: E731
                                            "tipo": "rayon", "gravedad": "leve", "timestamp_s": 2.0}],
                                  "avisos": [], "analisis": "completo"}
    real = main._level_fn
    monkeypatch.setattr(main, "_level_fn", lambda lv: fake if lv == 5 else real(lv))


def test_t156_n5_returns_modelo3d(monkeypatch, tmp_path):
    _fake_n5(monkeypatch, tmp_path)
    d = c.post("/api/n5", files={"video": ("v.mp4", b"\x00\x00\x00 ftyp-t156", "video/mp4")}).json()
    m = d["modelo3d"]
    assert m["origen"] == "generico" and m["glb"].endswith("modelo.glb")
    assert c.get("/" + m["glb"]).status_code == 200
    pines = c.get("/" + m["pines"]).json()["pines"]
    assert pines[0]["pieza"] == "puerta_delantera_izquierda" and pines[0]["xyz"][1] > 0


def test_t156_n5_async_job_has_modelo3d(monkeypatch, tmp_path):
    import time
    _fake_n5(monkeypatch, tmp_path)
    j = c.post("/api/n5", files={"video": ("v.mp4", b"\x00\x00\x00 ftyp-t156b", "video/mp4")},
               data={"asincrono": "1"}).json()
    for _ in range(50):
        r = c.get(j["url"]).json()
        if r["estado"] != "pendiente":
            break
        time.sleep(0.1)
    assert r["estado"] == "hecho" and "modelo3d" in r["resultado"]


def test_t156_build_failure_never_breaks_n5(monkeypatch, tmp_path):
    import nivel5.modelo3d as m3
    _fake_n5(monkeypatch, tmp_path)
    monkeypatch.setattr(m3, "build", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    r = c.post("/api/n5", files={"video": ("v.mp4", b"\x00\x00\x00 ftyp-t156c", "video/mp4")})
    assert r.status_code == 200 and "modelo3d" not in r.json()


# ---------------------------------------------------------------- Face ID scan drop box (RodiDepth upload)
def test_scan_drop_box_flow():
    from pathlib import Path
    tok = "tok-" + __import__("uuid").uuid4().hex[:10]
    assert c.get(f"/api/escaneo/{tok}").json() == {"estado": "esperando"}
    scan = Path("data/propio/nivel3/tof/R01_DI_td_r1.json.zz").read_bytes()
    r = c.post(f"/api/escaneo/{tok}", files={"escaneo": ("DI_td_1.json.zz", scan, "application/octet-stream")},
               data={"posicion": "DI"})
    assert r.status_code == 200 and r.json()["ok"]
    for _ in range(300):
        d = c.get(f"/api/escaneo/{tok}").json()
        if d["estado"] in ("hecho", "error"):
            break
        time.sleep(0.1)
    assert d["estado"] == "hecho", d
    res = d["resultado"]
    assert res["posicion"] == "DI" and res["metodo_usado"] in ("tof", "truedepth")
    assert any(v is not None for v in res["profundidad_mm"].values())


def test_scan_drop_box_rejects_bad_tokens():
    assert c.get("/api/escaneo/ab").status_code == 400
    assert c.get("/api/escaneo/a%20b%20c%20d").status_code == 400

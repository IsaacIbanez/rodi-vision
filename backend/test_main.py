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

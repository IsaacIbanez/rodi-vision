"""Robustness for the demo (T-048): every failure we can think of must end in a clear answer, never
a 500 or a hang. Runs the real backend in memory (FastAPI TestClient) with the real levels.

    py -m pytest eval/test_robustez.py -q

The external AI is replaced by fakes (no network, no key, quota exhausted) so these tests are fast,
free and deterministic. Results are summarised in docs/ROBUSTEZ.md.
"""
from __future__ import annotations

import io
import time

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")
from fastapi.testclient import TestClient  # noqa: E402

from backend.main import app  # noqa: E402
from core import llm  # noqa: E402

client = TestClient(app, raise_server_exceptions=False)
MAX_S = 60.0  # nothing may take longer than this, whatever fails

# ------------------------------------------------------------------ inputs


def _jpg(img: np.ndarray, quality: int = 90) -> bytes:
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality])
    assert ok
    return buf.tobytes()


def _tread_like(h: int = 600, w: int = 800) -> np.ndarray:
    """Grey 'rubber' with dark grooves and a gold/silver coin: enough to exercise the pipelines."""
    img = np.full((h, w, 3), 60, np.uint8)
    for x in range(80, w, 160):
        cv2.rectangle(img, (x, 0), (x + 30, h), (25, 25, 25), -1)
    cv2.circle(img, (w // 2, h // 2), 70, (40, 170, 210), -1)
    cv2.circle(img, (w // 2, h // 2), 48, (190, 190, 190), -1)
    return img


IMAGES = {
    "black": lambda: _jpg(np.zeros((480, 640, 3), np.uint8)),
    "white_burnt": lambda: _jpg(np.full((480, 640, 3), 255, np.uint8)),
    "blurred": lambda: _jpg(cv2.GaussianBlur(_tread_like(), (61, 61), 0)),
    "rotated_90": lambda: _jpg(cv2.rotate(_tread_like(), cv2.ROTATE_90_CLOCKWISE)),
    "tiny_40px": lambda: _jpg(cv2.resize(_tread_like(), (40, 30))),
    "huge_6000x4000": lambda: _jpg(cv2.resize(_tread_like(), (6000, 4000)), 70),
    "fake_heic": lambda: b"\x00\x00\x00\x18ftypheic" + b"\x00" * 2000,
    "not_an_image": lambda: b"hello, I am a text file pretending to be a photo" * 20,
}
NAMES = {"fake_heic": "photo.heic", "not_an_image": "photo.jpg"}

# ------------------------------------------------------------------ AI conditions


def _raise(exc: Exception):
    def f(*a, **k):
        raise exc
    return f


@pytest.fixture(autouse=True)
def _no_developer_ai(monkeypatch):
    """T-127: every test here starts with NO external AI, whatever key or LLM cache the developer's machine has, so
    the suite gives the same result everywhere (a test that wants an AI condition uses `ai_down`, which overrides
    this; a test of the LLM fallback mocks `llm.pedir_json` itself)."""
    monkeypatch.setenv("RODI_LLM_CACHE", "0")
    for var in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(var, raising=False)
    exc = llm.LLMNoDisponible("Falta GEMINI_API_KEY en .env (test: AI disabled)")
    monkeypatch.setattr(llm, "pedir_texto", _raise(exc))
    monkeypatch.setattr(llm, "pedir_json", _raise(exc))


@pytest.fixture(params=["no_key", "no_network", "quota_429"])
def ai_down(request, monkeypatch):
    """The external AI fails in three realistic ways (the local pipelines must still answer)."""
    monkeypatch.setenv("RODI_LLM_CACHE", "0")
    if request.param == "no_key":
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
        monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
        exc: Exception = llm.LLMNoDisponible("Falta GEMINI_API_KEY en .env")
    else:
        # A (fake) key is present, so the levels really try the cloud and must survive its failure (T-127: before,
        # this depended on whether the developer's machine had a key). The calls are mocked: nothing leaves the PC.
        monkeypatch.setenv("GEMINI_API_KEY", "test-fake-key")
        if request.param == "no_network":
            exc = llm.LLMError("ConnectionError: [Errno 11001] getaddrinfo failed")
        else:
            exc = llm.LLMError("ClientError: 429 RESOURCE_EXHAUSTED: quota exceeded")
    monkeypatch.setattr(llm, "pedir_texto", _raise(exc))
    monkeypatch.setattr(llm, "pedir_json", _raise(exc))
    return request.param


def _ok(r, t0: float) -> dict:
    """Never a 500 and never a hang; client errors (4xx) must explain themselves."""
    dt = time.perf_counter() - t0
    assert dt < MAX_S, f"took {dt:.1f} s"
    assert r.status_code != 500, r.text[:300]
    assert r.status_code < 500, r.text[:300]
    body = r.json()
    if r.status_code >= 400:
        assert body.get("detail"), body
    return body


# ------------------------------------------------------------------ N1 · text


@pytest.mark.parametrize("texto", ["", "   ", "🙂🙂🙂", "205/55 R16 91V DOT 1221" * 200, "DOT", "999/99 R99"])
def test_n1_weird_text(texto):
    t0 = time.perf_counter()
    _ok(client.post("/api/n1", json={"texto": texto}), t0)


def test_n1_missing_field():
    t0 = time.perf_counter()
    r = client.post("/api/n1", json={"otra_cosa": 1})
    _ok(r, t0)
    assert r.status_code == 400


# ------------------------------------------------------------------ N2 · sidewall photo


@pytest.mark.parametrize("caso", sorted(IMAGES))
def test_n2_bad_photos_with_ai_down(caso, ai_down):
    t0 = time.perf_counter()
    files = {"imagen": (NAMES.get(caso, f"{caso}.jpg"), io.BytesIO(IMAGES[caso]()), "image/jpeg")}
    body = _ok(client.post("/api/n2", files=files, data={"motor": "auto"}), t0)
    if "avisos" in body:
        assert isinstance(body["avisos"], list)


def test_n2_empty_file():
    t0 = time.perf_counter()
    r = client.post("/api/n2", files={"imagen": ("x.jpg", io.BytesIO(b""), "image/jpeg")})
    _ok(r, t0)
    assert r.status_code == 400


# ------------------------------------------------------------------ N3 · tread photo


@pytest.mark.parametrize("caso", sorted(IMAGES))
def test_n3_bad_photos_with_ai_down(caso, ai_down):
    t0 = time.perf_counter()
    files = [("imagenes[]", (NAMES.get(caso, f"{caso}.jpg"), io.BytesIO(IMAGES[caso]()), "image/jpeg"))]
    body = _ok(client.post("/api/n3", files=files, data={"posicion": "DI"}), t0)
    if r_ok := body.get("profundidad_mm"):
        assert set(r_ok) == {"interior", "centro", "exterior"}


def test_n3_too_many_photos_and_bad_position():
    t0 = time.perf_counter()
    img = IMAGES["blurred"]()
    files = [("imagenes[]", (f"{i}.jpg", io.BytesIO(img), "image/jpeg")) for i in range(5)]
    assert _ok(client.post("/api/n3", files=files, data={"posicion": "DI"}), t0) is not None
    r = client.post("/api/n3", files=files[:1], data={"posicion": "XX"})
    _ok(r, t0)
    assert r.status_code == 400


# ------------------------------------------------------------------ N4 · report with odd JSON


@pytest.mark.parametrize("vehiculo", [
    {},
    {"neumaticos": "not a dict"},
    {"neumaticos": {"DI": None, "XX": {"datos": 3}}},
    {"neumaticos": {"DI": {"profundidad": {"profundidad_mm": {"interior": "abc", "centro": None, "exterior": -3}}}}},
    {"neumaticos": {"DI": {"datos": {"dot": {"anyo": "dos mil", "semana": 99}}}}},
    {"idioma": "fr", "neumaticos": {p: {"profundidad": {"profundidad_mm": {"interior": 1e9, "centro": 0, "exterior": 5}}}
                                    for p in ("DI", "DD", "TI", "TD")}},
])
def test_n4_odd_json(vehiculo, ai_down):
    t0 = time.perf_counter()
    body = _ok(client.post("/api/n4", json=vehiculo), t0)
    assert "resumen_cliente" in body or "error" in body


# ------------------------------------------------------------------ N5 · 360° video


@pytest.mark.parametrize("contenido,nombre", [
    (b"not a video at all" * 100, "video.mp4"),
    (b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 4000, "short.mp4"),
])
def test_n5_broken_video_with_ai_down(contenido, nombre, ai_down):
    t0 = time.perf_counter()
    body = _ok(client.post("/api/n5", files={"video": (nombre, io.BytesIO(contenido), "video/mp4")}), t0)
    assert isinstance(body.get("danos", []), list)


def test_salud_always_answers(ai_down):
    t0 = time.perf_counter()
    body = _ok(client.get("/api/salud"), t0)
    assert body.get("ok") is True


def test_n3_no_indicator_never_invents_a_depth():  # T-088 finding, fixed by n3 in nivel3/testigo.py
    """A tread photo with stripes but NO wear indicator must not produce a depth (it would show a colour)."""
    files = [("imagenes[]", ("rotated.jpg", io.BytesIO(IMAGES["rotated_90"]()), "image/jpeg"))]
    body = client.post("/api/n3", files=files, data={"posicion": "DI"}).json()
    assert all(v is None for v in body["profundidad_mm"].values()), body["profundidad_mm"]


def test_n3_ai_line_guess_is_labelled_never_a_depth(monkeypatch):
    """T-127: with a key, when the local method finds no indicator, Gemini may still place the three lines (orq saw
    3.2 mm). That number must come back only as a labelled estimate — `metodo_usado: estimacion_ia`,
    `estimacion_ia_mm`, confianza ≤ 0.3, a warning — and never in `profundidad_mm` (which paints a colour)."""
    monkeypatch.setenv("GEMINI_API_KEY", "test-fake-key")
    monkeypatch.setattr(llm, "pedir_json", lambda *a, **k: {"superficie": 300, "testigo": 600, "fondo": 700,
                                                            "seguro": True})
    files = [("imagenes[]", ("rotated.jpg", io.BytesIO(IMAGES["rotated_90"]()), "image/jpeg"))]
    body = client.post("/api/n3", files=files, data={"posicion": "DI"}).json()
    assert all(v is None for v in body["profundidad_mm"].values()), body["profundidad_mm"]
    assert body["metodo_usado"] == "estimacion_ia" and body["confianza"] <= 0.3
    assert body["estimacion_ia_mm"] == {"centro": 6.4}  # 1.6 × (700 − 300) / (700 − 600)
    assert "orientativo" in body["avisos"][0]

"""Prueba de punta a punta del backend: /api/salud, /api/n1…n5 y /api/n5/comparar.

    py -m pytest eval/test_integracion.py -q                 # rápido, sin llamar a Gemini
    py -m pytest eval/test_integracion.py -q -m lento        # solo lo que llama a Gemini (N2, N5)
    RODI_LENTOS=1 py -m pytest eval/test_integracion.py -q  # todo

Cada respuesta se valida con core.esquemas.validar: si algún nivel rompe el contrato, falla aquí
antes que en la demo. Lo marcado `lento` necesita GEMINI_API_KEY (si no, se salta).
"""
from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient  # noqa: E402

from backend.main import app  # noqa: E402
from core import llm  # noqa: E402
from core.esquemas import POSICIONES, validar  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
VIDEOS_N5 = RAIZ / "data" / "rodi" / "nivel5"
con_gemini = pytest.mark.skipif(not llm.disponible("gemini"), reason="sin GEMINI_API_KEY")


@pytest.fixture(scope="module")
def cliente():
    return TestClient(app)


@pytest.fixture(autouse=True)
def _sin_llm_en_n3_n4(monkeypatch):
    # En la parte rápida: N4 sin redacción LLM y N3 con su método por defecto (sin LLM).
    monkeypatch.setenv("RODI_N4_LLM", "0")
    monkeypatch.setenv("RODI_N3_SIN_LLM", "1")


def _jpg(img) -> bytes:
    import cv2
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return buf.tobytes()


def _banda_sintetica() -> bytes:
    """Banda de rodadura de juguete: goma gris con 4 surcos oscuros."""
    img = np.full((600, 800, 3), 70, np.uint8)
    for x in (150, 320, 480, 650):
        img[:, x - 12:x + 12] = 20
    rnd = np.random.default_rng(0)
    img = np.clip(img + rnd.normal(0, 6, img.shape), 0, 255).astype(np.uint8)
    return _jpg(img)


def _testigo_sintetico(mm: float) -> bytes:
    """Side view of a groove with the 1.6 mm wear indicator (D-024/D-030)."""
    from nivel3.testigo import sintetica
    img = sintetica(mm, semilla=3)
    return _jpg(img[0] if isinstance(img, tuple) else img)


def _flanco_sintetico() -> bytes:
    from nivel2.sintetico import generar_flanco
    img = generar_flanco("205/55 R16 91V", "DOT EJ8J 3RT1 3423", "limpia", 1)
    return _jpg(img[:, :, ::-1].copy() if img.ndim == 3 else img)


def _ok(r, nivel: int) -> dict:
    assert r.status_code == 200, r.text[:500]
    d = r.json()
    assert "avisos_contrato" not in d, d["avisos_contrato"]
    _, errores = validar(nivel, {k: v for k, v in d.items() if not k.startswith("_")})
    assert not errores, errores
    return d


# ---------------------------------------------------------------- rápidos

def test_salud(cliente):
    d = cliente.get("/api/salud").json()
    assert d["ok"] is True
    for n in ("n1", "n2", "n3", "n4", "n5"):
        assert not str(d["niveles"][n]).startswith("error"), d["niveles"]


def test_n1(cliente):
    d = _ok(cliente.post("/api/n1", json={"texto": "205/55 R16 91V XL DOT EJ8J 3RT1 3423"}), 1)
    assert (d["ancho_mm"], d["perfil_pct"], d["llanta_pulgadas"]) == (205, 55, 16)
    assert (d["indice_carga"], d["codigo_velocidad"]) == (91, "V")
    assert d["dot"]["semana"] == 34 and d["dot"]["anyo"] == 2023


def test_n1_sin_texto_es_400(cliente):
    assert cliente.post("/api/n1", json={}).status_code == 400


def test_n3_wear_indicator_photo(cliente):
    """D-030: one side photo of the wear indicator → depth of that groove, no coins anywhere."""
    foto = _testigo_sintetico(4.5)
    fotos = [("imagenes[]", ("twi.jpg", foto, "image/jpeg"))]
    d = _ok(cliente.post("/api/n3", files=fotos + [("testigo", ("twi.jpg", foto, "image/jpeg"))],
                         data={"posicion": "DI", "testigo_estria": "exterior"}), 3)
    assert d["posicion"] == "DI" and d["metodo_usado"] == "testigo"
    p = d["profundidad_mm"]
    assert abs(p["exterior"] - 4.5) <= 0.5 and p["interior"] is None and p["centro"] is None
    assert not any("moneda" in a.lower() for a in d["avisos"])
    # the same photo without `testigo` is also read as the wear indicator (default, D-030)
    d = _ok(cliente.post("/api/n3", files=fotos, data={"posicion": "DI"}), 3)
    assert d["metodo_usado"] == "testigo" and abs(d["profundidad_mm"]["centro"] - 4.5) <= 0.5


def test_n3_no_indicator_does_not_invent(cliente):
    """No readable wear indicator (and no LLM): null + warning, never a fixed value in the report."""
    fotos = [("imagenes[]", ("banda.jpg", _banda_sintetica(), "image/jpeg"))]
    d = _ok(cliente.post("/api/n3", files=fotos, data={"posicion": "DI"}), 3)
    assert all(v is None for v in d["profundidad_mm"].values())
    assert d["avisos"] and not any("moneda" in a.lower() for a in d["avisos"])


def test_n3_foto_que_no_es_imagen(cliente):
    fotos = [("imagenes[]", ("x.jpg", b"esto no es una imagen", "image/jpeg"))]
    d = _ok(cliente.post("/api/n3", files=fotos, data={"posicion": "TD"}), 3)
    assert all(v is None for v in d["profundidad_mm"].values()) and d["avisos"]


def test_n3_posicion_mala_es_400(cliente):
    fotos = [("imagenes[]", ("banda.jpg", _banda_sintetica(), "image/jpeg"))]
    assert cliente.post("/api/n3", files=fotos, data={"posicion": "XX"}).status_code == 400


def test_flujo_n1_n3_n4(cliente):
    """Recepción completa sin LLM: datos (N1) + profundidad (N3) de las 4 ruedas → informe (N4)."""
    datos = _ok(cliente.post("/api/n1", json={"texto": "205/55 R16 91V DOT 1221"}), 1)
    neumaticos = {}
    for p in POSICIONES:
        fotos = [("imagenes[]", ("banda.jpg", _testigo_sintetico(5.0), "image/jpeg"))]
        prof = _ok(cliente.post("/api/n3", files=fotos, data={"posicion": p}), 3)
        neumaticos[p] = {"datos": datos, "profundidad": prof}
    inf = _ok(cliente.post("/api/n4", json={"matricula": "1234ABC", "neumaticos": neumaticos}), 4)
    assert set(inf["neumaticos"]) == set(POSICIONES)
    assert all(inf["neumaticos"][p]["estado"] == "correcto" for p in POSICIONES)  # 5 mm
    assert isinstance(inf["resumen_cliente"], str) and inf["resumen_cliente"]


def test_n4_casos_limite(cliente):
    veh = {"matricula": "0000XXX", "neumaticos": {
        "DI": {"profundidad": {"profundidad_mm": {"interior": 1.2, "centro": 1.4, "exterior": 1.3}}},
        "DD": {}, "TI": {}, "TD": {}}}
    inf = _ok(cliente.post("/api/n4", json=veh), 4)
    assert inf["neumaticos"]["DI"]["estado"] == "ilegal"


def test_n5_comparar(cliente):
    dano = {"id": 1, "pieza": "paragolpes delantero", "lado": "delante", "tipo": "rayon",
            "gravedad": "leve", "descripcion": "rayón", "timestamp_s": 3.0, "confianza": 0.8}
    nuevo = dict(dano, id=2, pieza="puerta delantera izquierda", lado="izquierda", tipo="abolladura")
    r = cliente.post("/api/n5/comparar", json={"antes": {"danos": [dano]},
                                               "despues": {"danos": [dano, nuevo]}})
    assert r.status_code == 200
    d = r.json()
    assert len(d["nuevos"]) == 1 and d["nuevos"][0]["tipo"] == "abolladura"


# ---------------------------------------------------------------- lentos (Gemini)

@pytest.mark.lento
@con_gemini
def test_n2_gemini(cliente):
    d = _ok(cliente.post("/api/n2", files={"imagen": ("flanco.jpg", _flanco_sintetico(), "image/jpeg")}), 2)
    assert d["ancho_mm"] in (205, None)  # sintético: se acepta que no lo lea, no que rompa el contrato


@pytest.mark.lento
@con_gemini
def test_n5_video_real(cliente):
    videos = sorted(VIDEOS_N5.glob("*.mp4"), key=lambda p: p.stat().st_size)
    if not videos:
        pytest.skip("no hay vídeos en data/rodi/nivel5/")
    v = videos[0]
    d = _ok(cliente.post("/api/n5", files={"video": (v.name, v.read_bytes(), "video/mp4")}), 5)
    assert isinstance(d["danos"], list)

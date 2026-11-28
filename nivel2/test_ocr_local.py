"""Tests for nivel2/ocr_local.py (author: n3): RapidOCR 3.x / 1.x adapter and normalisation."""
import sys
import types

import numpy as np
import pytest

from nivel2 import ocr_local


@pytest.fixture
def no_engine(monkeypatch):
    monkeypatch.setattr(ocr_local, "_MOTOR", None)
    monkeypatch.delenv("RODI_OCR", raising=False)
    yield
    ocr_local._MOTOR = None


def _box(x, y):
    return [[x, y], [x + 100, y], [x + 100, y + 20], [x, y + 20]]


def test_rapidocr_3x(monkeypatch, no_engine):
    """`rapidocr` ≥ 3 API: object with .boxes/.txts/.scores (or None when there is no text)."""
    class Salida:
        def __init__(self, vacio=False):
            self.boxes = None if vacio else np.array([_box(0, 0), _box(0, 40)], float)
            self.txts = None if vacio else ("205/55 R16 91V", "DOT EJ8J 3RT1 3423")
            self.scores = None if vacio else (0.95, 0.9)

    class RapidOCR:
        llamadas = 0

        def __call__(self, img):
            RapidOCR.llamadas += 1
            return Salida(vacio=img.shape[0] < 10)

    monkeypatch.setitem(sys.modules, "rapidocr", types.SimpleNamespace(RapidOCR=RapidOCR))
    nombre, fn = ocr_local.motor()
    assert nombre == "rapid" and ocr_local.VERSION_RAPID.startswith("rapidocr ")
    cajas = fn(np.zeros((100, 100, 3), np.uint8))
    assert [c[0] for c in cajas] == ["205/55 R16 91V", "DOT EJ8J 3RT1 3423"]
    assert ocr_local._a_texto(cajas) == "205/55 R16 91V DOT EJ8J 3RT1 3423"
    assert fn(np.zeros((5, 5, 3), np.uint8)) == []


def test_rapidocr_onnxruntime_1x(monkeypatch, no_engine):
    """`rapidocr_onnxruntime` 1.x API: ([[box, text, conf], ...], timings) or (None, ...)."""
    class RapidOCR:
        def __call__(self, img):
            return ([[_box(0, 0), "185/65 R15 88H", 0.9]], [0.1]) if img.size > 100 else (None, None)

    monkeypatch.setitem(sys.modules, "rapidocr", None)  # import fails → uses the 1.x package
    monkeypatch.setitem(sys.modules, "rapidocr_onnxruntime", types.SimpleNamespace(RapidOCR=RapidOCR))
    nombre, fn = ocr_local.motor()
    assert nombre == "rapid" and ocr_local.VERSION_RAPID.startswith("rapidocr_onnxruntime ")
    assert fn(np.zeros((100, 100, 3), np.uint8))[0][0] == "185/65 R15 88H"
    assert fn(np.zeros((3, 3, 3), np.uint8)) == []


@pytest.mark.parametrize("bruto,limpio", [
    ("TUBELESS 235/35 R1692WXL DOT225V KT9F 2825", "TUBELESS 235/35 R16 92W XL DOT 225V KT9F 2825"),
    ("TUBELESS 245/50 R14 101T XPOT6DTA681U4423", "TUBELESS 245/50 R14 101T XL DOT 6DTA681U4423"),
    ("205 / 55R 16 91V", "205/55 R16 91V"),
    ("POTENCIA 205/55 R16", "POTENCIA 205/55 R16"),
])
def test_normalise(bruto, limpio):
    assert ocr_local.normalizar(bruto) == limpio


def test_low_confidence_without_fields(monkeypatch, no_engine, tmp_path):
    import cv2
    ruta = tmp_path / "x.jpg"
    cv2.imwrite(str(ruta), np.full((300, 400, 3), 90, np.uint8))
    monkeypatch.setattr(ocr_local, "_MOTOR", ("rapid", lambda img: [("TUBELESS", 0.99, (0, 0, 20))]))
    r = ocr_local.leer(ruta)
    assert r["texto"] == "TUBELESS" and r["confianza"] <= 0.15

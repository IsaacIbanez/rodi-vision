"""Smoke test (T-121): the local OCR engine really runs in THIS environment.

The other N2 tests mock the OCR, so a broken install passed the whole suite: on Python >= 3.13 `rapidocr` 3.x
needs `onnxruntime`, which it does not install, and N2 `motor=local` silently read nothing. This test runs the
real engine once on a small synthetic image and FAILS (it does not skip) if no engine can read it.
Cost: loads the OCR models once (~1-3 s, ~130 MB).
"""
import re

import cv2
import numpy as np

from nivel2 import ocr_local


def test_local_ocr_engine_reads_a_tyre_size(monkeypatch):
    monkeypatch.setattr(ocr_local, "_MOTOR", None)
    monkeypatch.delenv("RODI_OCR", raising=False)
    try:
        nombre, fn = ocr_local.motor()
        assert fn is not None, (
            "No local OCR engine installed: pip install -r requirements.txt "
            "(Python >= 3.13 needs `rapidocr` AND `onnxruntime`)")
        img = np.full((90, 520, 3), 255, np.uint8)
        cv2.putText(img, "205/55 R16 91V", (12, 62), cv2.FONT_HERSHEY_SIMPLEX, 1.6, (0, 0, 0), 3, cv2.LINE_AA)
        try:
            cajas = fn(img)
        except Exception as e:  # noqa: BLE001 — e.g. ImportError: onnxruntime is not installed
            raise AssertionError(f"Local OCR '{nombre}' is installed but cannot run: {type(e).__name__}: {e}. "
                                 "Python >= 3.13: pip install onnxruntime") from e
        texto = ocr_local._a_texto(cajas).replace(" ", "")
        # Raw engine text (no normalisation): e.g. '205//55R1691V'. Only check the digits came out.
        assert re.search(r"205\D{0,3}55", texto) and "R16" in texto, f"OCR '{nombre}' read {texto!r}"
    finally:
        ocr_local._MOTOR = None

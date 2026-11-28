import numpy as np
import pytest

from core.esquemas import validar
from nivel5 import api


@pytest.fixture
def video(tmp_path):
    cv2 = pytest.importorskip("cv2")
    ruta = tmp_path / "coche.mp4"
    w = cv2.VideoWriter(str(ruta), cv2.VideoWriter_fourcc(*"mp4v"), 10, (64, 48))
    for i in range(50):  # 5 s
        w.write(np.full((48, 64, 3), i * 5, np.uint8))
    w.release()
    return ruta


def test_normaliza_respuesta(video, monkeypatch, tmp_path):
    resp = {"danos": [
        {"pieza": "Parachoques Delantero", "lado": "frontal", "tipo": "arañazo",
         "gravedad": "Leve", "descripcion": "Rayón 20 cm", "timestamp_s": "3.4", "confianza": 0.7},
        {"pieza": "llanta_trasera_izquierda", "lado": "izquierda", "tipo": "llanta_rascada",
         "gravedad": "media", "timestamp_s": 99, "confianza": 1.4},
        "basura",
    ]}
    monkeypatch.setattr(api.llm, "pedir_json", lambda *a, **k: resp)
    monkeypatch.setattr(api, "DIR_FRAMES", tmp_path / "frames")
    r = api.detectar(str(video))
    assert validar(5, r)[1] == []
    d1, d2 = r["danos"]
    assert (d1["id"], d1["pieza"], d1["lado"], d1["tipo"], d1["gravedad"]) == (
        1, "parachoques_delantero", "delante", "rayon", "leve")
    assert d1["timestamp_s"] == 3.4 and d1["frame"].endswith("0034.jpg")
    assert d2["timestamp_s"] is None and d2["frame"] is None  # fuera del vídeo
    assert d2["confianza"] == 1.0


def test_sin_video_no_lanza():
    r = api.detectar("no_existe.mp4")
    assert r["danos"] == [] and r["avisos"]


def test_error_llm_no_lanza(video, monkeypatch):
    def falla(*a, **k):
        raise RuntimeError("cuota")
    monkeypatch.setattr(api.llm, "pedir_json", falla)
    r = api.detectar(str(video))
    assert r["danos"] == [] and "No se pudo" in r["avisos"][0]
    assert validar(5, r)[1] == []

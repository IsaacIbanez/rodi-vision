"""Tests for nivel5/protocolo/puntuar_propio.py with a fake detector (no video decoding, no network)."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("puntuar_propio", Path(__file__).with_name("puntuar_propio.py"))
pp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pp)


def test_scores_videos_and_finds_the_tape(tmp_path):
    for n in ("car_entrada.mp4", "car_salida.mp4"):
        (tmp_path / n).write_bytes(b"x")
    (tmp_path / "danos.csv").write_text(
        "video,pieza,lado,tipo,gravedad,notas\n"
        "car_entrada.mp4,parachoques trasero,detras,golpe,media,\n"
        "car_salida.mp4,parachoques trasero,detras,golpe,media,\n"
        "car_salida.mp4,puerta delantera,izquierda,otro,leve,tape\n", encoding="utf-8")
    bumper = {"pieza": "parachoques_trasero", "lado": "detras", "tipo": "golpe", "gravedad": "media", "timestamp_s": 20}
    tape = {"pieza": "puerta_delantera_izquierda", "lado": "izquierda", "tipo": "otro", "gravedad": "leve", "timestamp_s": 8}
    fake = {"car_entrada.mp4": {"danos": [bumper]}, "car_salida.mp4": {"danos": [bumper, tape]}}
    out = pp.score(tmp_path, clean=False, detect=lambda path: fake[Path(path).name])
    assert out["videos"]["car_entrada.mp4"]["found"] == 1
    assert out["videos"]["car_salida.mp4"]["found"] == 2
    assert out["pairs"]["car"]["tape_found"] is True

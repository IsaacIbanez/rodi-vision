"""Tests del escaneo 3D (T-041) en el banco sintético (lentos: ~15 s por vídeo)."""
import numpy as np

from nivel3.escaneo3d import reconstruir as r, sintetico as s


def test_tres_estrias_desde_video_sintetico(tmp_path, monkeypatch):
    monkeypatch.setattr(r, "CACHE", tmp_path)
    fr, poses, verdad = s.video(prof=(6.0, 4.5, 3.0), n=6, semilla=0)
    out = r.medir_frames(fr, K=poses[0][0])
    for z in ("interior", "centro", "exterior"):
        assert out["profundidad_mm"][z] is not None
        assert abs(out["profundidad_mm"][z] - verdad[z]) < 0.6, (z, out["profundidad_mm"])
    assert out["malla"].startswith("n3/") and (tmp_path / out["malla"].split("/", 1)[1]).stat().st_size > 1000


def test_sin_moneda_avisa():
    fr, poses, _ = s.video(n=4, semilla=1, moneda_en=None)
    out = r.medir_frames(fr, K=poses[0][0], guardar=False)
    assert all(v is None for v in out["profundidad_mm"].values()) and out["avisos"]


def test_video_de_un_solo_fotograma():
    out = r.medir_frames([np.zeros((100, 100, 3), np.uint8)])
    assert all(v is None for v in out["profundidad_mm"].values()) and "corto" in out["avisos"][0]


def test_escala_con_testigo_sin_moneda():
    # D-030 (no coins): the wear indicator (1.6 mm) in a groove gives the scale (T-041, n12).
    fr, poses, verdad = s.video(prof=(5.7, 6.0, 5.9), n=6, semilla=7, moneda_en=None, testigo_en=1)
    out = r.medir_frames(fr, K=poses[0][0], guardar=False, usar_moneda=False)
    assert out["escala_fuente"] == "testigo" and out["perfil"]["testigo_en"] == "centro"
    for z in ("interior", "centro", "exterior"):
        # documented bias: +~10 % (the stereo smooths the short TWI step); see README "Estado"
        assert abs(out["profundidad_mm"][z] - verdad[z]) < 1.0, (z, out["profundidad_mm"])

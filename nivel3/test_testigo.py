"""Tests de T-040 (D-024): profundidad proporcional con el testigo de desgaste (TWI = 1,6 mm)."""
import numpy as np
import pytest

from nivel3 import testigo as t


def test_mae_sintetico():
    errores = []
    for i in range(15):
        mm = float(np.random.default_rng(900 + i).uniform(1.8, 8.5))
        img, verdad = t.sintetica(mm, semilla=100 + i)
        r = t.medir_foto(img, metodo="clasico")
        assert r["mm"] is not None, i
        errores.append(abs(r["mm"] - verdad))
        assert abs(r["util_mm"] - max(0.0, r["mm"] - 1.6)) < 1e-9
    assert np.mean(errores) < 0.2, np.round(errores, 2)


@pytest.mark.parametrize("ruido,desenfoque", [(12.0, 1.0), (6.0, 2.5)])
def test_robusto_a_ruido_y_desenfoque(ruido, desenfoque):
    img, verdad = t.sintetica(5.0, semilla=7, ruido=ruido, desenfoque=desenfoque)
    r = t.medir_foto(img, metodo="clasico")
    assert r["mm"] is not None and abs(r["mm"] - verdad) < 0.5


def test_a_ras_del_testigo_avisa_ilegal():
    """Rubber (almost) flush with the indicator: there is barely a step between surface and indicator top, so
    the photo carries almost no scale. Safe outcomes only: "illegal" or "cannot see it, repeat" — never a
    comfortable legal number."""
    img, _ = t.sintetica(1.75, semilla=3)
    r = t.medir_foto(img, metodo="clasico")
    if r["mm"] is None:
        assert "No distingo" in r["aviso"] or "pequeño" in r["aviso"]
    else:
        assert r["mm"] < 2.0 and "ilegal" in r["aviso"]


def test_sin_testigo_no_inventa(monkeypatch):
    monkeypatch.setenv("RODI_N3_SIN_LLM", "1")
    rnd = np.random.default_rng(1)
    img = (rnd.random((900, 1200, 3)) * 30 + 60).astype(np.uint8)
    r = t.medir_foto(img, metodo="clasico")
    assert r["mm"] is None and "testigo" in r["aviso"]


def test_comprobacion_cruzada():
    assert t.comprobar(4.0, 4.6) is None
    aviso = t.comprobar(4.0, 5.6, "la plantilla")
    assert aviso and "1,6 mm" in aviso and "la plantilla" in aviso
    assert t.comprobar(None, 5.0) is None


@pytest.mark.parametrize("ang,dx", [(6.0, 0.0), (-8.0, 0.0), (0.0, 0.2), (5.0, -0.15)])
def test_rotated_or_off_centre_photo(ang, dx):
    """Phone photos are rarely level or centred: deskew + search the strip with the indicator."""
    import cv2
    img, truth = t.sintetica(4.8, semilla=21)
    h, w = img.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1.0)
    M[0, 2] += dx * w
    img = cv2.warpAffine(img, M, (w, h), borderMode=cv2.BORDER_REFLECT)
    r = t.medir_foto(img, metodo="clasico")
    assert r["mm"] is not None and abs(r["mm"] - truth) < 0.4, (ang, dx, r["mm"])
    assert ang == 0 or np.sign(r["giro_deg"]) == np.sign(ang)  # deskew in the right direction


def test_resting_mode_phone_on_its_edge():
    """Idea (A) of Nil: phone resting on its edge on the tread → level photo, surface edge near the centre."""
    errs = []
    for i in range(8):
        mm = float(np.random.default_rng(1200 + i).uniform(1.8, 8.0))
        img, truth = t.sintetica(mm, semilla=300 + i, apoyado=True)
        r = t.medir_foto(img, metodo="clasico", apoyado=True)
        assert r["mm"] is not None, i
        errs.append(abs(r["mm"] - truth))
        assert r["giro_deg"] == 0.0
    assert np.mean(errs) < 0.2
    assert len(t.INSTRUCCIONES_APOYADO) == 3


def test_resting_mode_falls_back_when_prior_is_wrong():
    img, truth = t.sintetica(5.0, semilla=8)  # surface high in the frame (normal photo), but flagged as resting
    r = t.medir_foto(img, metodo="clasico", apoyado=True)
    assert r["mm"] is not None and abs(r["mm"] - truth) < 0.4


def test_quality_warnings_far_soft_and_edge():
    """T-006 (re-scoped): warnings specific to the wear-indicator photo."""
    import cv2
    near, truth = t.sintetica(5.0, semilla=40, px_mm=35)
    r = t.medir_foto(near, metodo="clasico")
    assert r["mm"] is not None and not r["avisos"] and r["error_estimado_mm"] < 0.3
    far, truth = t.sintetica(5.0, semilla=41, px_mm=7)  # indicator ~11 px tall
    r = t.medir_foto(far, metodo="clasico")
    assert r["mm"] is None or any("Acércate" in a for a in r["avisos"]), r
    tiny, _ = t.sintetica(5.0, semilla=42, px_mm=3)  # indicator ~5 px: no number (never a false "illegal")
    r = t.medir_foto(tiny, metodo="clasico")
    assert r["mm"] is None and ("pequeño" in r["aviso"] or "No distingo" in r["aviso"])
    h, w = near.shape[:2]
    M = np.float32([[1, 0, 0.25 * w], [0, 1, 0]])  # indicator pushed to the side
    side = cv2.warpAffine(near, M, (w, h), borderMode=cv2.BORDER_REFLECT)
    r = t.medir_foto(side, metodo="clasico")
    assert r["mm"] is not None and abs(r["mm"] - truth) < 0.4


def test_black_photo_is_not_measured():
    r = t.medir_foto(np.zeros((900, 1200, 3), np.uint8), metodo="clasico")
    assert r["mm"] is None and "oscura" in r["aviso"]

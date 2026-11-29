"""T-155: the ×2 tiled second pass for small text runs only when no size was read, and wins only with more fields."""
import numpy as np
import pytest

from nivel2 import ocr_local


def _box(t):
    return (t, 0.9, (0, 0, 10))


@pytest.fixture
def fake(monkeypatch, tmp_path):
    """A 400×300 photo; the fake OCR 'reads' whatever the test says for the normal plans and for the tiles."""
    import cv2
    ruta = tmp_path / "f.jpg"
    cv2.imwrite(str(ruta), np.full((300, 400, 3), 120, np.uint8))
    state = {"normal": "", "tile": "", "tile_calls": 0}

    def fn(img):
        if img.shape[0] > 300 or img.shape[1] > 400:   # only the ×2 tiles are larger than the photo
            state["tile_calls"] += 1
            return [_box(state["tile"])] if state["tile"] else []
        return [_box(state["normal"])] if state["normal"] else []
    monkeypatch.setattr(ocr_local, "_MOTOR", ("rapid", fn))
    monkeypatch.setattr(ocr_local, "tiras_polares", lambda img, **k: [])
    monkeypatch.setattr(ocr_local, "TESELA_PX", 700)   # 800×600 after ×2 → tiles bigger than the photo
    monkeypatch.setattr(ocr_local, "PASO_PX", 600)
    return ruta, state


def test_not_run_when_the_size_is_already_read(fake):
    ruta, st = fake
    st.update(normal="205/55 R16 91V", tile="225/45 R17 91W")
    r = ocr_local.leer(ruta)
    assert "205/55" in r["texto"] and st["tile_calls"] == 0


def test_small_text_recovered_by_the_tiles(fake):
    ruta, st = fake
    st.update(normal="TUBELESS RADIAL", tile="185/65 R15 88H DOT 2225")
    r = ocr_local.leer(ruta)
    assert r["variante"] == "teselas_x2" and "185/65" in r["texto"] and st["tile_calls"] >= 1


def test_tiles_that_read_nothing_useful_do_not_win(fake):
    ruta, st = fake
    st.update(normal="TUBELESS RADIAL", tile="MICHELIN")
    r = ocr_local.leer(ruta)
    assert r["variante"] != "teselas_x2"

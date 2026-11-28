"""Tests for nivel5/mejora.py (T-112): local frame enhancement, no network."""

def test_mejora_leaves_well_lit_frames_untouched():
    import numpy as np
    from nivel5.mejora import mejorar
    img = np.full((60, 80, 3), 140, np.uint8)
    out, ops = mejorar(img)
    assert ops == [] and out is img


def test_mejora_brightens_dark_red_frames():
    import numpy as np
    from nivel5.mejora import diagnostico, mejorar
    rng = np.random.default_rng(0)
    img = np.clip(rng.normal(40, 15, (60, 80, 3)), 0, 255).astype(np.uint8)
    img[..., 2] = np.clip(img[..., 2].astype(int) * 1.6, 0, 255).astype(np.uint8)  # red light
    out, ops = mejorar(img)
    before, after = diagnostico(img), diagnostico(out)
    assert ops == ["balance", "clahe"]
    assert after["L"] > before["L"] + 15 and abs(after["rg"] - 1) < abs(before["rg"] - 1)


def test_mejora_never_raises():
    from nivel5.mejora import mejorar
    assert mejorar(None)[1] == []

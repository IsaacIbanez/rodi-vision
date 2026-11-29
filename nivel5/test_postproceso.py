"""Tests for nivel5/postproceso.py (no network: the reflection check is faked)."""
from nivel5 import postproceso as pp


def d(pieza, t, tipo="rayon", lado=None, conf=0.8, **kw):
    return {"pieza": pieza, "lado": lado, "tipo": tipo, "timestamp_s": t, "t_ini": t, "t_fin": t,
            "confianza": conf, "gravedad": "leve", "vistas": 1, **kw}


def test_names_and_side_from_part():
    out = pp.limpiar([d("paragolpes_trasero", 3), d("puerta_trasera_izquierda", 9, lado="derecha")], verificar=False)
    assert out[0]["pieza"] == "parachoques_trasero"
    assert out[1]["lado"] == "izquierda"


def test_same_part_close_in_time_is_merged():
    out = pp.limpiar([d("puerta_trasera_derecha", 5.0, conf=0.6), d("puerta_trasera_derecha", 6.5, conf=0.9)],
                     verificar=False)
    assert len(out) == 1 and out[0]["confianza"] == 0.9 and out[0]["vistas"] == 2


def test_missing_hubcap_on_wheel_and_wing_is_one_damage():
    """jordi: llanta_delantera_izquierda (38 s) + aleta_delantera_izquierda (43 s), both falta_pieza."""
    out = pp.limpiar([d("llanta_delantera_izquierda", 38, "falta_pieza"), d("aleta_delantera_izquierda", 43, "falta_pieza")],
                     verificar=False)
    assert len(out) == 1


def test_different_sides_or_far_apart_are_kept():
    out = pp.limpiar([d("puerta_trasera_derecha", 5), d("puerta_trasera_izquierda", 5),
                      d("puerta_trasera_derecha", 30)], verificar=False)
    assert len(out) == 3


def test_reflection_check_drops_only_rejected_dents(monkeypatch, tmp_path):
    (tmp_path / "v").mkdir()
    for n in ("a.jpg", "b.jpg"):
        (tmp_path / "v" / n).write_bytes(b"x")
    verdict = {"a.jpg": False, "b.jpg": True}
    monkeypatch.setattr(pp, "_looks_real", lambda det, fd: verdict[det["frame"].rsplit("/", 1)[-1]])
    dets = [d("puerta_delantera_izquierda", 7, "abolladura", frame="frames/v/a.jpg"),
            d("aleta_trasera_derecha", 24, "abolladura", frame="frames/v/b.jpg"),
            d("puerta_trasera_derecha", 5, "rayon")]
    out = pp.limpiar(dets, frames_dir=tmp_path)
    assert [x["pieza"] for x in out] == ["aleta_trasera_derecha", "puerta_trasera_derecha"]  # original order


def test_without_key_or_frame_nothing_is_dropped(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    out = pp.limpiar([d("techo", 53, "abolladura", frame="frames/none/x.jpg")])
    assert len(out) == 1


def test_never_raises_on_junk():
    assert pp.limpiar([None, "x", {"pieza": None}], verificar=False)[0]["pieza"] == "otro"
    assert pp.limpiar(None) == []


def test_otro_is_never_merged_and_order_is_kept():
    out = pp.limpiar([d("parachoques_delantero", 12), d("otro", 3, "otro"), d("otro", 3.5, "otro"),
                      d("llanta_trasera_izquierda", 2, "llanta_rascada")], verificar=False)
    assert [x["pieza"] for x in out] == ["parachoques_delantero", "otro", "otro", "llanta_trasera_izquierda"]
    assert [x["id"] for x in out] == [1, 2, 3, 4]


def test_check_uses_a_cached_answer_without_key(monkeypatch, tmp_path):
    """Demo bundle (T-128): no key, but the answer is in the cache → the reflection is still dropped."""
    from core import llm
    (tmp_path / "v").mkdir()
    (tmp_path / "v" / "a.jpg").write_bytes(b"x")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setattr(llm, "pedir_json", lambda *a, **k: {"real": False, "motivo": "reflejo"})
    out = pp.limpiar([d("puerta_delantera_izquierda", 7, "abolladura", frame="frames/v/a.jpg")], frames_dir=tmp_path)
    assert out == []


def test_rim_scuff_gets_its_own_second_look(monkeypatch, tmp_path):
    """T-197: a rim scuff the second look cannot see is dropped; one it sees stays; no frame → kept as it was."""
    from core import llm
    (tmp_path / "v").mkdir()
    for n in ("far.jpg", "close.jpg"):
        (tmp_path / "v" / n).write_bytes(b"x")
    asked = []

    def fake(prompt, imagenes=None, **k):
        asked.append(prompt)
        return {"real": "close" in imagenes[0], "motivo": "m"}

    monkeypatch.setattr(llm, "pedir_json", fake)
    monkeypatch.delenv("RODI_N5_SIN_VERIFICAR", raising=False)
    dets = [d("llanta_trasera_izquierda", 4, "llanta_rascada", frame="frames/v/far.jpg"),
            d("llanta_delantera_derecha", 48, "llanta_rascada", frame="frames/v/close.jpg"),
            d("llanta_trasera_derecha", 29, "llanta_rascada")]
    out = pp.limpiar(dets, frames_dir=tmp_path)
    assert [x["pieza"] for x in out] == ["llanta_delantera_derecha", "llanta_trasera_derecha"]
    assert len(asked) == 2 and all("tapacubos" in a for a in asked)   # the rim question, not the dent one

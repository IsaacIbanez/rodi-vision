"""Tests for nivel5/cache_demo.py (T-128): no network, no real videos."""
import json

from nivel5 import cache_demo as cd


def _bundle(tmp_path):
    b = tmp_path / "bundle"
    (b / "llm").mkdir(parents=True)
    (b / "frames" / "abc").mkdir(parents=True)
    (b / "llm" / "h1.txt").write_text("new", encoding="utf-8")
    (b / "llm" / "h2.txt").write_text("new", encoding="utf-8")
    (b / "frames" / "abc" / "000060.jpg").write_bytes(b"jpg")
    return b


def test_import_copies_and_never_overwrites(tmp_path):
    b = _bundle(tmp_path)
    llm_dir, frames = tmp_path / "cache_llm", tmp_path / "cache_frames"
    llm_dir.mkdir()
    (llm_dir / "h1.txt").write_text("mine", encoding="utf-8")
    s = cd.import_(b, llm_dir, frames)
    assert s["llm_new"] == 1 and s["llm_kept"] == 1 and s["frames_new"] == 1
    assert (llm_dir / "h1.txt").read_text(encoding="utf-8") == "mine"
    assert (frames / "abc" / "muestras" / "000060.jpg").read_bytes() == b"jpg"
    assert cd.import_(b, llm_dir, frames)["frames_kept"] == 1


def test_check_says_stale_when_an_answer_is_missing(tmp_path):
    rec = {"a.mp4": {"hits": ["h1"], "misses": [], "damages": 2},
           "b.mp4": {"hits": ["h2"], "misses": ["h3"], "damages": 0}}
    ok, lines = cd.check(rec, bundle=tmp_path)
    assert not ok and any("STALE" in x for x in lines) and lines[0].startswith("a.mp4: OK")
    ok, _ = cd.check({"a.mp4": rec["a.mp4"]}, bundle=tmp_path)
    assert ok


def test_record_logs_hits_and_misses_without_calling_the_model(tmp_path, monkeypatch):
    from core import llm
    from nivel5 import api
    monkeypatch.setattr(llm, "DIR_CACHE", tmp_path / "llm")
    img = tmp_path / "f.jpg"
    img.write_bytes(b"frame")
    (tmp_path / "v.mp4").write_bytes(b"video")
    llm._guardar_cache(llm._huella("gemini", llm.MODELO_GEMINI, "cached", [img], "json=True;t=0.0"), '{"a": 1}')

    def fake_detectar(path, *a, **k):
        assert llm.pedir_json("cached", imagenes=[img]) == {"a": 1}
        try:
            llm.pedir_json("not cached", imagenes=[img])
        except llm.LLMError:
            pass
        return {"danos": [{"pieza": "techo"}]}

    monkeypatch.setattr(api, "detectar", fake_detectar)
    monkeypatch.setattr(api, "_id_video", lambda p: "vid")
    rec = cd.record(videos=("v.mp4",), videos_dir=tmp_path)["v.mp4"]
    assert len(rec["hits"]) == 1 and len(rec["misses"]) == 1 and rec["damages"] == 1
    assert llm._PROVEEDORES["gemini"][0].__name__ != "blocked"   # restored


def test_manifest_of_the_committed_bundle_is_complete():
    m = cd.BUNDLE / "manifest.json"
    if not m.exists():
        return
    man = json.loads(m.read_text(encoding="utf-8"))
    assert set(man["videos"]) == set(cd.VIDEOS)
    for v in man["videos"].values():
        assert not v["misses"]
        assert all((cd.BUNDLE / "llm" / f"{h}.txt").exists() for h in v["hits"])


def test_check_requires_a_complete_analysis(tmp_path):
    rec = {"a.mp4": {"hits": ["h1"], "misses": [], "damages": 0, "analisis": "parcial"}}
    ok, lines = cd.check(rec, bundle=tmp_path)
    assert not ok and "analisis parcial" in lines[0]

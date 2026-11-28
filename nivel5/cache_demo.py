"""Level 5 demo cache bundle (T-128): Rodi's 5 videos answer in seconds with no quota and no key.

`core.llm` caches every answer in data/cache/llm/<fingerprint>.txt, where the fingerprint covers provider + model +
prompt + the bytes of every file sent. For a video, detectar() sends the video itself and batches of sampled frames
(data/cache/nivel5/<video id>/muestras/*.jpg); limpiar() sends one saved frame per dent/knock. The cache and the
frames live outside git, so a fresh demo laptop starts cold. This module moves exactly what detectar() needs:

    py -3 -m nivel5.cache_demo export     # on a machine whose cache has the answers: NO new LLM calls
    py -3 -m nivel5.cache_demo import     # on the demo laptop: copy into data/cache (never overwrites)
    py -3 -m nivel5.cache_demo check      # dry run of detectar() on the 5 videos: hits / misses → OK or STALE

The sampled frames go in the bundle too: their JPEG bytes are part of the fingerprint and may differ with another
OpenCV build. The per-damage evidence frames are rewritten on every run, so the reflection check (limpiar) only
hits the cache when OpenCV produces the same bytes; if it misses, the damage is kept as is (nothing breaks).
`check` is the stale test: if `nivel5/api.py` changes its prompt, batches or sampling, fingerprints change and the
misses are reported loudly.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VIDEOS_DIR = ROOT / "data/rodi/nivel5"
VIDEOS = ("angel.mp4", "bea.mp4", "elisenda.mp4", "jordi.mp4", "sergi.mp4")
BUNDLE = ROOT / "data/rodi/nivel5/cache_demo"
CACHE_LLM = ROOT / "data/cache/llm"
CACHE_FRAMES = ROOT / "data/cache/nivel5"


class _NoCalls(Exception):
    pass


def record(videos=VIDEOS, videos_dir: Path = VIDEOS_DIR) -> dict:
    """Runs detectar() on each video with every real model call blocked; returns, per video, the cache entries it
    read (hits), the fingerprints it could not find (misses), its sampled frames and the number of damages."""
    from core import llm
    from nivel5 import api

    lock = threading.Lock()
    seen: dict[str, list] = {"hits": [], "misses": []}
    real_read = llm._leer_cache

    def read(h):
        r = real_read(h)
        with lock:
            seen["hits" if r is not None else "misses"].append(h)
        return r

    def blocked(*_a, **_k):
        raise llm.LLMError("cache_demo: real model calls are blocked")

    saved = (llm._leer_cache, dict(llm._PROVEEDORES), os.environ.get("GEMINI_API_KEY"), os.environ.get("RODI_LLM_CACHE"))
    llm._leer_cache = read
    llm._PROVEEDORES = {k: (blocked, v[1]) for k, v in llm._PROVEEDORES.items()}
    if not os.environ.get("GEMINI_API_KEY"):  # so the parallel pre-run of the checks (api.py) runs too
        os.environ["GEMINI_API_KEY"] = "cache-demo-no-calls"
    os.environ["RODI_LLM_CACHE"] = "1"
    out = {}
    try:
        for v in videos:
            path = Path(videos_dir) / v
            if not path.is_file():
                out[v] = {"error": "video not found"}
                continue
            seen["hits"], seen["misses"] = [], []
            res = api.detectar(str(path))
            vid = api._id_video(path)
            frames = sorted((CACHE_FRAMES / vid / "muestras").glob("*.jpg"))
            out[v] = {"id": vid, "hits": sorted(set(seen["hits"])), "misses": sorted(set(seen["misses"])),
                      "frames": {f.name: hashlib.sha256(f.read_bytes()).hexdigest()[:16]
                                 for f in frames if not f.stem.endswith("_m")},
                      "damages": len(res.get("danos", [])), "analisis": res.get("analisis")}
    finally:
        llm._leer_cache, llm._PROVEEDORES = saved[0], saved[1]
        for k, val in (("GEMINI_API_KEY", saved[2]), ("RODI_LLM_CACHE", saved[3])):
            if val is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = val
    return out


def _git(*args) -> str:
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception:  # noqa: BLE001
        return ""


def export(bundle: Path = BUNDLE, rec: dict | None = None) -> dict:
    """Copies the cache entries and sampled frames that detectar() reads into `bundle` + manifest.json."""
    from core import llm
    rec = rec if rec is not None else record()
    (bundle / "llm").mkdir(parents=True, exist_ok=True)
    for v, r in rec.items():
        for h in r.get("hits", []):
            shutil.copy2(CACHE_LLM / f"{h}.txt", bundle / "llm" / f"{h}.txt")
        if r.get("id"):
            dst = bundle / "frames" / r["id"]
            dst.mkdir(parents=True, exist_ok=True)
            for name in r.get("frames", {}):
                shutil.copy2(CACHE_FRAMES / r["id"] / "muestras" / name, dst / name)
    try:
        import cv2
        cv = cv2.__version__
    except Exception:  # noqa: BLE001
        cv = None
    manifest = {"commit_api": _git("log", "-1", "--format=%h", "--", "nivel5/api.py"),
                "commit_llm": _git("log", "-1", "--format=%h", "--", "core/llm.py"),
                "model": llm.MODELO_GEMINI, "opencv": cv, "videos": rec}
    (bundle / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return manifest


def import_(bundle: Path = BUNDLE, cache_llm: Path = CACHE_LLM, cache_frames: Path = CACHE_FRAMES) -> dict:
    """Copies the bundle into the local cache. Never overwrites an existing entry or frame; counts them."""
    stats = {"llm_new": 0, "llm_kept": 0, "frames_new": 0, "frames_kept": 0, "frames_different": 0}
    cache_llm.mkdir(parents=True, exist_ok=True)
    for f in sorted((bundle / "llm").glob("*.txt")):
        dst = cache_llm / f.name
        if dst.exists():
            stats["llm_kept"] += 1
        else:
            shutil.copy2(f, dst)
            stats["llm_new"] += 1
    for d in sorted(p for p in (bundle / "frames").glob("*") if p.is_dir()):
        out = cache_frames / d.name / "muestras"
        out.mkdir(parents=True, exist_ok=True)
        for f in sorted(d.glob("*.jpg")):
            dst = out / f.name
            if not dst.exists():
                shutil.copy2(f, dst)
                stats["frames_new"] += 1
            elif dst.read_bytes() == f.read_bytes():
                stats["frames_kept"] += 1
            else:
                stats["frames_different"] += 1
    return stats


def check(rec: dict | None = None, bundle: Path = BUNDLE) -> tuple[bool, list[str]]:
    """(ok, report lines). STALE when detectar() needs a fingerprint the cache does not have."""
    rec = rec if rec is not None else record()
    lines, ok = [], True
    man = {}
    if (bundle / "manifest.json").exists():
        man = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
        now = _git("log", "-1", "--format=%h", "--", "nivel5/api.py")
        if man.get("commit_api") and now and now != man["commit_api"]:
            lines.append(f"note: nivel5/api.py is at {now}, the bundle was exported at {man['commit_api']}")
    for v, r in rec.items():
        if r.get("error"):
            ok = False
            lines.append(f"{v}: {r['error']}")
            continue
        complete = r.get("analisis") in (None, "completo")   # D-037: empty danos means "no damage" only if completo
        state = "OK" if not r["misses"] and complete else "STALE"
        ok &= not r["misses"] and complete
        lines.append(f"{v}: {state} — {len(r['hits'])} cached answers, {len(r['misses'])} missing, "
                     f"{r['damages']} damages, analisis {r.get('analisis') or '?'}")
    lines.append("ALL OK: /api/n5 answers these videos from the cache, no key or quota needed" if ok else
                 "STALE: some answers are missing (prompt/batches/frames changed?) — those parts need the model")
    return ok, lines


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv[0] if argv else "check"
    os.chdir(ROOT)
    if cmd == "export":
        rec = record()
        man = export(rec=rec)
        miss = sum(len(r.get("misses", [])) for r in rec.values())
        print(f"Exported {sum(len(r.get('hits', [])) for r in rec.values())} answers + frames of "
              f"{len(rec)} videos to {BUNDLE} (api.py {man['commit_api']}, model {man['model']}); missing: {miss}")
        for v, r in rec.items():
            print(f"  {v}: {len(r.get('hits', []))} hits, {len(r.get('misses', []))} misses, {r.get('damages')} damages")
        return 0 if miss == 0 else 1
    if cmd == "import":
        print("Imported:", import_())
        return 0
    if cmd == "check":
        ok, lines = check()
        print("\n".join(lines))
        return 0 if ok else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())

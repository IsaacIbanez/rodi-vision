"""Rodi Vision backend (FastAPI). It ONLY calls levelX/api.py (nivelX.api, D-005).

    uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

Endpoints (answer = JSON contract of each level, docs/CONTRATOS.md):
    GET  /api/salud                       which levels are real and which are simulated
    POST /api/n1   JSON {"texto": "..."}                       → tyre data
    POST /api/n2   multipart imagen=<image>                    → tyre data
    POST /api/n3   multipart imagenes[]=<1-3>, posicion=DI     → tread depth
                   (+ testigo=<wear-indicator photo>, testigo_estria, capturas_xr, apoyado — optional)
    POST /api/n4   JSON <vehicle>                              → report
    POST /api/n5   multipart video=<video>                     → {"danos": [...]}
    GET  /api/trabajo/{id}                → state of a job launched with asincrono=1 (n2, n3, n5; D-017)

If `nivelX/api.py` does not exist yet, the endpoint returns a simulated answer with `"_simulado": true` so the
app can move on. If it exists and fails → HTTP 500 with {"error", "avisos"}. If the answer breaks the contract,
`avisos_contrato` is added. Serves the built app (`app/dist`) at `/` if present.
User-facing texts (`avisos`) stay in Spanish (D-028: UI text is ca/es); JSON keys and routes are the contract.
"""
from __future__ import annotations

import importlib
import inspect
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import traceback
import uuid
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable, Optional

from fastapi import Body, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import llm  # noqa: E402
from core.esquemas import POSICIONES, validar  # noqa: E402

FUNCTION_BY_LEVEL = {1: "interpretar", 2: "leer_flanco", 3: "medir", 4: "informe", 5: "detectar"}
UPLOAD_DIR = ROOT / "data" / "subidas"  # ignored by git
MAX_MB = 200
# T-144: the image levels (N2 OCR, N3 photo/scan) allocate hundreds of MB per call; several at once (the phone uploads
# each photo as soon as it is taken, D-017) pushed the peak past 3 GB. They run RODI_PESADOS at a time (default 1);
# N1/N4 and the N5 video (mostly waiting on the LLM) are not limited.
HEAVY_LEVELS = (2, 3)
_HEAVY = threading.BoundedSemaphore(max(1, int(os.environ.get("RODI_PESADOS", "1"))))

app = FastAPI(title="Rodi Vision", version="0.1")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


# ---------------------------------------------------------------- helpers

def _level_fn(level: int) -> Optional[Callable[..., Any]]:
    """nivelX.api.<function>, or None if the level does not exist yet (→ simulated answer)."""
    try:
        module = importlib.import_module(f"nivel{level}.api")
    except ModuleNotFoundError as e:
        if e.name in (f"nivel{level}", f"nivel{level}.api"):
            return None
        raise
    return getattr(module, FUNCTION_BY_LEVEL[level], None)


def _accepts(fn: Optional[Callable[..., Any]], param: str) -> bool:
    """True if the level function takes keyword `param` (older level code may not)."""
    try:
        return fn is not None and param in inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return False


def _compute(level: int, simulated: Callable[[], dict], *args: Any, **kw: Any) -> tuple[int, dict]:
    """(HTTP status, data) of the level. Never raises. `_fn` (keyword) replaces the level function (T-099)."""
    t0 = time.perf_counter()
    override = kw.pop("_fn", None)
    try:
        fn = override or _level_fn(level)
    except Exception as e:  # the module exists but does not import
        return _error(level, e, t0)
    if fn is None:
        data = simulated()
        data["_simulado"] = True
    else:
        try:
            if level in HEAVY_LEVELS:  # T-144: image levels one (or RODI_PESADOS) at a time → bounded peak RAM
                with _HEAVY:
                    data = fn(*args, **kw)
            else:
                data = fn(*args, **kw)
        except Exception as e:  # noqa: BLE001
            return _error(level, e, t0)
    data, problems = validar(level, data)
    data = dict(data)
    if problems:
        data["avisos_contrato"] = problems
    data["_segundos"] = round(time.perf_counter() - t0, 3)
    return 200, data


def _run(level: int, simulated: Callable[[], dict], *args: Any, **kw: Any) -> JSONResponse:
    status, data = _compute(level, simulated, *args, **kw)
    return JSONResponse(status_code=status, content=data)


def _error(level: int, e: Exception, t0: float) -> tuple[int, dict]:
    traceback.print_exc()
    return 500, {
        "error": f"{type(e).__name__}: {e}",
        "avisos": [f"El nivel {level} ha fallado; prueba de nuevo o introduce los datos a mano."],
        "_segundos": round(time.perf_counter() - t0, 3),
    }


# ---------------------------------------------------------------- background jobs (D-017)
# The phone uploads each photo as soon as it is taken and moves on; the laptop computes in parallel.
# The usual synchronous routes are unchanged; with `asincrono=1` they return {"id"} at once and
# GET /api/trabajo/{id} gives {"estado": "pendiente"|"hecho"|"error", "resultado": <level JSON>}.
WORKERS = int(os.environ.get("RODI_HILOS", "4"))
_POOL = ThreadPoolExecutor(max_workers=WORKERS, thread_name_prefix="rodi")
_JOBS: "OrderedDict[str, dict]" = OrderedDict()
_LOCK = threading.Lock()
MAX_JOBS = 500  # the oldest ones are forgotten


def _launch(level: int, simulated: Callable[[], dict], uploads: Optional["_Uploads"], *args: Any,
            **kw: Any) -> JSONResponse:
    job_id = uuid.uuid4().hex[:12]
    with _LOCK:
        _JOBS[job_id] = {"id": job_id, "nivel": level, "estado": "pendiente", "creado": time.time()}
        while len(_JOBS) > MAX_JOBS:
            _JOBS.popitem(last=False)

    def job() -> None:
        try:
            status, data = _compute(level, simulated, *args, **kw)
        finally:
            if uploads is not None:
                uploads.delete()
        with _LOCK:
            j = _JOBS.get(job_id)
            if j is not None:
                j.update(estado="hecho" if status == 200 else "error", codigo=status, resultado=data,
                         segundos=round(time.time() - j["creado"], 3))

    _POOL.submit(job)
    return JSONResponse(status_code=202, content={"id": job_id, "estado": "pendiente", "nivel": level,
                                                  "url": f"/api/trabajo/{job_id}"})


class _Uploads:
    """Stores the uploaded files in data/subidas/<uuid>/ and deletes them on exit."""

    def __init__(self) -> None:
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        self.dir = Path(tempfile.mkdtemp(prefix=uuid.uuid4().hex[:8] + "_", dir=UPLOAD_DIR))
        self._keep = False

    def save(self, upload: UploadFile, i: int = 0) -> str:
        suffix = Path(upload.filename or "").suffix.lower() or ".bin"
        target = self.dir / f"{i:02d}{suffix}"
        limit = MAX_MB * 1024 * 1024
        written = 0
        with target.open("wb") as f:  # T-144: the cap is checked while streaming, not after writing it all
            while chunk := upload.file.read(1024 * 1024):
                written += len(chunk)
                if written > limit:
                    f.close()
                    target.unlink(missing_ok=True)
                    raise HTTPException(413, f"File larger than {MAX_MB} MB")
                f.write(chunk)
        if written == 0:
            raise HTTPException(400, "Empty file")
        return str(target)

    def save_named(self, upload: UploadFile, stem: str) -> str:
        """Like `save`, keeping every suffix of the original name (".json.zz", ".ply"…) for format detection."""
        suffixes = "".join(Path(upload.filename or "").suffixes).lower() or ".bin"
        tmp = self.save(upload, 90)
        target = self.dir / f"{stem}{suffixes}"
        Path(tmp).replace(target)
        return str(target)

    def __enter__(self) -> "_Uploads":
        return self

    def __exit__(self, *exc: Any) -> None:
        if not self._keep:
            self.delete()

    def keep(self) -> "_Uploads":
        """Do not delete on leaving the `with`: the background job deletes them when it finishes."""
        self._keep = True
        return self

    def delete(self) -> None:
        shutil.rmtree(self.dir, ignore_errors=True)


# ---------------------------------------------------------------- simulated answers (shown in the app: Spanish)

def _sim_n12() -> dict:
    return {"ancho_mm": 205, "perfil_pct": 55, "construccion": "R", "llanta_pulgadas": 16,
            "indice_carga": 91, "carga_kg": 615, "codigo_velocidad": "V", "velocidad_kmh": 240,
            "dot": {"semana": 12, "anyo": 2021, "edad_anyos": 5.7}, "confianza": 0.5,
            "origen": "auto", "avisos": ["Respuesta simulada: el nivel aún no está conectado."]}


def _sim_n3(position: Optional[str]) -> dict:
    return {"posicion": position, "profundidad_mm": {"interior": 4.1, "centro": 4.4, "exterior": 3.9},
            "confianza": 0.5, "origen": "auto",
            "avisos": ["Respuesta simulada: el nivel aún no está conectado."]}


def _sim_n4(vehicle: dict) -> dict:
    return {"neumaticos": {p: {"min_mm": 3.9, "estado": "planificar", "edad_anyos": 5.7, "avisos": []}
                           for p in POSICIONES},
            "recomendaciones": [{"prioridad": "media", "codigo": "PLANIFICAR",
                                 "texto": "Planificar el cambio de neumáticos en los próximos meses."}],
            "resumen_cliente": "Informe simulado: el nivel 4 aún no está conectado."}


def _sim_n5() -> dict:
    return {"danos": [{"id": 1, "pieza": "paragolpes delantero", "lado": "delante", "tipo": "rayon",
                       "gravedad": "leve", "descripcion": "Simulado", "timestamp_s": 3.2, "confianza": 0.5}],
            "avisos": ["Respuesta simulada: el nivel aún no está conectado."]}


# ---------------------------------------------------------------- endpoints (routes and JSON keys = contract)

@app.get("/api/salud")
def salud() -> dict:
    levels = {}
    for n in FUNCTION_BY_LEVEL:
        try:
            levels[f"n{n}"] = "real" if _level_fn(n) else "simulado"
        except Exception as e:  # noqa: BLE001
            levels[f"n{n}"] = f"error: {type(e).__name__}: {e}"
    return {"ok": True, "niveles": levels,
            "gemini": llm.disponible("gemini"), "claude": llm.disponible("claude")}


@app.post("/api/n1")
def n1(cuerpo: dict = Body(..., examples=[{"texto": "205/55 R16 91V DOT 1221"}])) -> JSONResponse:
    text = cuerpo.get("texto")
    if not isinstance(text, str) or not text.strip():
        raise HTTPException(400, 'Missing "texto"')
    return _run(1, _sim_n12, text.strip())


@app.post("/api/n2")
def n2(imagen: UploadFile = File(...), motor: str = Form("auto"),
       asincrono: bool = Form(False)) -> JSONResponse:
    """motor: local (CPU OCR) | barato (Gemini Flash-Lite) | auto | completo (Gemini Flash) — D-014.
    asincrono=1 → 202 {"id"} and the result in GET /api/trabajo/{id} (D-017)."""
    if motor not in ("local", "barato", "auto", "completo"):
        raise HTTPException(400, "motor must be local, barato, auto or completo")
    with _Uploads() as up:
        path = up.save(imagen)
        args = (path, motor) if _accepts(_level_fn(2), "motor") else (path,)
        if asincrono:
            return _launch(2, _sim_n12, up.keep(), *args)
        return _run(2, _sim_n12, *args)


def _truedepth_fn(scan_path: str, level_fn: Optional[Callable[..., Any]]) -> Callable[..., dict]:
    """N3 from a Face ID / TrueDepth scan (T-099, D-035). Falls back to the photo method (wear indicator) when the
    scan resolves no groove and photos were sent. Never raises: a broken file gives null depths + a warning."""
    def measure(paths, position, **kw):
        try:
            from nivel3.profundidad_xr import medir_archivo
            out = medir_archivo(scan_path)
        except Exception as e:  # noqa: BLE001
            out = {"profundidad_mm": {z: None for z in ("interior", "centro", "exterior")}, "confianza": 0.0,
                   "origen": "auto", "metodo_usado": "truedepth",
                   "avisos": [f"No se pudo leer el escaneo 3D ({type(e).__name__}): repítelo o usa la foto del "
                              "testigo de desgaste."]}
        out["posicion"] = position
        out.setdefault("avisos", [])
        empty = all(v is None for v in (out.get("profundidad_mm") or {}).values())
        if empty and paths and level_fn is not None:
            alt = level_fn(paths, position, **kw)
            alt["avisos"] = out["avisos"][:1] + list(alt.get("avisos") or [])
            alt["metodo_respaldo"] = alt.get("metodo_usado") or "testigo"
            return alt
        return out
    return measure


@app.post("/api/n3")
def n3(imagenes_c: Optional[list[UploadFile]] = File(None, alias="imagenes[]"),
       imagenes: Optional[list[UploadFile]] = File(None),
       posicion: Optional[str] = Form(None), asincrono: bool = Form(False),
       testigo: Optional[UploadFile] = File(None), testigo_estria: Optional[str] = Form(None),
       capturas_xr: Optional[UploadFile] = File(None), apoyado: bool = Form(False),
       escaneo: Optional[UploadFile] = File(None)) -> JSONResponse:
    """testigo (optional, D-024/D-025): side photo of the wear indicator → the answer adds testigo_mm and
    dibujo_util_mm (cross-check). testigo_estria: interior|centro|exterior.
    capturas_xr (optional, T-064/D-029): the ToF depth JSON saved by escaneo.html. It is the main method; with it,
    photos are optional (the wear-indicator photo, if sent, is the fallback).
    apoyado (optional, T-084): the wear-indicator photo was taken with the phone resting on the tread.
    escaneo (optional, T-099/D-035): a Face ID / TrueDepth scan file (.ply/.obj/.xyz point cloud or the tof-ios
    .json.zz/.json.gz burst) → nivel3.profundidad_xr.medir_archivo. Main method when present; photos optional (the
    wear-indicator photo, if sent, is the fallback when the scan resolves no groove)."""
    photos = (imagenes_c or []) + (imagenes or [])  # accepts "imagenes[]" (contract) or "imagenes"
    xr = None
    if capturas_xr is not None and (capturas_xr.filename or "").strip():
        try:
            xr = json.loads(capturas_xr.file.read().decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise HTTPException(400, "capturas_xr is not valid JSON (escaneo.html → Desar)")
    has_scan = escaneo is not None and bool((escaneo.filename or "").strip())
    if not (0 if (xr is not None or has_scan) else 1) <= len(photos) <= 3:
        raise HTTPException(400, "Send 1 to 3 photos (or the depth scan in capturas_xr)")
    position = (posicion or "").upper() or None
    if position is not None and position not in POSICIONES:
        raise HTTPException(400, f"posicion must be one of {POSICIONES}")
    groove = (testigo_estria or "").strip().lower() or None
    if groove is not None and groove not in ("interior", "centro", "exterior"):
        raise HTTPException(400, "testigo_estria must be interior, centro or exterior")
    has_indicator = testigo is not None and bool((testigo.filename or "").strip())
    with _Uploads() as up:
        paths = [up.save(f, i) for i, f in enumerate(photos)]
        fn = _level_fn(3)
        kw: dict = {}
        if has_indicator and (_accepts(fn, "testigo") or (xr is not None and _accepts(fn, "capturas_xr"))):
            kw.update(testigo=up.save(testigo, 9), testigo_estria=groove)
        if xr is not None and _accepts(fn, "capturas_xr"):
            kw["capturas_xr"] = xr
        if apoyado and _accepts(fn, "apoyado"):
            kw["apoyado"] = True
        if has_scan:
            kw["_fn"] = _truedepth_fn(up.save_named(escaneo, "escaneo"), fn)
        if asincrono:
            return _launch(3, lambda: _sim_n3(position), up.keep(), paths, position, **kw)
        return _run(3, lambda: _sim_n3(position), paths, position, **kw)


@app.post("/api/n4")
def n4(vehiculo: dict = Body(...)) -> JSONResponse:
    return _run(4, lambda: _sim_n4(vehiculo), vehiculo)


# T-156: 3D car with the damages pinned (nivel5.modelo3d, Track B "generico"), built per analysis with 0 LLM calls
# and served under /modelo3d/<video id>/ (modelo.glb, pines.json, frames/NN.jpg). Bounded: the oldest folders go.
_MODELS3D = ROOT / "data" / "cache" / "modelo3d"
MAX_MODELS3D = int(os.environ.get("RODI_MAX_MODELOS3D", "40"))


def _add_model3d(data: dict, video_path: str) -> None:
    """Adds the optional root field `modelo3d` {glb, pines, origen} to a Level 5 answer. Never raises: on any
    problem the field is omitted (one line in the log). Also for 0 damages (a clean car to rotate, ~60 KB)."""
    if not isinstance(data, dict) or data.get("_simulado") or data.get("analisis") == "no_disponible":
        return
    try:
        from nivel5.api import _id_video
        from nivel5.modelo3d import build
        vid = _id_video(Path(video_path))
        folder = _MODELS3D / vid
        folder.mkdir(parents=True, exist_ok=True)
        det = folder / "deteccion.json"
        det.write_text(json.dumps({k: v for k, v in data.items() if not k.startswith("_")}, ensure_ascii=False),
                       encoding="utf-8")
        doc = build(vid, str(det), video_path=video_path, out_dir=_MODELS3D)
        data["modelo3d"] = {"glb": f"modelo3d/{vid}/modelo.glb", "pines": f"modelo3d/{vid}/pines.json",
                            "origen": doc.get("origen", "generico")}
        olds = sorted((d for d in _MODELS3D.iterdir() if d.is_dir()), key=lambda d: d.stat().st_mtime)
        for d in olds[:max(0, len(olds) - MAX_MODELS3D)]:
            shutil.rmtree(d, ignore_errors=True)
    except Exception as e:  # noqa: BLE001 — the 3D view is optional
        print(f"[modelo3d] not built: {type(e).__name__}: {e}")


def _n5_with_model(fn: Callable[..., Any]) -> Callable[..., Any]:
    def run(path: str, *a: Any, **kw: Any) -> dict:
        data = fn(path, *a, **kw)
        _add_model3d(data, path)
        return data
    return run


@app.post("/api/n5")
def n5(video: UploadFile = File(...), asincrono: bool = Form(False)) -> JSONResponse:
    fn = _level_fn(5)
    kw = {"_fn": _n5_with_model(fn)} if fn is not None else {}
    with _Uploads() as up:
        path = up.save(video)
        if asincrono:
            return _launch(5, _sim_n5, up.keep(), path, **kw)
        return _run(5, _sim_n5, path, **kw)


@app.get("/api/trabajo/{ident}")
def trabajo(ident: str) -> JSONResponse:
    """State of a job launched with asincrono=1: pendiente → hecho | error (with `resultado`)."""
    with _LOCK:
        j = _JOBS.get(ident)
        j = dict(j) if j else None
    if j is None:
        raise HTTPException(404, "Unknown job (or already forgotten)")
    j.pop("creado", None)
    return JSONResponse(j)


# ---------------------------------------------------------------- Face ID scan drop box (Isaac, 2026-11-29)
# The web app's "Escaneig 3D (Face ID)" button opens the RodiDepth iPhone app with
# rodidepth://capturar?rueda=DI&subir=<origin>/api/escaneo/<token>. RodiDepth captures and POSTs the .json.zz here;
# the web app polls GET /api/escaneo/<token> until the Level 3 answer is ready (same job API as D-017).
_BUZON: "OrderedDict[str, str]" = OrderedDict()   # token → job id
MAX_BUZON = 200
_TOKEN_OK = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_")


def _check_token(token: str) -> str:
    if not 6 <= len(token) <= 64 or not set(token) <= _TOKEN_OK:
        raise HTTPException(400, "Invalid scan token")
    return token


@app.post("/api/escaneo/{token}")
def escaneo_subir(token: str, escaneo: UploadFile = File(...), posicion: Optional[str] = Form(None)) -> JSONResponse:
    """RodiDepth uploads the scan of one wheel here; it is measured in the background (Level 3, T-099 route)."""
    _check_token(token)
    position = (posicion or "").upper() or None
    if position is not None and position not in POSICIONES:
        position = None
    with _Uploads() as up:
        scan = up.save_named(escaneo, "escaneo")
        resp = _launch(3, lambda: _sim_n3(position), up.keep(), [], position,
                       _fn=_truedepth_fn(scan, _level_fn(3)))
    job_id = json.loads(resp.body)["id"]
    with _LOCK:
        _BUZON[token] = job_id
        while len(_BUZON) > MAX_BUZON:
            _BUZON.popitem(last=False)
    return JSONResponse({"ok": True, "id": job_id})


@app.get("/api/escaneo/{token}")
def escaneo_estado(token: str) -> JSONResponse:
    """{"estado": "esperando"} until RodiDepth uploads; then the job state of GET /api/trabajo/{id}."""
    _check_token(token)
    with _LOCK:
        job_id = _BUZON.get(token)
    if job_id is None:
        return JSONResponse({"estado": "esperando"})
    return trabajo(job_id)


@app.post("/api/n5/comparar")
def n5_comparar(cuerpo: dict = Body(...)) -> JSONResponse:
    """{"antes": <detectar>, "despues": <detectar>} → nivel5.api.comparar (Rodi extra: check-in / check-out)."""
    try:
        from nivel5.api import comparar
        return JSONResponse(comparar(cuerpo.get("antes") or {"danos": []}, cuerpo.get("despues") or {"danos": []}))
    except Exception as e:  # noqa: BLE001
        return JSONResponse({"nuevos": [], "avisos": [f"No se pudo comparar: {type(e).__name__}: {e}"]}, status_code=200)


def _process_memory_mb() -> dict:
    """Current and peak resident memory of this process in MB (T-144), {} if it cannot be read."""
    try:
        if sys.platform == "win32":
            import ctypes
            from ctypes import wintypes

            class _PMC(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                            ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t)] + \
                           [(f"_x{i}", ctypes.c_size_t) for i in range(6)]
            pmc = _PMC()
            pmc.cb = ctypes.sizeof(_PMC)
            k32, psapi = ctypes.WinDLL("kernel32"), ctypes.WinDLL("psapi")
            k32.GetCurrentProcess.restype = wintypes.HANDLE
            psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
            if psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb):
                return {"rss_mb": round(pmc.WorkingSetSize / 2**20), "pico_mb": round(pmc.PeakWorkingSetSize / 2**20)}
            return {}
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (2**20 if sys.platform == "darwin" else 2**10)
        rss = None
        try:  # Linux: current RSS from /proc
            rss = int(Path("/proc/self/statm").read_text().split()[1]) * os.sysconf("SC_PAGE_SIZE") / 2**20
        except (OSError, ValueError, IndexError):
            pass
        return {"rss_mb": round(rss) if rss else None, "pico_mb": round(peak)}
    except Exception:  # noqa: BLE001 — diagnostics never break the server
        return {}


def _folder_usage(folder: Path) -> dict:
    files = [p for p in folder.rglob("*") if p.is_file()] if folder.is_dir() else []
    return {"archivos": len(files), "mb": round(sum(p.stat().st_size for p in files) / 2**20, 1)}


@app.get("/api/diagnostico")
def diagnostico() -> dict:
    """Server health for the demo (T-144, not a level contract): memory, background jobs and the folders that
    grow with each reception. Read-only and cheap; `eval.smoke --endurance` uses it, also through a tunnel."""
    with _LOCK:
        states = [j.get("estado") for j in _JOBS.values()]
    return {
        "memoria": _process_memory_mb(),
        "trabajos": {"total": len(states), "pendientes": states.count("pendiente"), "max": MAX_JOBS},
        "hilos": threading.active_count(),
        "carpetas": {"subidas": _folder_usage(UPLOAD_DIR), "frames_n5": _folder_usage(ROOT / "data" / "cache" / "nivel5"),
                     "imagenes_n3": _folder_usage(ROOT / "data" / "cache" / "nivel3"),
                     "n3_normalizadas": _folder_usage(ROOT / "data" / "cache" / "n3")},
    }


# Damage frames of N5 (nivel5.api returns frame = "frames/<video_id>/<file>.jpg").
_FRAMES = ROOT / "data" / "cache" / "nivel5"
_FRAMES.mkdir(parents=True, exist_ok=True)
app.mount("/frames", StaticFiles(directory=_FRAMES, check_dir=False), name="frames")

_MODELS3D.mkdir(parents=True, exist_ok=True)
app.mount("/modelo3d", StaticFiles(directory=_MODELS3D, check_dir=False), name="modelo3d")

# Annotated N3 pictures (nivel3.api returns anotada = "n3/<file>.jpg", D-013).
_N3_PICTURES = ROOT / "data" / "cache" / "nivel3"
_N3_PICTURES.mkdir(parents=True, exist_ok=True)
app.mount("/n3", StaticFiles(directory=_N3_PICTURES, check_dir=False), name="n3")

# Built app (npm run build in app/). Mounted last so it does not shadow /api.
_DIST = ROOT / "app" / "dist"
if _DIST.is_dir():
    app.mount("/", StaticFiles(directory=_DIST, html=True), name="app")

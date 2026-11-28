"""Backend de Rodi Vision (FastAPI). Llama SOLO a nivelX.api (D-005).

    uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

Endpoints (respuesta = JSON del contrato de cada nivel, docs/CONTRATOS.md):
    GET  /api/salud                       qué niveles son reales y cuáles simulados
    POST /api/n1   JSON {"texto": "..."}                       → datos del neumático
    POST /api/n2   multipart imagen=<imagen>                   → datos del neumático
    POST /api/n3   multipart imagenes[]=<1-3>, posicion=DI     → profundidad
                   (+ testigo=<foto del testigo de desgaste>, testigo_estria — opcionales, D-024)
    POST /api/n4   JSON <vehículo>                             → informe
    POST /api/n5   multipart video=<vídeo>                     → {"danos": [...]}
    GET  /api/trabajo/{id}                → estado de un trabajo lanzado con asincrono=1 (n2, n3, n5; D-017)

Si `nivelX/api.py` aún no existe, el endpoint devuelve una respuesta simulada con
`"_simulado": true` para que la app pueda avanzar. Si existe y falla → HTTP 500 con
{"error", "avisos"}. Si la respuesta no cumple el contrato se añade `avisos_contrato`.
Sirve la app compilada (`app/dist`) en `/` si existe.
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
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
import traceback
import uuid
from pathlib import Path
from typing import Any, Callable, Optional

from fastapi import Body, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from core import llm  # noqa: E402
from core.esquemas import POSICIONES, validar  # noqa: E402

FUNCION_POR_NIVEL = {1: "interpretar", 2: "leer_flanco", 3: "medir", 4: "informe", 5: "detectar"}
DIR_SUBIDAS = RAIZ / "data" / "subidas"  # ignorado por git
MAX_MB = 200

app = FastAPI(title="Rodi Vision", version="0.1")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


# ---------------------------------------------------------------- utilidades

def _funcion(nivel: int) -> Optional[Callable[..., Any]]:
    """nivelX.api.<función> o None si el nivel aún no está (→ simulado)."""
    try:
        modulo = importlib.import_module(f"nivel{nivel}.api")
    except ModuleNotFoundError as e:
        if e.name in (f"nivel{nivel}", f"nivel{nivel}.api"):
            return None
        raise
    return getattr(modulo, FUNCION_POR_NIVEL[nivel], None)


def _calcular(nivel: int, simulado: Callable[[], dict], *args: Any, **kw: Any) -> tuple[int, dict]:
    """(código HTTP, datos) del nivel. Nunca lanza."""
    t0 = time.perf_counter()
    try:
        fn = _funcion(nivel)
    except Exception as e:  # el módulo existe pero no importa
        return _error(nivel, e, t0)
    if fn is None:
        datos = simulado()
        datos["_simulado"] = True
    else:
        try:
            datos = fn(*args, **kw)
        except Exception as e:  # noqa: BLE001
            return _error(nivel, e, t0)
    datos, problemas = validar(nivel, datos)
    datos = dict(datos)
    if problemas:
        datos["avisos_contrato"] = problemas
    datos["_segundos"] = round(time.perf_counter() - t0, 3)
    return 200, datos


def _ejecutar(nivel: int, simulado: Callable[[], dict], *args: Any, **kw: Any) -> JSONResponse:
    codigo, datos = _calcular(nivel, simulado, *args, **kw)
    return JSONResponse(status_code=codigo, content=datos)


def _error(nivel: int, e: Exception, t0: float) -> tuple[int, dict]:
    traceback.print_exc()
    return 500, {
        "error": f"{type(e).__name__}: {e}",
        "avisos": [f"El nivel {nivel} ha fallado; prueba de nuevo o introduce los datos a mano."],
        "_segundos": round(time.perf_counter() - t0, 3),
    }


# ---------------------------------------------------------------- trabajos en segundo plano (D-017)
# El móvil sube cada foto en cuanto la hace y sigue; el portátil calcula en paralelo.
# Las rutas síncronas de siempre siguen igual; con `asincrono=1` devuelven {"id"} al momento y
# GET /api/trabajo/{id} da {"estado": "pendiente"|"hecho"|"error", "resultado": <JSON del nivel>}.
HILOS = int(os.environ.get("RODI_HILOS", "4"))
_POOL = ThreadPoolExecutor(max_workers=HILOS, thread_name_prefix="rodi")
_TRABAJOS: "OrderedDict[str, dict]" = OrderedDict()
_CANDADO = threading.Lock()
MAX_TRABAJOS = 500  # se olvidan los más viejos


def _lanzar(nivel: int, simulado: Callable[[], dict], subidas: Optional["_Subidas"], *args: Any,
            **kw: Any) -> JSONResponse:
    ident = uuid.uuid4().hex[:12]
    with _CANDADO:
        _TRABAJOS[ident] = {"id": ident, "nivel": nivel, "estado": "pendiente", "creado": time.time()}
        while len(_TRABAJOS) > MAX_TRABAJOS:
            _TRABAJOS.popitem(last=False)

    def tarea() -> None:
        try:
            codigo, datos = _calcular(nivel, simulado, *args, **kw)
        finally:
            if subidas is not None:
                subidas.borrar()
        with _CANDADO:
            t = _TRABAJOS.get(ident)
            if t is not None:
                t.update(estado="hecho" if codigo == 200 else "error", codigo=codigo, resultado=datos,
                         segundos=round(time.time() - t["creado"], 3))

    _POOL.submit(tarea)
    return JSONResponse(status_code=202, content={"id": ident, "estado": "pendiente", "nivel": nivel,
                                                  "url": f"/api/trabajo/{ident}"})


class _Subidas:
    """Guarda los archivos subidos en data/subidas/<uuid>/ y los borra al salir."""

    def __init__(self) -> None:
        DIR_SUBIDAS.mkdir(parents=True, exist_ok=True)
        self.dir = Path(tempfile.mkdtemp(prefix=uuid.uuid4().hex[:8] + "_", dir=DIR_SUBIDAS))

    def guardar(self, archivo: UploadFile, i: int = 0) -> str:
        sufijo = Path(archivo.filename or "").suffix.lower() or ".bin"
        destino = self.dir / f"{i:02d}{sufijo}"
        with destino.open("wb") as f:
            shutil.copyfileobj(archivo.file, f, length=1024 * 1024)
        if destino.stat().st_size > MAX_MB * 1024 * 1024:
            raise HTTPException(413, f"Archivo de más de {MAX_MB} MB")
        if destino.stat().st_size == 0:
            raise HTTPException(400, "Archivo vacío")
        return str(destino)

    def __enter__(self) -> "_Subidas":
        return self

    def __exit__(self, *exc: Any) -> None:
        if not getattr(self, "_conservar", False):
            self.borrar()

    def conservar(self) -> "_Subidas":
        """No borrar al salir del `with`: el trabajo en segundo plano las borra al acabar."""
        self._conservar = True
        return self

    def borrar(self) -> None:
        shutil.rmtree(self.dir, ignore_errors=True)


# ---------------------------------------------------------------- respuestas simuladas

def _sim_n12() -> dict:
    return {"ancho_mm": 205, "perfil_pct": 55, "construccion": "R", "llanta_pulgadas": 16,
            "indice_carga": 91, "carga_kg": 615, "codigo_velocidad": "V", "velocidad_kmh": 240,
            "dot": {"semana": 12, "anyo": 2021, "edad_anyos": 5.7}, "confianza": 0.5,
            "origen": "auto", "avisos": ["Respuesta simulada: el nivel aún no está conectado."]}


def _sim_n3(posicion: Optional[str]) -> dict:
    return {"posicion": posicion, "profundidad_mm": {"interior": 4.1, "centro": 4.4, "exterior": 3.9},
            "confianza": 0.5, "origen": "auto",
            "avisos": ["Respuesta simulada: el nivel aún no está conectado."]}


def _sim_n4(vehiculo: dict) -> dict:
    return {"neumaticos": {p: {"min_mm": 3.9, "estado": "planificar", "edad_anyos": 5.7, "avisos": []}
                           for p in POSICIONES},
            "recomendaciones": [{"prioridad": "media", "codigo": "PLANIFICAR",
                                 "texto": "Planificar el cambio de neumáticos en los próximos meses."}],
            "resumen_cliente": "Informe simulado: el nivel 4 aún no está conectado."}


def _sim_n5() -> dict:
    return {"danos": [{"id": 1, "pieza": "paragolpes delantero", "lado": "delante", "tipo": "rayon",
                       "gravedad": "leve", "descripcion": "Simulado", "timestamp_s": 3.2, "confianza": 0.5}],
            "avisos": ["Respuesta simulada: el nivel aún no está conectado."]}


# ---------------------------------------------------------------- endpoints

@app.get("/api/salud")
def salud() -> dict:
    niveles = {}
    for n in FUNCION_POR_NIVEL:
        try:
            niveles[f"n{n}"] = "real" if _funcion(n) else "simulado"
        except Exception as e:  # noqa: BLE001
            niveles[f"n{n}"] = f"error: {type(e).__name__}: {e}"
    return {"ok": True, "niveles": niveles,
            "gemini": llm.disponible("gemini"), "claude": llm.disponible("claude")}


@app.post("/api/n1")
def n1(cuerpo: dict = Body(..., examples=[{"texto": "205/55 R16 91V DOT 1221"}])) -> JSONResponse:
    texto = cuerpo.get("texto")
    if not isinstance(texto, str) or not texto.strip():
        raise HTTPException(400, 'Falta "texto"')
    return _ejecutar(1, _sim_n12, texto.strip())


@app.post("/api/n2")
def n2(imagen: UploadFile = File(...), motor: str = Form("auto"),
       asincrono: bool = Form(False)) -> JSONResponse:
    """motor: local (OCR en CPU) | barato (Gemini Flash-Lite) | auto | completo (Gemini Flash) — D-014.
    asincrono=1 → 202 {"id"} y el resultado en GET /api/trabajo/{id} (D-017)."""
    if motor not in ("local", "barato", "auto", "completo"):
        raise HTTPException(400, "motor debe ser local, barato, auto o completo")
    with _Subidas() as s:
        ruta = s.guardar(imagen)
        fn = _funcion(2)
        try:
            acepta_motor = fn is not None and "motor" in inspect.signature(fn).parameters
        except (TypeError, ValueError):
            acepta_motor = False
        args = (ruta, motor) if acepta_motor else (ruta,)
        if asincrono:
            return _lanzar(2, _sim_n12, s.conservar(), *args)
        return _ejecutar(2, _sim_n12, *args)


@app.post("/api/n3")
def n3(imagenes_c: Optional[list[UploadFile]] = File(None, alias="imagenes[]"),
       imagenes: Optional[list[UploadFile]] = File(None),
       posicion: Optional[str] = Form(None), asincrono: bool = Form(False),
       testigo: Optional[UploadFile] = File(None), testigo_estria: Optional[str] = Form(None),
       capturas_xr: Optional[UploadFile] = File(None), apoyado: bool = Form(False)) -> JSONResponse:
    """testigo (opcional, D-024/D-025): foto de lado del surco con el testigo de desgaste → la respuesta
    añade testigo_mm y dibujo_util_mm (comprobación cruzada). testigo_estria: interior|centro|exterior.
    capturas_xr (optional, T-064/D-029): the ToF depth JSON saved by escaneo.html. It is the main method; with it,
    photos are optional (the wear-indicator photo, if sent, is the fallback).
    apoyado (optional, T-084): the wear-indicator photo was taken with the phone resting on the tread."""
    fotos = (imagenes_c or []) + (imagenes or [])  # acepta "imagenes[]" (contrato) o "imagenes"
    xr = None
    if capturas_xr is not None and (capturas_xr.filename or "").strip():
        try:
            xr = json.loads(capturas_xr.file.read().decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise HTTPException(400, "capturas_xr no es un JSON válido (escaneo.html → Desar)")
    if not (0 if xr is not None else 1) <= len(fotos) <= 3:
        raise HTTPException(400, "Manda entre 1 y 3 fotos (o el escaneo de profundidad en capturas_xr)")
    posicion = (posicion or "").upper() or None
    if posicion is not None and posicion not in POSICIONES:
        raise HTTPException(400, f"posicion debe ser una de {POSICIONES}")
    testigo_estria = (testigo_estria or "").strip().lower() or None
    if testigo_estria is not None and testigo_estria not in ("interior", "centro", "exterior"):
        raise HTTPException(400, "testigo_estria debe ser interior, centro o exterior")
    with _Subidas() as s:
        rutas = [s.guardar(f, i) for i, f in enumerate(fotos)]
        kw: dict = {}
        if testigo is not None and (testigo.filename or "").strip():
            fn = _funcion(3)
            try:
                acepta = fn is not None and "testigo" in inspect.signature(fn).parameters
            except (TypeError, ValueError):
                acepta = False
            if acepta:
                kw = {"testigo": s.guardar(testigo, 9), "testigo_estria": testigo_estria}
        if xr is not None:
            fn = _funcion(3)
            try:
                if fn is not None and "capturas_xr" in inspect.signature(fn).parameters:
                    kw["capturas_xr"] = xr
                    if testigo is not None and (testigo.filename or "").strip() and "testigo" not in kw:
                        kw.update(testigo=s.guardar(testigo, 9), testigo_estria=testigo_estria)
            except (TypeError, ValueError):
                pass
        if apoyado:
            fn = _funcion(3)
            try:
                if fn is not None and "apoyado" in inspect.signature(fn).parameters:
                    kw["apoyado"] = True
            except (TypeError, ValueError):
                pass
        if asincrono:
            return _lanzar(3, lambda: _sim_n3(posicion), s.conservar(), rutas, posicion, **kw)
        return _ejecutar(3, lambda: _sim_n3(posicion), rutas, posicion, **kw)


@app.post("/api/n4")
def n4(vehiculo: dict = Body(...)) -> JSONResponse:
    return _ejecutar(4, lambda: _sim_n4(vehiculo), vehiculo)


@app.post("/api/n5")
def n5(video: UploadFile = File(...), asincrono: bool = Form(False)) -> JSONResponse:
    with _Subidas() as s:
        ruta = s.guardar(video)
        if asincrono:
            return _lanzar(5, _sim_n5, s.conservar(), ruta)
        return _ejecutar(5, _sim_n5, ruta)


@app.get("/api/trabajo/{ident}")
def trabajo(ident: str) -> JSONResponse:
    """Estado de un trabajo lanzado con asincrono=1: pendiente → hecho | error (con `resultado`)."""
    with _CANDADO:
        t = _TRABAJOS.get(ident)
        t = dict(t) if t else None
    if t is None:
        raise HTTPException(404, "Trabajo desconocido (o ya olvidado)")
    t.pop("creado", None)
    return JSONResponse(t)


@app.post("/api/n5/comparar")
def n5_comparar(cuerpo: dict = Body(...)) -> JSONResponse:
    """{"antes": <detectar>, "despues": <detectar>} → nivel5.api.comparar (extra de Rodi: entrada/salida)."""
    try:
        from nivel5.api import comparar
        return JSONResponse(comparar(cuerpo.get("antes") or {"danos": []}, cuerpo.get("despues") or {"danos": []}))
    except Exception as e:  # noqa: BLE001
        return JSONResponse({"nuevos": [], "avisos": [f"No se pudo comparar: {type(e).__name__}: {e}"]}, status_code=200)


# Fotogramas de los daños del N5 (nivel5.api devuelve frame = "frames/<id_video>/<archivo>.jpg").
_FRAMES = RAIZ / "data" / "cache" / "nivel5"
_FRAMES.mkdir(parents=True, exist_ok=True)
app.mount("/frames", StaticFiles(directory=_FRAMES, check_dir=False), name="frames")

# Imágenes anotadas del N3 (nivel3.api devuelve anotada = "n3/<archivo>.jpg", D-013).
_ANOTADAS_N3 = RAIZ / "data" / "cache" / "nivel3"
_ANOTADAS_N3.mkdir(parents=True, exist_ok=True)
app.mount("/n3", StaticFiles(directory=_ANOTADAS_N3, check_dir=False), name="n3")

# App compilada (npm run build en app/). Montada al final para no tapar /api.
_DIST = RAIZ / "app" / "dist"
if _DIST.is_dir():
    app.mount("/", StaticFiles(directory=_DIST, html=True), name="app")

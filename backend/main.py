"""Backend de Rodi Vision (FastAPI). Llama SOLO a nivelX.api (D-005).

    uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

Endpoints (respuesta = JSON del contrato de cada nivel, docs/CONTRATOS.md):
    GET  /api/salud                       qué niveles son reales y cuáles simulados
    POST /api/n1   JSON {"texto": "..."}                       → datos del neumático
    POST /api/n2   multipart imagen=<imagen>                   → datos del neumático
    POST /api/n3   multipart imagenes[]=<1-3>, posicion=DI     → profundidad
    POST /api/n4   JSON <vehículo>                             → informe
    POST /api/n5   multipart video=<vídeo>                     → {"danos": [...]}

Si `nivelX/api.py` aún no existe, el endpoint devuelve una respuesta simulada con
`"_simulado": true` para que la app pueda avanzar. Si existe y falla → HTTP 500 con
{"error", "avisos"}. Si la respuesta no cumple el contrato se añade `avisos_contrato`.
Sirve la app compilada (`app/dist`) en `/` si existe.
"""
from __future__ import annotations

import importlib
import shutil
import sys
import tempfile
import inspect
import time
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


def _ejecutar(nivel: int, simulado: Callable[[], dict], *args: Any) -> JSONResponse:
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
            datos = fn(*args)
        except Exception as e:  # noqa: BLE001
            return _error(nivel, e, t0)
    datos, problemas = validar(nivel, datos)
    datos = dict(datos)
    if problemas:
        datos["avisos_contrato"] = problemas
    datos["_segundos"] = round(time.perf_counter() - t0, 3)
    return JSONResponse(datos)


def _error(nivel: int, e: Exception, t0: float) -> JSONResponse:
    traceback.print_exc()
    return JSONResponse(status_code=500, content={
        "error": f"{type(e).__name__}: {e}",
        "avisos": [f"El nivel {nivel} ha fallado; prueba de nuevo o introduce los datos a mano."],
        "_segundos": round(time.perf_counter() - t0, 3),
    })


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
def n2(imagen: UploadFile = File(...), motor: str = Form("auto")) -> JSONResponse:
    """motor: local (OCR en CPU) | barato (Gemini Flash-Lite) | auto | completo (Gemini Flash) — D-014."""
    if motor not in ("local", "barato", "auto", "completo"):
        raise HTTPException(400, "motor debe ser local, barato, auto o completo")
    with _Subidas() as s:
        ruta = s.guardar(imagen)
        fn = _funcion(2)
        try:
            acepta_motor = fn is not None and "motor" in inspect.signature(fn).parameters
        except (TypeError, ValueError):
            acepta_motor = False
        if acepta_motor:
            return _ejecutar(2, _sim_n12, ruta, motor)
        return _ejecutar(2, _sim_n12, ruta)


@app.post("/api/n3")
def n3(imagenes_c: Optional[list[UploadFile]] = File(None, alias="imagenes[]"),
       imagenes: Optional[list[UploadFile]] = File(None),
       posicion: Optional[str] = Form(None)) -> JSONResponse:
    fotos = (imagenes_c or []) + (imagenes or [])  # acepta "imagenes[]" (contrato) o "imagenes"
    if not 1 <= len(fotos) <= 3:
        raise HTTPException(400, "Manda entre 1 y 3 fotos")
    posicion = (posicion or "").upper() or None
    if posicion is not None and posicion not in POSICIONES:
        raise HTTPException(400, f"posicion debe ser una de {POSICIONES}")
    with _Subidas() as s:
        rutas = [s.guardar(f, i) for i, f in enumerate(fotos)]
        return _ejecutar(3, lambda: _sim_n3(posicion), rutas, posicion)


@app.post("/api/n4")
def n4(vehiculo: dict = Body(...)) -> JSONResponse:
    return _ejecutar(4, lambda: _sim_n4(vehiculo), vehiculo)


@app.post("/api/n5")
def n5(video: UploadFile = File(...)) -> JSONResponse:
    with _Subidas() as s:
        return _ejecutar(5, _sim_n5, s.guardar(video))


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

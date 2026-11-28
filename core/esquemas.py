"""Esquemas pydantic de docs/CONTRATOS.md (BORRADOR v2, D-005).

Uso típico (backend y eval/corregir.py):
    from core.esquemas import validar
    datos, errores = validar(1, nivel1.api.interpretar("205/55 R16 91V"))

Los modelos aceptan campos extra (extra="allow") para no romper a nadie mientras el
contrato sea borrador; `validar` nunca lanza: devuelve la lista de errores.
Cambiar un contrato = /decision + /mensaje todos (y actualizar este archivo: dueño orq).
"""
from __future__ import annotations

from typing import Literal, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, ValidationError

Posicion = Literal["DI", "DD", "TI", "TD"]
POSICIONES: tuple[str, ...] = ("DI", "DD", "TI", "TD")
Zona = Literal["interior", "centro", "exterior"]
ZONAS: tuple[str, ...] = ("interior", "centro", "exterior")
Origen = Literal["auto", "manual"]
Numero = Union[int, float]


class _Base(BaseModel):
    model_config = ConfigDict(extra="allow")


class _ConConfianza(_Base):
    confianza: Optional[float] = Field(default=None, ge=0, le=1)
    origen: Origen = "auto"
    avisos: list[str] = Field(default_factory=list)


# ---------- Niveles 1 y 2: datos del neumático ----------
class Dot(_Base):
    semana: Optional[int] = Field(default=None, ge=1, le=53)
    anyo: Optional[int] = None
    edad_anyos: Optional[Numero] = None


class DatosNeumatico(_ConConfianza):
    ancho_mm: Optional[int] = None
    perfil_pct: Optional[int] = None
    construccion: Optional[str] = None
    llanta_pulgadas: Optional[Numero] = None
    indice_carga: Optional[int] = None
    carga_kg: Optional[int] = None
    codigo_velocidad: Optional[str] = None
    velocidad_kmh: Optional[int] = None
    dot: Optional[Dot] = None
    texto_leido: Optional[str] = None


# ---------- Nivel 3: profundidad ----------
class ProfundidadZonas(_Base):
    interior: Optional[float] = None
    centro: Optional[float] = None
    exterior: Optional[float] = None


class Profundidad(_ConConfianza):
    posicion: Optional[Posicion] = None
    profundidad_mm: ProfundidadZonas = Field(default_factory=ProfundidadZonas)


# ---------- Nivel 4: informe ----------
Estado = Literal["ilegal", "cambiar", "planificar", "correcto"]


class EstadoNeumatico(_Base):
    min_mm: Optional[float] = None
    estado: Optional[Estado] = None
    edad_anyos: Optional[Numero] = None
    avisos: list[str] = Field(default_factory=list)


class Recomendacion(_Base):
    prioridad: Literal["alta", "media", "baja"]
    codigo: str
    texto: str


class Informe(_Base):
    neumaticos: dict[Posicion, EstadoNeumatico] = Field(default_factory=dict)
    recomendaciones: list[Recomendacion] = Field(default_factory=list)
    resumen_cliente: str = ""


# ---------- Nivel 5: daños ----------
class Dano(_Base):
    id: int
    pieza: str
    lado: Optional[Literal["delante", "detras", "izquierda", "derecha"]] = None
    tipo: Literal["rayon", "golpe", "abolladura", "rotura", "llanta_rascada", "picotazo", "pintura", "optica_opaca", "falta_pieza", "otro"] = "otro"
    gravedad: Optional[Literal["leve", "media", "grave"]] = None
    descripcion: Optional[str] = None
    timestamp_s: Optional[float] = None
    frame: Optional[str] = None
    confianza: Optional[float] = Field(default=None, ge=0, le=1)


class Danos(_Base):
    danos: list[Dano] = Field(default_factory=list)
    avisos: list[str] = Field(default_factory=list)


ESQUEMA_POR_NIVEL: dict[int, type[_Base]] = {
    1: DatosNeumatico,
    2: DatosNeumatico,
    3: Profundidad,
    4: Informe,
    5: Danos,
}


def validar(nivel: int, datos: object) -> tuple[dict, list[str]]:
    """Valida `datos` contra el contrato del nivel. Nunca lanza.

    Devuelve (datos_normalizados, errores). Si no valida, devuelve los datos tal cual
    (si son un dict) y la lista de errores legibles.
    """
    modelo = ESQUEMA_POR_NIVEL.get(nivel)
    if modelo is None:
        return (datos if isinstance(datos, dict) else {}), [f"nivel {nivel} desconocido"]
    if not isinstance(datos, dict):
        return {}, [f"se esperaba un dict y llegó {type(datos).__name__}"]
    try:
        return modelo.model_validate(datos).model_dump(mode="json"), []
    except ValidationError as e:
        errores = [f"{'.'.join(str(p) for p in err['loc']) or '(raíz)'}: {err['msg']}" for err in e.errors()]
        return datos, errores


# ---------- Tablas compartidas ----------
def estado_profundidad(mm: Optional[float]) -> Optional[str]:
    """Semáforo de Rodi: < 1,6 ilegal · 1,6–3 cambiar · 3–4 planificar · > 4 correcto."""
    if mm is None:
        return None
    if mm < 1.6:
        return "ilegal"
    if mm < 3:
        return "cambiar"
    if mm <= 4:
        return "planificar"
    return "correcto"

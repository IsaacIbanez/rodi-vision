"""Level 5 precision post-processing (T-108): `limpiar(danos)` cleans the damage list of `nivel5.api.detectar`.

The audit of Rodi's videos (data/rodi/nivel5/auditoria/, T-103/T-107) showed where precision is lost:
1. **Names**: one canonical part name (synonyms mapped) and the side consistent with the part name.
2. **Duplicates**: the same physical damage reported twice — same part and side a few seconds apart, or on two
   adjacent parts of the same side (jordi's missing hubcap as `llanta_delantera_izquierda` AND `aleta_delantera_…`).
3. **Reflections / water**: dents and knocks read from reflections or drops on glossy paint (all 5 true false
   positives). Each dent/knock gets a second look at its frame: one cheap Flash-Lite call (D-021), cached by
   `core.llm`; local first (D-032): if there is no key or no frame, the detection is kept as it was.
4. **Rim scuffs nobody can see** (T-197): `llanta_rascada` read on a wheel that is far, dark or blurred (3 of the
   4 rim reports on elisenda were "not discernible" in the audit; 3 more on Isaac's street car at night). Same
   second look with its own question: are the marks on the rim edge clearly visible in this frame?

Pure function, does not touch `nivel5/api.py`. Hook (one line at the end of `detectar`):
    from nivel5.postproceso import limpiar;  resultado["danos"] = limpiar(resultado["danos"])
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

FRAMES_DIR = Path(__file__).resolve().parents[1] / "data" / "cache" / "nivel5"  # absolute, independent of the CWD (T-145)
DUP_SECONDS = 3.0
DUP_SECONDS_MISSING_PART = 6.0   # a missing hubcap/cap is seen for several seconds while walking past
CHECK_TYPES = ("abolladura", "golpe")
RIM_TYPES = ("llanta_rascada",)
VERIFIED_TYPES = CHECK_TYPES + RIM_TYPES   # every type that gets a second look at its frame
SYNONYMS = (("paragolpes", "parachoques"), ("guardabarros", "aleta"), ("espejo", "retrovisor"),
            ("luna_delantera", "parabrisas"), ("porton", "maletero"), ("ventanilla", "cristal"),
            ("rueda", "llanta"), ("talonera", "estribo"), ("tapa_maletero", "maletero"))
# Parts next to each other on the same side: one damage at the border is often reported on both.
_ADJ = [("aleta_delantera", "llanta_delantera"), ("aleta_delantera", "puerta_delantera"),
        ("puerta_delantera", "puerta_trasera"), ("puerta_trasera", "aleta_trasera"),
        ("aleta_trasera", "llanta_trasera"), ("aleta_trasera", "parachoques_trasero"),
        ("aleta_delantera", "parachoques_delantero")]
_SEVERITY = {"leve": 0, "media": 1, "grave": 2}

PROMPT_CHECK = (
    "Eres perito de un taller. En esta foto de un coche, mira la pieza «{pieza}». Alguien ha marcado ahí un "
    "«{tipo}» ({descripcion}). ¿Hay una DEFORMACIÓN REAL de la chapa (abolladura, golpe, pieza hundida o rota)? "
    "Responde que NO si solo son reflejos del entorno en la pintura, gotas de agua, suciedad, sombras, la forma "
    "o el diseño de la carrocería, o si la pieza no se ve bien. Responde SOLO JSON: "
    '{{"real": true|false, "seguro": 0-1, "motivo": "texto corto"}}')
PROMPT_CHECK_RIM = (
    "Eres perito de un taller. En esta foto de un coche, mira la rueda «{pieza}». Alguien ha marcado ahí "
    "«llanta rascada» ({descripcion}). ¿Se VEN con claridad rozaduras, arañazos o mordiscos de bordillo en el "
    "borde de la llanta o del tapacubos? Responde que NO si la rueda se ve de lejos, oscura o borrosa y no se "
    "distinguen marcas concretas, o si solo son suciedad, polvo de freno, reflejos, sombras o el diseño de la "
    "llanta o del tapacubos. Responde SOLO JSON: "
    '{{"real": true|false, "seguro": 0-1, "motivo": "texto corto"}}')


def _base(part: str) -> str:
    """'puerta_trasera_izquierda' -> 'puerta_trasera'."""
    for s in ("_izquierda", "_derecha", "_izquierdo", "_derecho"):
        if part.endswith(s):
            return part[: -len(s)]
    return part


def canonical(part: str) -> str:
    p = (part or "otro").strip().lower().replace(" ", "_")
    for a, b in SYNONYMS:
        p = p.replace(a, b)
    return p


def _side_from_part(part: str, side: Optional[str]) -> Optional[str]:
    if part.endswith(("_izquierda", "_izquierdo")):
        return "izquierda"
    if part.endswith(("_derecha", "_derecho")):
        return "derecha"
    return side


def _t(d: dict) -> float:
    for k in ("timestamp_s", "t_ini"):
        try:
            if d.get(k) is not None:
                return float(d[k])
        except (TypeError, ValueError):
            pass
    return -1.0


def _same_damage(a: dict, b: dict) -> bool:
    if a.get("lado") != b.get("lado"):
        return False
    window = DUP_SECONDS_MISSING_PART if "falta_pieza" in (a.get("tipo"), b.get("tipo")) else DUP_SECONDS
    if abs(_t(a) - _t(b)) > window:
        return False
    pa, pb = _base(a["pieza"]), _base(b["pieza"])
    if "otro" in (pa, pb):
        return False  # unknown parts are never merged (nivel5.api rule)
    if pa == pb:
        return True
    adjacent = (pa, pb) in _ADJ or (pb, pa) in _ADJ
    return adjacent and (a.get("tipo") == b.get("tipo"))


def _merge(keep: dict, other: dict) -> dict:
    """Keeps the most confident report; times span both; severity is the worst; `vistas` add up."""
    best, rest = (keep, other) if (keep.get("confianza") or 0) >= (other.get("confianza") or 0) else (other, keep)
    out = dict(best)
    ts = [x for x in (_t(keep), _t(other)) if x >= 0]
    if ts:
        out["t_ini"], out["t_fin"] = min(ts), max(max(ts), float(best.get("t_fin") or 0))
    if _SEVERITY.get(rest.get("gravedad"), -1) > _SEVERITY.get(out.get("gravedad"), -1):
        out["gravedad"] = rest["gravedad"]
    out["vistas"] = int(keep.get("vistas") or 1) + int(other.get("vistas") or 1)
    if "alternativa" not in out:  # see limpiar(): the surface damage a rejected dent would take with it
        if rest.get("alternativa"):
            out["alternativa"] = rest["alternativa"]
        elif out.get("tipo") in CHECK_TYPES and rest.get("tipo") not in (*CHECK_TYPES, "otro", None):
            out["alternativa"] = {k: rest.get(k) for k in ("tipo", "gravedad", "descripcion", "zona", "confianza",
                                                           "seguridad", "timestamp_s")}
    out.setdefault("fusionado_con", []).append(rest["pieza"])
    return out


def _frame_path(d: dict, frames_dir: Path) -> Optional[Path]:
    fr = d.get("frame") or ""
    if not fr:
        return None
    p = frames_dir / fr.split("frames/", 1)[-1]
    return p if p.is_file() else None


def _looks_real(d: dict, frames_dir: Path) -> Optional[bool]:
    """Second look at the frame of a dent/knock or of a rim scuff. None = could not check (kept)."""
    if os.environ.get("RODI_N5_SIN_VERIFICAR") == "1":
        return None
    frame = _frame_path(d, frames_dir)
    if frame is None:
        return None
    try:
        # No key check here: a cached answer (demo bundle, T-128) works without a key; without key and
        # without cache, pedir_json raises at once → None (the detection is kept).
        from core import llm
        prompt = PROMPT_CHECK_RIM if d.get("tipo") in RIM_TYPES else PROMPT_CHECK
        r = llm.pedir_json(prompt.format(pieza=d["pieza"].replace("_", " "), tipo=d.get("tipo"),
                                         descripcion=d.get("descripcion") or "sin descripción"),
                           imagenes=[str(frame)])
        if isinstance(r, dict) and isinstance(r.get("real"), bool):
            d["verificacion"] = r.get("motivo") or ""
            return r["real"]
    except Exception:  # noqa: BLE001 — the check is optional; never lose a detection because of it
        return None
    return None


def limpiar(danos: list[dict], frames_dir: Path | str = FRAMES_DIR, verificar: bool = True) -> list[dict]:
    """Canonical names → duplicate merge → second look at dents, knocks (reflection / water?) and rim scuffs
    (clearly visible?). Never raises."""
    frames_dir = Path(frames_dir)
    items = []
    for d in danos or []:
        if not isinstance(d, dict):
            continue
        d = dict(d)
        d["pieza"] = canonical(d.get("pieza"))
        d["lado"] = _side_from_part(d["pieza"], d.get("lado"))
        items.append(d)
    merged: list[dict] = []   # original order is kept (the app lists damages as the model reported them)
    for d in items:
        for i, m in enumerate(merged):
            if _same_damage(m, d):
                merged[i] = _merge(m, d)
                break
        else:
            merged.append(d)
    out = []
    for d in merged:
        alt = d.pop("alternativa", None)
        if verificar and d.get("tipo") in VERIFIED_TYPES and _looks_real(d, frames_dir) is False:
            if not alt:
                continue  # reflection / water / design, not a deformation — or rim marks nobody can see
            # T-197: the dent was not real, but a scrape / paint damage of the same part had been merged into it
            d.update({k: v for k, v in alt.items() if v is not None})
        out.append(d)
    for i, d in enumerate(out, 1):
        d["id"] = i
    return out

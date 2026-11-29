"""Level 2: sidewall photo -> tyre data.

    from nivel2.api import leer_flanco
    leer_flanco("data/propio/nivel2/flanco1.jpg")

1. Crop to the tyre (dark rubber blob, Hough as fallback) so the text gets more pixels.
2. Engines (D-014, D-032 local-first): the local OCR first; the cloud vision LLM (core.llm) only as a
   fallback: read A = colour crop with the normal prompt; read B = enhanced crop (CLAHE) with a
   "character by character" prompt; if A and B disagree, read C (sidewall unwrapped to polar) breaks the tie.
3. Every read goes through nivel1.api.interpretar (validation). Field-group vote.
4. Real `confianza`: high when everything agrees and the parser validates, low on disagreements.
Never raises on a bad photo: null fields + warnings (`avisos`, user-facing, kept in Spanish).
"""
from __future__ import annotations

import os
import re
import threading
import time
from collections import Counter
from pathlib import Path
from typing import Optional

from core import llm
from nivel1.api import interpretar
from nivel2 import preproceso

# LLM prompts: kept verbatim (changing them changes the model's behaviour; D-028 phase 1 = no behaviour change).
_FORMAT = """Devuelve solo JSON:
{"medida": str|null, "servicio": str|null, "dot_completo": str|null, "dot_fecha": str|null,
 "marcas": [str], "marca_modelo": str|null, "dudas": [str]}
- medida: ej. "205/55 R16" (también "225/45 ZR17", "215/65 R16C")
- servicio: índice de carga + código de velocidad, ej. "91V" o "109/107T"
- dot_completo: todo el código que sigue a "DOT", ej. "DOT EJ8J 3RT1 3423"
- dot_fecha: SOLO los 4 dígitos finales del DOT (semana+año, ej. "3423"); suele estar en un
  óvalo aparte. Si no se ve, null.
- marcas: XL, M+S, RunFlat/RFT, 3PMSF... solo si aparecen
- dudas: lo que no se lee con seguridad, EN CASTELLANO y en pocas palabras (ej. "último dígito del DOT
  dudoso"); no lo pongas en los otros campos"""

PROMPT_A = f"""Eres un experto en neumáticos. La foto muestra el flanco de un neumático.
Transcribe EXACTAMENTE los códigos grabados en la goma. No inventes ni completes nada que no
se lea: es mejor null que un valor supuesto. El texto sigue la curva del neumático.
{_FORMAT}"""

PROMPT_B = f"""Imagen en blanco y negro realzada del flanco de un neumático (letras en relieve).
Lee carácter a carácter los códigos grabados, comprobando cada dígito (0/8, 1/7, 3/8, 5/6 se
confunden con facilidad). No supongas valores habituales: solo lo que se ve.
{_FORMAT}"""

PROMPT_C = f"""Imagen del flanco de un neumático "desenrollado": la corona circular se ha
convertido en dos franjas horizontales que se solapan un poco (arriba 0-225°, abajo
180-405°). El texto puede estar
girado o invertido. Transcribe los códigos grabados sin inventar nada.
{_FORMAT}"""

# T-185: DOT-only second pass. The images are enlarged tiles of the unwrapped sidewall (preproceso.teselas_dot).
PROMPT_DOT = """Las imágenes son franjas consecutivas (se solapan) del flanco de un neumático "desenrollado", ampliadas (texto en relieve, negro sobre negro; puede estar al derecho o invertido).
Busca SOLO el código DOT: las letras "DOT", después 2 o 3 grupos de letras y números y al final 4 dígitos = semana (01-53) + año (2 cifras), que suelen ir dentro de un óvalo. Puede verse en una o en dos franjas.
Lee los 4 dígitos de la fecha uno a uno (0/8/6/9, 1/7, 2/7, 3/8, 4/1/0 se confunden en la goma). Si los grupos intermedios no se leen pero la fecha sí, da la fecha. Si en ninguna franja hay código DOT o sus 4 dígitos finales no se ven, devuelve null: no inventes ni supongas.
Devuelve solo JSON: {"dot_completo": str|null, "dot_fecha": str|null, "franja": int|null, "seguro": true|false}"""

# T-185: size + service second pass. The images are overlapping pieces of the whole full-resolution photo
# (preproceso.teselas_foto): no wheel detection involved, so it also works when the crop or the circle is wrong.
PROMPT_TESELAS = f"""Las imágenes son trozos que se solapan (de izquierda a derecha y de arriba abajo) de UNA foto de una rueda de coche, ampliados. El texto grabado en el flanco del neumático (negro sobre negro, en relieve) sigue la curva de la rueda: puede estar girado o invertido.
Transcribe EXACTAMENTE los códigos grabados en la goma: la MEDIDA (ej. 205/55 R16), el índice de carga y código de velocidad que la siguen (ej. 91V) y el código DOT. Comprueba cada dígito (0/8, 1/7, 3/8, 5/6 se confunden). No inventes ni completes nada que no se lea: es mejor null que un valor supuesto.
{_FORMAT}"""

FIELDS = ("ancho_mm", "perfil_pct", "construccion", "llanta_pulgadas", "indice_carga",
          "carga_kg", "codigo_velocidad", "velocidad_kmh", "dot")
# Fields voted together (if the size matches, its parts match).
GROUPS = {
    "medida": ("ancho_mm", "perfil_pct", "construccion", "llanta_pulgadas"),
    "servicio": ("indice_carga", "carga_kg", "codigo_velocidad", "velocidad_kmh"),
    "dot": ("dot",),
}


def _text(read: dict) -> str:
    """Text for the N1 parser from an LLM read (or from the local OCR)."""
    if read.get("texto_libre") is not None:
        return read["texto_libre"]
    parts = [read.get("medida"), read.get("servicio"), *(read.get("marcas") or [])]
    date = _date_digits(read)
    if date:
        parts.append(f"DOT {date}")
    return " ".join(str(p) for p in parts if p)


def _date_digits(read: dict) -> Optional[str]:
    """The 4 date digits: `dot_fecha`, or the last 4 digits of `dot_completo`."""
    for c in (read.get("dot_fecha"), read.get("dot_completo"), read.get("dot")):
        if c:
            m = re.findall(r"(?<!\d)(\d{4})(?!\d)", str(c))
            if m:
                return m[-1]
    return None


# Cap per LLM call (T-034). On the free tier, when rate-limited, core.llm retries with growing waits and one read
# can take minutes. Past the cap we carry on without that read (in `auto` the local OCR decides); the call finishes
# in the background and lands in core.llm's cache.
LLM_TIMEOUT_S = float(os.getenv("RODI_N2_TOPE_LLM_S", "20"))


def _with_timeout(fn, seconds: float):
    res: dict = {}

    def run():
        try:
            res["v"] = fn()
        except Exception as e:  # noqa: BLE001
            res["e"] = e
    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    thread.join(seconds)
    if thread.is_alive():
        raise TimeoutError(f"the LLM takes longer than {seconds:.0f} s")
    if "e" in res:
        raise res["e"]
    return res["v"]


def _read(path: Path, prompt: str, provider: str, model: Optional[str], teselas: bool = True):
    """One read -> (read dict, None) or (None, error name). Never raises."""
    if provider == "local":  # no-API engine (D-010/D-032): OCR on the laptop, by n3
        try:
            from nivel2 import ocr_local
            r = ocr_local.leer(path) if teselas else ocr_local.leer(path, teselas=False)
            return {"texto_libre": r.get("texto") or "", "dudas": r.get("avisos") or [],
                    "conf_ocr": r.get("confianza")}, None
        except Exception as e:  # noqa: BLE001
            return None, type(e).__name__
    try:
        read = _with_timeout(lambda: llm.pedir_json(prompt, imagenes=[path], proveedor=provider,
                                                    modelo=model), LLM_TIMEOUT_S)
        if not isinstance(read, dict):
            raise llm.LLMError("the answer is not a JSON object")
        return read, None
    except Exception as e:  # bad photo, no key, quota... -> never raises
        return None, type(e).__name__


def _parse(read: dict) -> dict:
    """Read text -> n3's post-processing (typical OCR/LLM confusions) -> N1 parser."""
    text = _text(read)
    try:
        from nivel2.postproceso import corregir
        text = corregir(text)
    except Exception:  # noqa: BLE001 — if post-processing fails, use the text as is
        pass
    return interpretar(text)


def _group_value(parsed: dict, group: str):
    v = tuple(parsed.get(c) for c in GROUPS[group])
    if group == "dot":
        d = parsed.get("dot")
        return (d["semana"], d["anyo"]) if d else None
    return v if all(x is not None for x in v[:2]) else None


def _vote(reads: list[tuple[dict, dict]]) -> tuple[dict, dict]:
    """reads = [(llm_read, parsed)]. Returns (winner per group, agreement per group).

    agreement (contract values): "unanime" | "mayoria" | "uno" (only one read saw it) | "empate" | "nada"
    """
    chosen, agreement = {}, {}
    for g in GROUPS:
        votes = [(_group_value(p, g), p) for _, p in reads]
        valid = [(v, p) for v, p in votes if v is not None]
        if not valid:
            chosen[g], agreement[g] = None, "nada"
            continue
        count = Counter(v for v, _ in valid)
        (top, n), *rest = count.most_common()
        tie = bool(rest) and rest[0][1] == n
        chosen[g] = next(p for v, p in valid if v == top)  # the first read (A) wins a tie
        if len(count) == 1:
            agreement[g] = "unanime" if n >= 2 else "uno"
        else:
            agreement[g] = "empate" if tie else "mayoria"
    return chosen, agreement


_WEIGHT = {"unanime": 1.0, "mayoria": 0.75, "uno": 0.6, "empate": 0.4, "nada": 0.0}

ENGINES = ("local", "barato", "auto", "completo")
CHEAP_MODEL = os.getenv("RODI_MODELO_BARATO", "gemini-3.5-flash-lite")
# ESTIMATED cost per call (1 image ~1,300 input tokens + ~200 output tokens).
COST_PER_CALL_EUR = {"lite": 0.0002, "flash": 0.0008, "otro": 0.002}
AUTO_THRESHOLD = 0.7
# D-039 (Isaac, 2026-11-29; replaces D-032 for Level 2 only): with a key, `auto` reads EVERY photo with the local
# OCR and the cheap model at the same time and votes (T-027: 86 % of fields on Didac's 14 real photos vs 65 % local
# only). RODI_N2_CONFIRM=0 goes back to local-first (cloud only when the local read does not validate). Without key,
# quota or network the local read is the answer, labelled in `respaldo_local`.
CONFIRM = os.getenv("RODI_N2_CONFIRM", "1") == "1"
# T-165: image side sent to the model. 1024 px read 55/80 fields vs 53/80 at 1600 px on the 14 real photos with
# gemini-3.5-flash-lite (fewer tokens, ~2 s per call).
LADO_LLM = int(os.getenv("RODI_N2_LADO_LLM", "4000"))
# T-181 (Isaac, after testing on his phone): ONE full-resolution photo of the whole wheel. The wheel crop keeps the
# photo's resolution (it used to be cut to 2000 px, the model's copy to 1024 px): on the 14 real whole-wheel photos
# (4000 px originals) the model read 60/80 fields on the full-res crop vs 55/80 at 1024 px, same time per call.
LADO_RECORTE = int(os.getenv("RODI_N2_LADO_RECORTE", "4000"))
_RESPALDO = {"LLMNoDisponible": "sin_clave", "TimeoutError": "tiempo"}
_MSG_RESPALDO = {  # user-facing (Spanish, D-028)
    "sin_clave": "Lectura solo local: no hay clave de la IA en la nube",
    "tiempo": "Lectura solo local: la IA en la nube no ha respondido a tiempo",
    "sin_respuesta": "Lectura solo local: la IA en la nube no responde (sin red o sin cuota)",
}


def _llm_img(path: Path) -> Path:
    """Copy of `path` with its longest side ≤ LADO_LLM px for the model call (T-165); the same bytes every time,
    so core.llm's disk cache keeps working."""
    try:
        import cv2
        img = preproceso._load(path)
        if img is None:
            return path
        h, w = img.shape[:2]
        e = LADO_LLM / max(h, w)
        if e >= 1:
            return path
        out = preproceso._target(path, f"llm{LADO_LLM}")
        if not out.exists():
            small = cv2.resize(img, (int(w * e), int(h * e)), interpolation=cv2.INTER_AREA)
            cv2.imwrite(str(out), small, [cv2.IMWRITE_JPEG_QUALITY, 90])
        return out
    except Exception:  # noqa: BLE001 — resizing is an optimisation, never a failure
        return path


def _cost(model: Optional[str], calls: int) -> float:
    m = (model or llm.MODELO_GEMINI).lower()
    k = "lite" if "lite" in m else "flash" if "flash" in m else "otro"
    return round(COST_PER_CALL_EUR[k] * calls, 5)


def _local_reads(path: Path, teselas: bool = True) -> tuple[list, list]:
    """The local OCR already tries its own variants (crop, CLAHE, raking light, polar):
    a single call with the tyre crop (~2-9 s on CPU). teselas=False skips its x2 tiled pass (T-194)."""
    # local leg: crop at 2000 px (T-155 tuned the OCR passes for it; at full res it read 48/80 instead of 52/80)
    read, err = _read(preproceso.recortar(path) or path, PROMPT_A, "local", None, teselas)
    if read is None:
        return [], [err]
    return [(read, _parse(read))], []


def _llm_reads(path: Path, provider: str, model: Optional[str],
               tie_break: bool) -> tuple[list, list, int]:
    """Reads A (crop) and B (CLAHE); C (unwrapped) if they disagree. -> (reads, errors, calls)"""
    crop = preproceso.recortar(path, lado_max=LADO_RECORTE) or path
    enhanced = preproceso.realzar(crop, lado_max=LADO_RECORTE) or crop
    crop, enhanced = _llm_img(Path(crop)), _llm_img(Path(enhanced))
    reads, errors, calls = [], [], 0
    for img, prompt in ((crop, PROMPT_A), (enhanced, PROMPT_B)):
        read, err = _read(img, prompt, provider, model)
        calls += 1
        if read is not None:
            reads.append((read, _parse(read)))
        else:
            errors.append(err)
            if err == "TimeoutError":
                return reads, errors, calls  # if one call is slow, the next ones will be too: stop waiting
    need_c = (len(reads) == 1 or
              (len(reads) == 2 and any(a in ("empate", "uno", "nada") for a in _vote(reads)[1].values())))
    if tie_break and need_c:
        polar = preproceso.desenrollar(path)
        if polar:
            read, err = _read(polar, PROMPT_C, provider, model)
            calls += 1
            if read is not None:
                reads.append((read, _parse(read)))
    return reads, errors, calls



# T-194: latency. The sequential `auto` chain was local OCR -> B -> C -> DOT/size pass, each model call uploading a
# 1-6 MB image: 27 s/photo on Didac's laptop. With RODI_N2_PARALELO=1 (default) reads A, B and C start together with
# the local OCR, and the second passes start as soon as the model reads are in. The DECISIONS are the same as the
# sequential path (same reads, same order local, A, B, C, C only used when A and B disagree, a pass only used when the
# final vote leaves its group unsettled); only B and C are paid for on photos where local and A already agree.
PARALELO = os.getenv("RODI_N2_PARALELO", "1") == "1"
GRACIA_S = float(os.getenv("RODI_N2_GRACIA_S", "3"))


def _start(fn) -> tuple[threading.Thread, dict]:
    box: dict = {}

    def run():
        try:
            box["v"] = fn()
        except Exception as e:  # noqa: BLE001
            box["e"] = e
    th = threading.Thread(target=run, daemon=True)
    th.start()
    return th, box


def _need_c(model_reads: list) -> bool:
    """Same rule as `_llm_reads`: C breaks the tie when only one of A/B read or they disagree."""
    return len(model_reads) == 1 or (
        len(model_reads) == 2 and any(a in ("empate", "uno", "nada") for a in _vote(model_reads)[1].values()))

# T-185: when the normal reads do not settle the DOT date ("nada", "uno", "empate"), the cheap model reads it again
# on full-resolution tiles of the sidewall: ONE more call with the 5 tiles as 5 images (5 calls in parallel ran into
# the requests-per-minute limit and past the time cap). RODI_N2_DOT=0 switches it off.
DOT_PASS = os.getenv("RODI_N2_DOT", "1") == "1"
DOT_PASS_MAX_AGE = 12  # years
_MSG_DOT = {  # user-facing (Spanish, D-028)
    "no_encontrado": "No se ve la fecha DOT en esta foto (puede estar en la otra cara del neumático): haz una foto "
                     "de cerca del código DOT o introdúcela a mano",
    "dudoso": "Fecha DOT dudosa: haz una foto de cerca del código DOT para confirmarla",
}


def _dot_read(path: Path, model: Optional[str]) -> tuple[Optional[tuple[dict, dict]], int]:
    """DOT-only read of the sidewall tiles -> ((read, parsed) or None, calls made). The date must be 4 digits the
    model is sure of and valid for the N1 rules (week 01-53, not in the future). Never raises."""
    try:
        tiles = preproceso.teselas_dot(path)
    except Exception:  # noqa: BLE001
        tiles = []
    if not tiles:
        return None, 0
    try:
        r = _with_timeout(lambda: llm.pedir_json(PROMPT_DOT, imagenes=tiles, proveedor="gemini", modelo=model),
                          LLM_TIMEOUT_S)
    except Exception:  # noqa: BLE001 — no key, quota, timeout, bad answer: no DOT pass
        return None, 1
    if isinstance(r, list) and r and isinstance(r[0], dict):
        r = r[0]
    if not isinstance(r, dict) or r.get("seguro") is False or not _date_digits(r):
        return None, 1
    read = {"dot_completo": r.get("dot_completo"), "dot_fecha": _date_digits(r), "pase_dot": True}
    parsed = _parse(read)
    return ((read, parsed) if parsed.get("dot") else None), 1


def _tile_read(path: Path, model: Optional[str]) -> tuple[Optional[tuple[dict, dict]], int]:
    """Size + service read of the whole photo cut into enlarged pieces -> ((read, parsed) or None, calls made).
    Its DOT is dropped on purpose: at this scale it repeats the misread of the normal reads (0920 for 0924) and
    would wrongly "confirm" it; the DOT has its own pass (`_dot_read`). Never raises."""
    try:
        tiles = preproceso.teselas_foto(path)
    except Exception:  # noqa: BLE001
        tiles = []
    if not tiles:
        return None, 0
    try:
        r = _with_timeout(lambda: llm.pedir_json(PROMPT_TESELAS, imagenes=tiles, proveedor="gemini", modelo=model),
                          LLM_TIMEOUT_S)
    except Exception:  # noqa: BLE001 — no key, quota, timeout, bad answer: no tile pass
        return None, 1
    if isinstance(r, list) and r and isinstance(r[0], dict):
        r = r[0]
    if not isinstance(r, dict):
        return None, 1
    read = {**r, "dot_completo": None, "dot_fecha": None, "dot": None, "pase_teselas": True}
    parsed = _parse(read)
    if _group_value(parsed, "medida") is None and _group_value(parsed, "servicio") is None:
        return None, 1
    return (read, parsed), 1


_UNSETTLED = ("nada", "uno", "empate")


def _compose(reads: list, local_only: bool, dot_override: Optional[tuple[dict, dict]] = None,
             size_override: Optional[tuple[dict, dict]] = None) -> dict:
    """Votes between reads and builds the contract response (without engine or cost). T-185 second passes on
    full-resolution tiles decide the groups the normal reads did not settle: `dot_override` the date,
    `size_override` the size and the load/speed."""
    chosen, agreement = _vote(reads)
    if size_override is not None:
        took = False
        for g in ("medida", "servicio"):
            v = _group_value(size_override[1], g)
            if v is not None and agreement[g] in _UNSETTLED:
                same = any(_group_value(p, g) == v for _, p in reads)
                chosen[g], agreement[g] = size_override[1], "mayoria" if same else "uno"
                took = True
        reads = ([size_override] + reads) if took else reads  # first: its text is the one shown
    if dot_override is not None:
        same = any(_group_value(p, "dot") == _group_value(dot_override[1], "dot") for _, p in reads)
        chosen["dot"], agreement["dot"] = dot_override[1], "mayoria" if same else "uno"
        reads = reads + [dot_override]
    out = interpretar("")
    out["avisos"] = []
    for g, fields in GROUPS.items():
        if chosen[g] is not None:
            for c in fields:
                out[c] = chosen[g].get(c)
            for extra in ("xl", "runflat", "ms", "zr", "indice_carga_doble"):
                if g != "dot" and extra in chosen[g]:
                    out[extra] = chosen[g][extra]

    # Text read: size+service · full DOT · date (last 4 digits) shown separately.
    base = next((r for r, _ in reads if r.get("medida") or r.get("servicio")), reads[0][0])
    size = " ".join(str(x) for x in (base.get("medida"), base.get("servicio"),
                                     *(base.get("marcas") or [])) if x)
    if not size:
        size = next((r["texto_libre"] for r, _ in reads if r.get("texto_libre")), "")
    dot_full = next((r.get("dot_completo") for r, _ in reads if r.get("dot_completo")), None)
    date = None
    for r, p in reads:
        if p.get("dot") and (p["dot"]["semana"], p["dot"]["anyo"]) == _group_value(out, "dot"):
            date = _date_digits(r) or f"{p['dot']['semana']:02d}{p['dot']['anyo'] % 100:02d}"
            break
    if date:  # the full code shown is the one of a read that carries the winning date (T-185)
        dot_full = next((r["dot_completo"] for r, _ in reads
                         if r.get("dot_completo") and _date_digits(r) == date), dot_full)
    out["texto_leido"] = " · ".join(x for x in (size, dot_full, f"fecha {date}" if date else None) if x) or None
    out["dot_completo"] = dot_full
    out["dot_fecha"] = date
    brand = next((r.get("marca_modelo") for r, _ in reads if r.get("marca_modelo")), None)
    if brand:
        out["marca_modelo"] = brand

    # User-facing warnings stay in Spanish (D-028 exception).
    names = {"medida": "la medida", "servicio": "carga/velocidad", "dot": "la fecha DOT"}
    for g, a in agreement.items():
        if a == "nada":
            out["avisos"].append(f"No se ha podido leer {names[g]}: introdúcelo a mano")
        elif a == "empate":
            out["avisos"].append(f"Lecturas distintas de {names[g]}: revisar a mano")
        elif a == "uno" and not local_only:
            out["avisos"].append(f"{names[g].capitalize()} solo se ha leído una vez: comprobar")
    if out["dot"] and out["dot"]["edad_anyos"] >= 6:
        out["avisos"].append(f"Neumático de {out['dot']['edad_anyos']} años")
    # The local OCR's doubts are moot when LLM reads exist too (they already resolved them).
    has_llm = any("conf_ocr" not in r for r, _ in reads)
    doubts = {d for r, _ in reads for d in (r.get("dudas") or []) if not (has_llm and "conf_ocr" in r)}
    # T-067: LLM doubts are shown only when something did not validate (if size, load and DOT agree across reads,
    # "the size cannot be seen" contradicts what the receptionist sees), and never in English (models sometimes
    # answer in English even when asked for Spanish).
    validated = all(a in ("unanime", "mayoria") for a in agreement.values())
    english = re.compile(r"\b(the|is|are|not|partially|visible|obscured|unclear|cannot|code)\b", re.I)
    doubts = {d for d in doubts if not english.search(str(d))}
    if not validated:
        out["avisos"] += [f"Lectura dudosa: {d}" for d in sorted(doubts)][:2]
    if local_only:  # a single read: groups read × OCR confidence
        weights = [0.0 if a == "nada" else 1.0 for a in agreement.values()]
    else:
        weights = [_WEIGHT[a] for a in agreement.values()]
    conf = sum(weights) / len(weights)
    conf_ocr = reads[0][0].get("conf_ocr")
    if local_only and isinstance(conf_ocr, (int, float)):
        conf *= max(0.0, min(1.0, float(conf_ocr))) ** 0.5
    if doubts and not local_only:
        conf -= 0.05
    out["confianza"] = round(max(0.0, min(1.0, conf)), 2)
    out["lecturas"] = len(reads)
    out["acuerdo"] = agreement
    return out


def _no_read(warnings: list[str]) -> dict:
    out = interpretar("")
    out["avisos"] = warnings
    return out


_MSG_REPETIR = {  # user-facing (D-028 exception: Spanish)
    "demasiado_lejos": "Acerca el móvil al código del flanco (30-40 cm, que ocupe media foto) y repite la foto",
    "oscura": "La foto está muy oscura: busca luz (de lado si puedes, sin flash) y repite la foto",
    "borrosa": "La foto ha salido movida: apoya el móvil, acércate al código (30-40 cm) y repite la foto",
    "sin_texto": "No se lee el código del flanco: acércate a la medida (30-40 cm, sin flash) y repite la foto",
}
DARK_MEAN, BLUR_LAP = 50.0, 150.0
TEXT_HEIGHT_PER_R = 0.025  # sidewall code letters ≈ 2.5 % of the tyre's outer radius (Didac's photos: ~30 px)


def _marcar_repetir(path: Path, out: dict) -> None:
    """T-132/T-150: the size could not be read → tell the receptionist to retake, and why (as data, not only prose).
    Whole wheel in the frame (Hough circle found) means the code is a few tens of px high: too far. ~0.1 s."""
    motivo, altura = "sin_texto", None
    try:
        import cv2
        img = preproceso._load(path)
        if img is not None:
            h, w = img.shape[:2]
            grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            e = 600 / max(h, w)
            small = cv2.resize(grey, (int(w * e), int(h * e))) if e < 1 else grey
            c = preproceso.circulo(img)
            if grey.mean() < DARK_MEAN:
                motivo = "oscura"
            elif cv2.Laplacian(small, cv2.CV_64F).var() < BLUR_LAP:
                motivo = "borrosa"
            elif c:
                motivo, altura = "demasiado_lejos", int(round(c[2] * TEXT_HEIGHT_PER_R))
    except Exception:  # noqa: BLE001 — the hint is optional
        pass
    out["repetir"] = True
    out["motivo_repetir"] = motivo
    if altura:
        out["altura_texto_px"] = altura
    out["avisos"] = [_MSG_REPETIR[motivo]] + [a for a in out.get("avisos", []) if "introdúcelo a mano" not in a
                                              or "medida" not in a]


def leer_flanco(ruta_imagen: str, motor: str = "auto", modelo: str | None = None,
                proveedor: str = "gemini", desempate: bool = True) -> dict:
    """Sidewall photo -> tyre data (D-014, D-032).

    motor: "local" (OCR on CPU, offline, 0 €) · "barato" (Gemini Flash-Lite) ·
    "auto" (local; the cheap model only if the local read does not validate or confidence < 0.7; then vote) ·
    "completo" (default Gemini model). `proveedor="local"` = local engine.
    The response adds `motor_usado`, `coste_estimado_eur` and `tiempo_s`.
    """
    t0 = time.perf_counter()
    if proveedor == "local":
        motor = "local"
    if motor not in ENGINES:
        motor = "auto"
    path = Path(ruta_imagen)
    if not path.is_file():
        return _no_read([f"No se encuentra la imagen: {ruta_imagen}"])
    if preproceso._load(path) is None:  # not an image: spend nothing on the LLM
        out = _no_read(["El archivo no es una imagen legible: repite la foto"])
        out.update(motor_usado="ninguno", coste_estimado_eur=0.0,
                   tiempo_s=round(time.perf_counter() - t0, 1))
        return out

    reads, errors, calls, used = [], [], 0, []
    confirmed = False
    llm_model = None
    respaldo = None  # why the cloud was not used when `auto` wanted it (D-039)
    early_passes: dict = {}  # T-194: second passes started before the final vote (parallel path)
    # no key -> the sequential path (local OCR with its tiled pass, then the labelled local fallback): offline as before
    if motor == "auto" and CONFIRM and PARALELO and llm.disponible("gemini"):
        llm_model = modelo or CHEAP_MODEL
        crop = preproceso.recortar(path, lado_max=LADO_RECORTE) or path
        enhanced = preproceso.realzar(crop, lado_max=LADO_RECORTE) or crop
        img_a, img_b = _llm_img(Path(crop)), _llm_img(Path(enhanced))
        polar = preproceso.desenrollar(path) if desempate else None
        deadline = time.perf_counter() + LLM_TIMEOUT_S + 2
        jobs = {"A": _start(lambda: _read(img_a, PROMPT_A, "gemini", llm_model)),
                "B": _start(lambda: _read(img_b, PROMPT_B, "gemini", llm_model))}
        if polar:
            jobs["C"] = _start(lambda: _read(polar, PROMPT_C, "gemini", llm_model))
        # the local OCR's x2 tiled pass (T-155) is the OFFLINE rescue for small text; with the model reading the
        # full-res photo it added no field on the 14 real photos (79/80 with or without it) and took up to 6 s
        local_job = _start(lambda: _local_reads(path, teselas=False))

        # wait for the model reads; once two are in, a straggler (one request stuck behind the rate limit: 17-30 s
        # seen on the free tier) gets GRACIA_S more and is then left behind ("lenta"; B stands in for a slow A)
        t_two = None
        while time.perf_counter() < deadline and any(th.is_alive() for th, _ in jobs.values()):
            if t_two is None and sum(1 for th, b in jobs.values() if not th.is_alive() and "v" in b
                                     and b["v"][0] is not None) >= 2:
                t_two = time.perf_counter()
            if t_two is not None and time.perf_counter() - t_two > GRACIA_S:
                break
            time.sleep(0.05)
        model = {k: (b.get("v", (None, type(b.get("e")).__name__)) if not th.is_alive()
                     else (None, "lenta" if t_two is not None else "TimeoutError"))
                 for k, (th, b) in jobs.items()}
        # paid for: every call that answered (used or not) and every one still running past the cap
        calls = sum(1 for r, e in model.values() if r is not None or e in ("TimeoutError", "lenta"))
        model_ok = [(k, (r, _parse(r))) for k, (r, _) in model.items() if r is not None]
        # start the second passes now, on what the model reads say, without waiting for the local OCR
        if DOT_PASS and model_ok:
            state = _vote([rp for _, rp in model_ok])[1]
            if state["dot"] in _UNSETTLED:
                early_passes["dot"] = _start(lambda: _dot_read(path, llm_model))
            if state["medida"] in _UNSETTLED or state["servicio"] in _UNSETTLED:
                early_passes["size"] = _start(lambda: _tile_read(path, llm_model))
        local_job[0].join()
        r, err = local_job[1].get("v", ([], [type(local_job[1].get("e")).__name__]))
        reads += r
        errors += err
        used.append("local")
        a_read, a_err = model["A"]
        if a_read is None and model["B"][0] is not None:  # A slow or failed (rate limit): B stands in for it
            if a_err != "lenta":
                errors.append(a_err)
            a_read, a_err = model.pop("B")
            model["B"] = (None, None)
        if a_read is None:
            errors.append(a_err)
            respaldo = _RESPALDO.get(a_err or "", "sin_respuesta")
            llm_model, early_passes, calls = None, {}, 0  # as the sequential path: the fallback costs nothing
            if not any(_group_value(pp, "medida") for _, pp in reads):  # local alone after all: give it its tiles
                r, err = _local_reads(path)
                reads[:] = r
                errors += err
        else:
            used.append("barato")
            reads.append((a_read, _parse(a_read)))
            if all(a == "unanime" for a in _vote(reads)[1].values()):
                confirmed = True
            else:  # same reads as the sequential path: B, then C only if A and B disagree
                ab = [(a_read, _parse(a_read))]
                b_read, b_err = model["B"]
                if b_read is not None:
                    ab.append((b_read, _parse(b_read)))
                elif b_err and b_err != "lenta":
                    errors.append(b_err)
                if "C" in model and model["C"][0] is not None and _need_c(ab):
                    ab.append((model["C"][0], _parse(model["C"][0])))
                reads += ab[1:]
        motor = "hecho"
    elif motor == "auto" and CONFIRM:
        # D-039: the cheap model reads the photo IN PARALLEL with the local OCR (read A, resized crop); if the two
        # agree on every group we are done (2 reads); otherwise reads B (+C) of the model break the tie, A coming
        # from core.llm's cache. Every read is validated by the N1 rules before the vote, so a size that does not
        # validate never wins.
        llm_model = modelo or CHEAP_MODEL
        crop_llm = _llm_img(Path(preproceso.recortar(path, lado_max=LADO_RECORTE) or path))
        box: dict = {}
        hilo = threading.Thread(target=lambda: box.update(r=_read(crop_llm, PROMPT_A, "gemini", llm_model)),
                                daemon=True)
        hilo.start()
        r, err = _local_reads(path)
        reads += r
        errors += err
        used.append("local")
        hilo.join(LLM_TIMEOUT_S + 2)
        read, err = box.get("r", (None, "TimeoutError"))
        if read is None:
            errors.append(err)
            respaldo = _RESPALDO.get(err or "", "sin_respuesta")
            llm_model = None
        else:
            calls += 1
            reads.append((read, _parse(read)))
            used.append("barato")
            if not all(a == "unanime" for a in _vote(reads)[1].values()):
                reads.pop()
                calls -= 1
                r2, err2, n2 = _llm_reads(path, "gemini", llm_model, desempate)
                reads += r2
                errors += err2
                calls += n2
        motor = "hecho"
    elif motor in ("local", "auto"):
        r, err = _local_reads(path)
        reads += r
        errors += err
        used.append("local")
    if motor == "auto" and reads:  # RODI_N2_CONFIRM=0: D-032 local-first, cloud only if the local read fails
        prov = _compose(reads, local_only=True)
        local_ok = prov["confianza"] >= AUTO_THRESHOLD and all(a != "nada" for a in prov["acuerdo"].values())
        if local_ok:
            motor = "local"
    if motor in ("barato", "auto", "completo"):
        cheap = motor in ("barato", "auto")
        llm_model = modelo or (CHEAP_MODEL if cheap else None)
        r, err, n = _llm_reads(path, "gemini" if cheap else proveedor, llm_model, desempate)
        reads += r
        errors += err
        calls += n
        used.append("barato" if cheap else "completo")

    # T-185: second passes on full-resolution tiles, when the cloud is in use, for what the normal reads did not
    # settle: the DOT date (unwrapped sidewall) and the size / load+speed (pieces of the whole photo). One extra
    # call each, at the same time.
    dot_pass, dot_read, size_pass, size_read = None, None, None, None
    if DOT_PASS and llm_model and calls and reads:
        state = _vote(reads)[1]
        jobs: dict = {}
        if state["dot"] in _UNSETTLED:
            jobs["dot"] = _dot_read
        if state["medida"] in _UNSETTLED or state["servicio"] in _UNSETTLED:
            jobs["size"] = _tile_read
        box: dict = {}
        threads = []
        for k in list(early_passes):  # started early (parallel path): an unneeded one is paid for, not used
            if k not in jobs:
                calls += 1
        for k, fn in jobs.items():
            if k in early_passes:
                threads.append((k, early_passes[k]))
            else:
                threads.append((k, _start(lambda fn=fn: fn(path, llm_model))))
        for k, (th, b) in threads:
            th.join(LLM_TIMEOUT_S + 2)
            if "v" in b:
                box[k] = b["v"]
        if "dot" in jobs:
            dot_read, n = box.get("dot", (None, 1))
            calls += n
            # a date older than DOT_PASS_MAX_AGE that no normal read saw is far more often a misread than a real
            # 15-year-old tyre: not accepted on the word of the DOT pass alone (the close-up will tell)
            if dot_read is not None and dot_read[1]["dot"]["edad_anyos"] > DOT_PASS_MAX_AGE and not any(
                    _group_value(pp, "dot") == _group_value(dot_read[1], "dot") for _, pp in reads):
                dot_read = None
            dot_pass = {"llamadas": n, "leido": dot_read is not None}
        if "size" in jobs:
            size_read, n = box.get("size", (None, 1))
            calls += n
            size_pass = {"llamadas": n, "leido": size_read is not None}

    if not reads:
        reason = ", ".join(e for e in errors if e)
        out = _no_read([f"No se pudo leer el flanco ({reason}): repite la foto o "
                        "introduce el código a mano"])
    else:
        out = _compose(reads, local_only=(used == ["local"]), dot_override=dot_read, size_override=size_read)
        if size_pass is not None:
            out["pase_teselas"] = size_pass
        if used == ["local", "barato"] and (calls == 1 or confirmed):
            out["confirmado"] = True  # the cheap model confirmed the local read
        if dot_pass is not None:
            out["pase_dot"] = dot_pass
            state = out["acuerdo"]["dot"]
            motivo = ("no_encontrado" if state == "nada"
                      else "dudoso" if state == "empate" or (state == "uno" and dot_read is None) else None)
            if motivo:  # say why, so the app can ask for a close-up of the DOT (T-188)
                out["dot_motivo"] = motivo
                out["avisos"] = [a for a in out["avisos"] if "fecha dot" not in a.lower()] + [_MSG_DOT[motivo]]
    if "TimeoutError" in errors and respaldo != "tiempo":
        out["avisos"].append(f"La IA en la nube tarda más de {LLM_TIMEOUT_S:.0f} s (límite de peticiones): "
                             "se usa lo leído hasta ahora; revisa la medida")
    if respaldo and reads:  # D-039: the local read is the answer because the cloud could not be used — say so
        out["respaldo_local"] = respaldo
        out["avisos"].append(_MSG_RESPALDO[respaldo])
    if reads and _group_value(out, "medida") is None:  # read, but no size: retake (not on engine failure)
        _marcar_repetir(path, out)
    out["motor_usado"] = "+".join(used)
    out["coste_estimado_eur"] = _cost(llm_model, calls) if calls else 0.0
    out["tiempo_s"] = round(time.perf_counter() - t0, 1)
    if calls:
        out["modelo_ia"] = f"{'gemini' if 'barato' in used else proveedor}:{llm_model or 'defecto'}"
    return out

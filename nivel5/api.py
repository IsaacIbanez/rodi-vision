"""Nivel 5: vídeo 360° del coche -> ficha de desperfectos (formato de las fichas de Rodi).

    from nivel5.api import detectar
    detectar("data/propio/nivel5/recorrido.mp4")

1. Gemini ve el vídeo entero y devuelve: el recorrido (qué parte del coche se ve en cada
   tramo: Rodi no siempre empieza por delante), los desperfectos (pieza de una lista cerrada,
   zona en texto como en las fichas de Rodi, tipo, gravedad, confianza, rango de tiempo), el
   vehículo y la matrícula.
2. `lado` sale de la pieza; si la pieza no tiene lado (techo, otro), del tramo del recorrido.
   Si la pieza y el tramo se contradicen, se avisa (no se corrige a ciegas).
3. Se fusionan daños repetidos (misma pieza y tiempos solapados o mismo tipo).
4. Se guarda el fotograma más nítido de cada daño en data/cache/nivel5/<video>/ (servido por
   el backend como `frames/<video>/<archivo>`).
Nunca lanza: {"danos": [], "avisos": [...]}. Contrato: docs/CONTRATOS.md ("Nivel 5").
Lista de piezas y campos extra: nivel5/README.md.
"""
from __future__ import annotations

import difflib
import hashlib
import re
from pathlib import Path
from typing import Optional

from core import llm

LADOS = ("delante", "detras", "izquierda", "derecha")
TIPOS = ("rayon", "golpe", "abolladura", "rotura", "llanta_rascada", "picotazo", "pintura",
         "optica_opaca", "falta_pieza", "otro")  # D-012
GRAVEDADES = ("leve", "media", "grave")
VISTAS = ("frontal", "trasera", "lateral_izquierdo", "lateral_derecho", "techo", "detalle")
DIR_FRAMES = Path("data/cache/nivel5")

_DELANTE = ("parachoques_delantero", "capo", "parabrisas", "rejilla",
            "faro_delantero_izquierdo", "faro_delantero_derecho")
_DETRAS = ("parachoques_trasero", "maletero", "luna_trasera",
           "piloto_trasero_izquierdo", "piloto_trasero_derecho")
_LATERALES_F = ("aleta_delantera", "aleta_trasera", "puerta_delantera", "puerta_trasera",
                "llanta_delantera", "llanta_trasera")
_LATERALES_M = ("cristal_delantero", "cristal_trasero", "retrovisor", "estribo")
# Lista cerrada de piezas -> lado propio (None = depende de dónde se vea).
PIEZAS: dict[str, Optional[str]] = {
    **{p: "delante" for p in _DELANTE},
    **{p: "detras" for p in _DETRAS},
    **{f"{p}_{s}a": f"{s}a" for p in _LATERALES_F for s in ("izquierd", "derech")},
    **{f"{p}_{s}o": f"{s}a" for p in _LATERALES_M for s in ("izquierd", "derech")},
    "techo": None,
    "otro": None,
}

PROMPT = f"""Eres perito de un taller y haces la ficha de entrada de un coche a partir de un
vídeo en el que se le da la vuelta (360°). El recorrido puede empezar por cualquier lado.
Izquierda/derecha son SIEMPRE las del coche (las del conductor sentado mirando hacia delante).

1. "recorrido": lista de tramos en orden, cada uno {{"vista": una de {list(VISTAS)},
   "t_ini": segundos, "t_fin": segundos}}.
2. "danos": desperfectos de carrocería, cristales, ópticas, llantas y tapacubos/tapas que se
   vean. Incluye también los dudosos, pero con confianza baja. NO cuentes gotas de agua,
   suciedad, reflejos, sombras, pegatinas ni líneas de diseño de la carrocería.
   Si el mismo desperfecto se ve varias veces, ponlo UNA sola vez. Para cada uno:
   - "pieza": una de {sorted(PIEZAS)}
   - "zona": como en una ficha de taller, ej. "Paragolpes delantero, esquina izquierda"
   - "tipo": uno de {list(TIPOS)} (picotazo = impactos pequeños de piedra; pintura = barniz
     quemado, descolorido o desconchado; optica_opaca = faro amarillento u opaco; falta_pieza =
     tapacubos, tapa de combustible, embellecedor... que no está)
   - "desperfecto": frase corta, ej. "Rozaduras claras bajo el faro, hacia el paso de rueda"
   - "gravedad": uno de {list(GRAVEDADES)} (leve = estético; media = chapa/pintura;
     grave = pieza rota o afecta a la seguridad)
   - "confianza": 0-1, lo seguro que estás de que es un desperfecto real
   - "t_ini", "t_fin": segundos del vídeo donde se ve; "timestamp_s": donde mejor se ve
3. "vehiculo": marca, modelo y color si se reconocen (ej. "Renault Clio V (azul)"), si no null
4. "matricula": si se lee entera (ej. "1543 LBN"), si no null
Devuelve solo JSON: {{"recorrido": [...], "danos": [...], "vehiculo": ..., "matricula": ...}}"""


# ------------------------------------------------------------------ normalización

def _plano(s) -> str:
    s = str(s or "").strip().lower()
    for a, b in zip("áéíóúñ", "aeioun"):
        s = s.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def _enum(valor, opciones, defecto=None):
    v = _plano(valor)
    if v in opciones:
        return v
    alias = {"rayado": "rayon", "rayada": "rayon", "aranazo": "rayon", "rozadura": "rayon",
             "abollado": "abolladura", "bollo": "abolladura", "roto": "rotura",
             "grieta": "rotura", "fisura": "rotura", "trasero": "detras", "trasera": "detras",
             "atras": "detras", "delantero": "delante", "frontal": "delante", "izq": "izquierda",
             "der": "derecha", "dcha": "derecha", "baja": "leve", "alta": "grave",
             "moderada": "media", "llanta": "llanta_rascada", "bordillazo": "llanta_rascada",
             "lateral_izquierda": "lateral_izquierdo", "lateral_derecha": "lateral_derecho",
             "delantera": "frontal"}
    v = alias.get(v)
    return v if v in opciones else defecto


_SINONIMOS = (("paragolpes", "parachoques"), ("guardabarros", "aleta"), ("espejo", "retrovisor"),
              ("luna_delantera", "parabrisas"), ("porton", "maletero"), ("ventanilla", "cristal"),
              ("rueda", "llanta"), ("talonera", "estribo"), ("tapa_maletero", "maletero"))


def _pieza(valor) -> str:
    """Pieza libre -> pieza de la lista cerrada (o "otro")."""
    v = _plano(valor)
    if v in PIEZAS:
        return v
    for a, b in _SINONIMOS:
        v = v.replace(a, b)
    v = re.sub(r"^faro_(izquierdo|derecho)$", r"faro_delantero_\1", v)
    v = re.sub(r"^piloto_(izquierdo|derecho)$", r"piloto_trasero_\1", v)
    if v in PIEZAS:
        return v
    parecida = difflib.get_close_matches(v, list(PIEZAS), n=1, cutoff=0.75)
    return parecida[0] if parecida else "otro"


def _num(x) -> Optional[float]:
    try:
        return round(float(x), 1)
    except (TypeError, ValueError):
        return None


def seguridad(conf: Optional[float]) -> Optional[str]:
    """Confianza 0-1 -> escala de las fichas de Rodi."""
    if conf is None:
        return None
    for umbral, txt in ((0.85, "alta"), (0.7, "media-alta"), (0.5, "media"), (0.3, "media-baja")):
        if conf >= umbral:
            return txt
    return "baja"


def _mmss(t: Optional[float]) -> Optional[str]:
    return None if t is None else f"{int(t // 60)}:{int(t % 60):02d}"


_LADO_DE_VISTA = {"frontal": "delante", "trasera": "detras", "lateral_izquierdo": "izquierda",
                  "lateral_derecho": "derecha"}


def _recorrido(bruto) -> list[dict]:
    out = []
    for r in bruto if isinstance(bruto, list) else []:
        if not isinstance(r, dict):
            continue
        vista = _enum(r.get("vista"), VISTAS)
        ti, tf = _num(r.get("t_ini")), _num(r.get("t_fin"))
        if vista and ti is not None and tf is not None and tf >= ti:
            out.append({"vista": vista, "t_ini": ti, "t_fin": tf})
    return out


def _vista_en(recorrido: list[dict], t: Optional[float]) -> Optional[str]:
    if t is None:
        return None
    return next((r["vista"] for r in recorrido if r["t_ini"] <= t <= r["t_fin"]), None)


# ------------------------------------------------------------------ vídeo

def _cv2():
    try:
        import cv2
        return cv2
    except ImportError:
        return None


def _duracion(ruta: Path) -> Optional[float]:
    cv2 = _cv2()
    if cv2 is None:
        return None
    cap = cv2.VideoCapture(str(ruta))
    try:
        n, fps = cap.get(cv2.CAP_PROP_FRAME_COUNT), cap.get(cv2.CAP_PROP_FPS)
        if fps and 0 < n < 1e7:
            return n / fps
        # webm de MediaRecorder: sin nº de fotogramas -> recorrer el vídeo.
        ultimo = 0.0
        while cap.grab():
            ultimo = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000
        return ultimo or None
    except Exception:
        return None
    finally:
        cap.release()


def _id_video(ruta: Path) -> str:
    h = hashlib.sha1()
    with ruta.open("rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()[:12]


def _guardar_frame(ruta: Path, t: float, carpeta: Path, nombre: str) -> Optional[Path]:
    """Guarda el fotograma más nítido en t ± 0,4 s."""
    cv2 = _cv2()
    if cv2 is None:
        return None
    cap = cv2.VideoCapture(str(ruta))
    try:
        mejor, nitidez = None, -1.0
        for dt in (0.0, -0.4, -0.2, 0.2, 0.4):
            cap.set(cv2.CAP_PROP_POS_MSEC, max(t + dt, 0) * 1000)
            ok, img = cap.read()
            if not ok:
                continue
            n = cv2.Laplacian(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
            if n > nitidez:
                mejor, nitidez = img, n
        if mejor is None:
            return None
        carpeta.mkdir(parents=True, exist_ok=True)
        destino = carpeta / nombre
        cv2.imwrite(str(destino), mejor, [cv2.IMWRITE_JPEG_QUALITY, 88])
        return destino
    except Exception:
        return None
    finally:
        cap.release()


# ------------------------------------------------------------------ fusión

_ORDEN_GRAV = {None: -1, "leve": 0, "media": 1, "grave": 2}


def _solapan(a: dict, b: dict, margen: float = 1.0) -> bool:
    ai, af = a.get("t_ini"), a.get("t_fin")
    bi, bf = b.get("t_ini"), b.get("t_fin")
    if None in (ai, af, bi, bf):
        ta, tb = a.get("timestamp_s"), b.get("timestamp_s")
        return ta is not None and tb is not None and abs(ta - tb) < 2
    return ai <= bf + margen and bi <= af + margen


def _fusionar(danos: list[dict]) -> list[dict]:
    """Une daños de la misma pieza con el mismo tipo o tiempos solapados."""
    out: list[dict] = []
    for d in sorted(danos, key=lambda x: -(x["confianza"] or 0)):
        igual = next((o for o in out if o["pieza"] == d["pieza"] and d["pieza"] != "otro" and (
            (o["tipo"] == d["tipo"] and o["tipo"] != "otro") or _solapan(o, d))), None)
        if igual is None:
            out.append(dict(d, vistas=1))
            continue
        igual["vistas"] += 1
        if _ORDEN_GRAV[d["gravedad"]] > _ORDEN_GRAV[igual["gravedad"]]:
            igual["gravedad"] = d["gravedad"]
        if igual["tipo"] == "otro" and d["tipo"] != "otro":
            igual["tipo"] = d["tipo"]
        for k, f in (("t_ini", min), ("t_fin", max)):
            vals = [v for v in (igual.get(k), d.get(k)) if v is not None]
            igual[k] = f(vals) if vals else None
    out.sort(key=lambda x: (x["timestamp_s"] is None, x["timestamp_s"] or 0))
    for i, d in enumerate(out, 1):
        d["id"] = i
        d["donde_se_ve"] = (f"{_mmss(d['t_ini'])}-{_mmss(d['t_fin'])}"
                            if d.get("t_ini") is not None and d.get("t_fin") is not None
                            else _mmss(d.get("timestamp_s")))
    return out


# ------------------------------------------------------------------ API

def detectar(ruta_video: str, proveedor: str = "gemini", modelo: str | None = None,
             guardar_frames: bool = True) -> dict:
    ruta = Path(ruta_video)
    if not ruta.is_file():
        return {"danos": [], "avisos": [f"No se encuentra el vídeo: {ruta_video}"]}
    try:
        resp = llm.pedir_json(PROMPT, video=ruta, proveedor=proveedor, modelo=modelo)
    except Exception as e:  # sin key, cuota, vídeo ilegible, D-006... -> nunca lanza
        return {"danos": [], "avisos": [f"No se pudo analizar el vídeo ({type(e).__name__}): "
                                        "repite la grabación o anota los daños a mano"]}

    if isinstance(resp, list):
        resp = {"danos": resp}
    if not isinstance(resp, dict):
        resp = {}
    duracion = _duracion(ruta)
    recorrido = _recorrido(resp.get("recorrido"))
    avisos: list[str] = []

    def _t(x):
        t = _num(x)
        return None if t is None or t < 0 or (duracion and t > duracion + 0.5) else t

    danos = []
    for d in resp.get("danos") or []:
        if not isinstance(d, dict):
            continue
        t, ti, tf = _t(d.get("timestamp_s")), _t(d.get("t_ini")), _t(d.get("t_fin"))
        if ti is not None and tf is not None and tf < ti:
            ti, tf = tf, ti
        if t is None and ti is not None:
            t = round((ti + (tf if tf is not None else ti)) / 2, 1)
        pieza = _pieza(d.get("pieza"))
        lado = PIEZAS.get(pieza)
        vista = _vista_en(recorrido, t)
        lado_vista = _LADO_DE_VISTA.get(vista or "")
        if lado is None:
            lado = lado_vista or _enum(d.get("lado"), LADOS)
        elif (lado_vista in ("izquierda", "derecha") and lado in ("izquierda", "derecha")
              and lado_vista != lado):
            avisos.append(f"Daño en {pieza} visto durante el {vista.replace('_', ' ')}: "
                          "comprobar el lado")
        conf = _num(d.get("confianza"))
        conf = None if conf is None else max(0.0, min(1.0, conf))
        danos.append({
            "id": 0,
            "pieza": pieza,
            "lado": lado,
            "tipo": _enum(d.get("tipo"), TIPOS, "otro"),
            "gravedad": _enum(d.get("gravedad"), GRAVEDADES),
            "descripcion": d.get("desperfecto") or d.get("descripcion"),
            "zona": d.get("zona"),
            "timestamp_s": t,
            "t_ini": ti,
            "t_fin": tf,
            "frame": None,
            "confianza": conf,
            "seguridad": seguridad(conf),
        })
    danos = _fusionar(danos)

    if guardar_frames and danos:
        vid = _id_video(ruta)
        for d in danos:
            if d["timestamp_s"] is None:
                continue
            nombre = f"{d['id']:02d}_{int(round(d['timestamp_s'] * 10)):04d}.jpg"
            if _guardar_frame(ruta, d["timestamp_s"], DIR_FRAMES / vid, nombre):
                d["frame"] = f"frames/{vid}/{nombre}"

    out: dict = {"danos": danos, "avisos": avisos}
    mat = resp.get("matricula")
    if isinstance(mat, str) and len(re.sub(r"\W", "", mat)) >= 4:
        out["matricula"] = re.sub(r"\s+", " ", mat.strip().upper())
    if isinstance(resp.get("vehiculo"), str) and resp["vehiculo"].strip():
        out["vehiculo"] = resp["vehiculo"].strip()
    if recorrido:
        out["recorrido"] = recorrido
    if not danos:
        avisos.append("No se han detectado daños: revisa el vídeo por si acaso")
    if duracion and duracion < 8:
        avisos.append("Vídeo muy corto: da la vuelta completa al coche (20-60 s)")
    return out


# ------------------------------------------------------------------ entrada vs. salida

def _lateral(pieza: str) -> Optional[str]:
    return "izquierda" if "izquierd" in pieza else "derecha" if "derech" in pieza else None


def _mismo_dano(a: dict, b: dict) -> bool:
    """Mismo daño en dos vídeos: misma pieza (o misma zona sin lateral) y tipo compatible."""
    if a["pieza"] == "otro" or b["pieza"] == "otro":
        return False
    if a["pieza"] != b["pieza"]:
        # Pieza vecina del mismo lado (ej. aleta/puerta): el LLM a veces duda en la frontera.
        ra = re.sub(r"_(izquierd|derech)[ao]$", "", a["pieza"]).split("_")[0]
        rb = re.sub(r"_(izquierd|derech)[ao]$", "", b["pieza"]).split("_")[0]
        vecinas = {"aleta", "puerta"}
        if not ({ra, rb} <= vecinas and _lateral(a["pieza"]) == _lateral(b["pieza"])):
            return False
    return a["tipo"] == b["tipo"] or "otro" in (a["tipo"], b["tipo"])


def comparar(antes, despues) -> dict:
    """Daños nuevos entre la entrada y la salida del taller.

    `antes`/`despues`: ruta de vídeo o resultado de `detectar`. Devuelve
    {"nuevos": [...], "agravados": [...], "ya_estaban": [...], "avisos": [...]}.
    Un daño que ya estaba pero sube de gravedad va en `agravados`.
    """
    a = detectar(antes) if isinstance(antes, (str, Path)) else antes
    d = detectar(despues) if isinstance(despues, (str, Path)) else despues
    avisos = [f"entrada: {x}" for x in a.get("avisos", [])] + \
             [f"salida: {x}" for x in d.get("avisos", [])]
    libres = list(a.get("danos", []))
    nuevos, agravados, ya = [], [], []
    for dano in d.get("danos", []):
        par = next((x for x in libres if _mismo_dano(x, dano)), None)
        if par is None:
            nuevos.append(dano)
            continue
        libres.remove(par)
        if _ORDEN_GRAV[dano.get("gravedad")] > _ORDEN_GRAV[par.get("gravedad")]:
            agravados.append(dict(dano, gravedad_antes=par.get("gravedad")))
        else:
            ya.append(dano)
    if nuevos:
        avisos.append(f"{len(nuevos)} daño(s) nuevo(s) respecto a la entrada: revisar con el cliente")
    return {"nuevos": nuevos, "agravados": agravados, "ya_estaban": ya, "avisos": avisos}

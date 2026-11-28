"""Nivel 5: vídeo 360° del coche -> lista de daños localizados (para la ficha de `app`).

    from nivel5.api import detectar
    detectar("data/propio/nivel5/recorrido.mp4")

1. Gemini ve el vídeo entero y devuelve daños (pieza de una lista cerrada, tipo, gravedad,
   segundo), la matrícula si se ve y hacia qué lateral gira la vuelta.
2. `lado` se deduce de la posición en el vídeo (inicio = delante, la vuelta avanza a ritmo
   constante): corrige izquierda/derecha cuando el LLM se lía.
3. Se fusionan daños repetidos (misma pieza y mismo tipo o segundos cercanos).
4. Se guarda el fotograma más nítido de cada daño en data/cache/nivel5/<video>/ (servible
   por el backend como `frames/<video>/<archivo>`).
Nunca lanza: {"danos": [], "avisos": [...]}. Contrato: docs/CONTRATOS.md ("Nivel 5").
Lista de piezas: nivel5/README.md.
"""
from __future__ import annotations

import difflib
import hashlib
import re
from pathlib import Path
from typing import Optional

from core import llm

LADOS = ("delante", "detras", "izquierda", "derecha")
TIPOS = ("rayon", "golpe", "abolladura", "rotura", "llanta_rascada", "otro")
GRAVEDADES = ("leve", "media", "grave")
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

PROMPT = f"""Eres perito de un taller. El vídeo es una vuelta de 360° alrededor de un coche que
empieza mirando el FRONTAL del coche.
Lista SOLO los daños de carrocería, cristales, faros y llantas que se vean con claridad
(no reflejos, suciedad, gotas, pegatinas ni sombras). Si no hay daños, lista vacía.
Si el mismo daño se ve varias veces, ponlo UNA sola vez (en el segundo donde mejor se ve).
Izquierda/derecha son SIEMPRE las del coche (las del conductor sentado mirando hacia delante).
Para cada daño:
- "pieza": una de {sorted(PIEZAS)}
- "tipo": uno de {list(TIPOS)}
- "gravedad": uno de {list(GRAVEDADES)} (leve = solo estético; media = requiere chapa/pintura;
  grave = pieza rota o afecta a la seguridad)
- "descripcion": frase corta en español con tamaño aproximado (ej. "Rayón de unos 20 cm")
- "timestamp_s": segundo del vídeo donde mejor se ve (número)
- "confianza": 0-1, lo seguro que estás de que es un daño real
Además, en la raíz:
- "primer_lateral": "izquierda" o "derecha", el lateral DEL COCHE que aparece justo después
  del frontal (null si no se sabe)
- "matricula": la matrícula si se lee entera (ej. "1234 ABC"), si no null
Devuelve solo JSON: {{"danos": [...], "primer_lateral": ..., "matricula": ...}}"""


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
    alias = {"rayado": "rayon", "aranazo": "rayon", "abollado": "abolladura", "bollo": "abolladura",
             "roto": "rotura", "grieta": "rotura", "fisura": "rotura", "trasero": "detras",
             "atras": "detras", "delantero": "delante", "frontal": "delante", "izq": "izquierda",
             "der": "derecha", "baja": "leve", "alta": "grave", "moderada": "media",
             "llanta": "llanta_rascada", "bordillazo": "llanta_rascada"}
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


def _cambiar_lado(pieza: str, lado: str) -> str:
    viejo, nuevo = ("derech", "izquierd") if lado == "izquierda" else ("izquierd", "derech")
    return pieza.replace(viejo, nuevo)


def _sector(t: float, duracion: float, primer_lateral: Optional[str]) -> Optional[str]:
    """Lado según la posición en la vuelta. None en las esquinas (ambiguo)."""
    f = (t / duracion) % 1.0
    segundo = {"izquierda": "derecha", "derecha": "izquierda"}.get(primer_lateral or "")
    if f < 0.08 or f > 0.92:
        return "delante"
    if 0.42 < f < 0.58:
        return "detras"
    if 0.17 < f < 0.33:
        return primer_lateral
    if 0.67 < f < 0.83:
        return segundo
    return None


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


def _fusionar(danos: list[dict]) -> list[dict]:
    """Une daños de la misma pieza con el mismo tipo o a < 2 s."""
    out: list[dict] = []
    for d in sorted(danos, key=lambda x: -(x["confianza"] or 0)):
        igual = next((o for o in out if o["pieza"] == d["pieza"] and d["pieza"] != "otro" and (
            o["tipo"] == d["tipo"] or (o["timestamp_s"] is not None and d["timestamp_s"] is not None
                                       and abs(o["timestamp_s"] - d["timestamp_s"]) < 2))), None)
        if igual is None:
            out.append(dict(d, vistas=1))
            continue
        igual["vistas"] += 1
        if _ORDEN_GRAV[d["gravedad"]] > _ORDEN_GRAV[igual["gravedad"]]:
            igual["gravedad"] = d["gravedad"]
        if igual["tipo"] == "otro" and d["tipo"] != "otro":
            igual["tipo"] = d["tipo"]
    out.sort(key=lambda x: (x["timestamp_s"] is None, x["timestamp_s"] or 0))
    for i, d in enumerate(out, 1):
        d["id"] = i
    return out


# ------------------------------------------------------------------ API

def detectar(ruta_video: str, proveedor: str = "gemini", modelo: str | None = None,
             guardar_frames: bool = True) -> dict:
    ruta = Path(ruta_video)
    if not ruta.is_file():
        return {"danos": [], "avisos": [f"No se encuentra el vídeo: {ruta_video}"]}
    try:
        resp = llm.pedir_json(PROMPT, video=ruta, proveedor=proveedor, modelo=modelo)
    except Exception as e:  # sin key, cuota, vídeo ilegible... -> nunca lanza
        return {"danos": [], "avisos": [f"No se pudo analizar el vídeo ({type(e).__name__}): "
                                        "repite la grabación o anota los daños a mano"]}

    if isinstance(resp, list):
        resp = {"danos": resp}
    if not isinstance(resp, dict):
        resp = {}
    primer = _enum(resp.get("primer_lateral"), ("izquierda", "derecha"))
    duracion = _duracion(ruta)
    avisos: list[str] = []

    danos = []
    for d in resp.get("danos") or []:
        if not isinstance(d, dict):
            continue
        t = _num(d.get("timestamp_s"))
        if t is not None and (t < 0 or (duracion and t > duracion + 0.5)):
            t = None
        pieza = _pieza(d.get("pieza"))
        lado = PIEZAS.get(pieza) or _enum(d.get("lado"), LADOS)
        if t is not None and duracion:
            sector = _sector(t, duracion, primer)
            if (sector in ("izquierda", "derecha") and lado in ("izquierda", "derecha")
                    and sector != lado and ("izquierd" in pieza or "derech" in pieza)):
                avisos.append(f"{pieza}: lado corregido a {sector} por la posición en el vídeo")
                pieza, lado = _cambiar_lado(pieza, sector), sector
            elif lado is None and sector:
                lado = sector
        conf = _num(d.get("confianza"))
        danos.append({
            "id": 0,
            "pieza": pieza,
            "lado": lado,
            "tipo": _enum(d.get("tipo"), TIPOS, "otro"),
            "gravedad": _enum(d.get("gravedad"), GRAVEDADES),
            "descripcion": d.get("descripcion"),
            "timestamp_s": t,
            "frame": None,
            "confianza": None if conf is None else max(0.0, min(1.0, conf)),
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
    if not danos:
        avisos.append("No se han detectado daños: revisa el vídeo por si acaso")
    if duracion and duracion < 8:
        avisos.append("Vídeo muy corto: da la vuelta completa al coche (20-40 s)")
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

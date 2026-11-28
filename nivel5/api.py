"""Nivel 5: vídeo 360° del coche -> lista de daños (base Fase 0).

    from nivel5.api import detectar
    detectar("data/propio/nivel5/recorrido.mp4")

Gemini ve el vídeo entero y devuelve los daños con su segundo; después recortamos ese
fotograma con OpenCV para que la app lo enseñe. Nunca lanza: {"danos": [], "avisos": [...]}.
Contrato: docs/CONTRATOS.md ("Nivel 5").
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from core import llm

LADOS = ("delante", "detras", "izquierda", "derecha")
TIPOS = ("rayon", "golpe", "abolladura", "rotura", "llanta_rascada", "otro")
GRAVEDADES = ("leve", "media", "grave")
DIR_FRAMES = Path("data/cache/n5")

PROMPT = f"""Eres perito de un taller. El vídeo es una vuelta de 360° alrededor de un coche.
Lista SOLO los daños de carrocería, cristales, faros y llantas que se vean con claridad
(no reflejos, suciedad, gotas ni sombras). Si no hay daños, devuelve una lista vacía.
Para cada daño:
- "pieza": en snake_case español (ej. parachoques_delantero, puerta_trasera_izquierda,
  aleta_delantera_derecha, capo, llanta_trasera_izquierda, retrovisor_derecho, faro_izquierdo)
- "lado": uno de {list(LADOS)}
- "tipo": uno de {list(TIPOS)}
- "gravedad": uno de {list(GRAVEDADES)} (leve = solo estético; media = requiere chapa/pintura;
  grave = pieza rota o afecta a la seguridad)
- "descripcion": frase corta en español con tamaño aproximado
- "timestamp_s": segundo del vídeo donde mejor se ve (número)
- "confianza": 0-1, lo seguro que estás de que es un daño real
Devuelve solo JSON: {{"danos": [ ... ]}}"""


def _enum(valor, opciones, defecto=None):
    v = str(valor or "").strip().lower()
    v = v.replace("ó", "o").replace("á", "a").replace("é", "e").replace("í", "i").replace(" ", "_")
    if v in opciones:
        return v
    alias = {"rayado": "rayon", "arañazo": "rayon", "aranazo": "rayon", "abollado": "abolladura",
             "roto": "rotura", "grieta": "rotura", "trasero": "detras", "delantero": "delante",
             "frontal": "delante", "izq": "izquierda", "der": "derecha", "baja": "leve",
             "alta": "grave", "moderada": "media"}
    return alias.get(v, defecto)


def _num(x) -> Optional[float]:
    try:
        return round(float(x), 1)
    except (TypeError, ValueError):
        return None


def _guardar_frame(ruta_video: Path, t: float, carpeta: Path) -> Optional[str]:
    try:
        import cv2
    except ImportError:
        return None
    cap = cv2.VideoCapture(str(ruta_video))
    try:
        fps = cap.get(cv2.CAP_PROP_FPS) or 30
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(t * fps))
        ok, img = cap.read()
        if not ok:
            return None
        carpeta.mkdir(parents=True, exist_ok=True)
        destino = carpeta / f"{int(round(t * 10)):04d}.jpg"
        cv2.imwrite(str(destino), img)
        return destino.as_posix()
    finally:
        cap.release()


def _duracion(ruta_video: Path) -> Optional[float]:
    try:
        import cv2
        cap = cv2.VideoCapture(str(ruta_video))
        n, fps = cap.get(cv2.CAP_PROP_FRAME_COUNT), cap.get(cv2.CAP_PROP_FPS)
        cap.release()
        return n / fps if fps and n > 0 else None
    except Exception:
        return None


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

    brutos = resp.get("danos", []) if isinstance(resp, dict) else resp if isinstance(resp, list) else []
    duracion = _duracion(ruta)
    carpeta = DIR_FRAMES / ruta.stem / "frames"
    danos, avisos = [], []
    for d in brutos:
        if not isinstance(d, dict):
            continue
        t = _num(d.get("timestamp_s"))
        if t is not None and duracion and duracion > 0 and not 0 <= t <= duracion + 0.5:
            t = None
        conf = _num(d.get("confianza"))
        dano = {
            "id": len(danos) + 1,
            "pieza": str(d.get("pieza") or "desconocida").strip().lower().replace(" ", "_"),
            "lado": _enum(d.get("lado"), LADOS),
            "tipo": _enum(d.get("tipo"), TIPOS, "otro"),
            "gravedad": _enum(d.get("gravedad"), GRAVEDADES),
            "descripcion": d.get("descripcion"),
            "timestamp_s": t,
            "frame": _guardar_frame(ruta, t, carpeta) if guardar_frames and t is not None else None,
            "confianza": None if conf is None else max(0.0, min(1.0, conf)),
        }
        danos.append(dano)
    if not danos:
        avisos.append("No se han detectado daños: revisa el vídeo por si acaso")
    return {"danos": danos, "avisos": avisos}

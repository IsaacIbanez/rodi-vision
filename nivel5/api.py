"""Level 5: 360° video of the car -> damage sheet (the format of Rodi's damage sheets). Paused (D-015).

    from nivel5.api import detectar
    detectar("data/propio/nivel5/recorrido.mp4")

1. Gemini watches the whole video and returns: the walk-around (which part of the car is seen in
   each segment: Rodi does not always start at the front), the damages (part from a closed list,
   zone as free text like Rodi's sheets, type, severity, confidence, time range), the vehicle and
   the plate.
2. `lado` comes from the part; if the part has no side (roof, other), from the walk-around segment.
   If part and segment disagree, a warning is added (never corrected blindly).
3. Repeated damages are merged (same part and overlapping times or same type).
4. The sharpest frame of each damage is saved in data/cache/nivel5/<video>/ (served by the backend
   as `frames/<video>/<file>`).
Never raises: {"danos": [], "avisos": [...]}. Contract: docs/CONTRATOS.md ("Nivel 5").
Part list and extra fields: nivel5/README.md. Not local-first yet: Gemini only (docs/LOCAL.md).
"""
from __future__ import annotations

import difflib
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor, wait
import re
import time
from pathlib import Path
from typing import Optional

from core import llm

LADOS = ("delante", "detras", "izquierda", "derecha")
TIPOS = ("rayon", "golpe", "abolladura", "rotura", "llanta_rascada", "picotazo", "pintura",
         "optica_opaca", "falta_pieza", "otro")  # D-012
GRAVEDADES = ("leve", "media", "grave")
VISTAS = ("frontal", "trasera", "lateral_izquierdo", "lateral_derecho", "techo", "detalle")
DIR_FRAMES = Path(__file__).resolve().parents[1] / "data" / "cache" / "nivel5"  # absolute: same dir the backend serves (T-145)

_DELANTE = ("parachoques_delantero", "capo", "parabrisas", "rejilla",
            "faro_delantero_izquierdo", "faro_delantero_derecho")
_DETRAS = ("parachoques_trasero", "maletero", "luna_trasera",
           "piloto_trasero_izquierdo", "piloto_trasero_derecho")
_LATERALES_F = ("aleta_delantera", "aleta_trasera", "puerta_delantera", "puerta_trasera",
                "llanta_delantera", "llanta_trasera")
_LATERALES_M = ("cristal_delantero", "cristal_trasero", "retrovisor", "estribo")
# Closed list of parts -> their own side (None = depends on where it is seen).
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


PROMPT_FRAMES = f"""Eres perito de un taller y haces la ficha de entrada de un coche. Te paso {{n}} fotogramas
consecutivos de un vídeo en el que se da la vuelta al coche (360°): {{etiquetas}}.
Izquierda/derecha son SIEMPRE las del coche (las del conductor sentado mirando hacia delante).
Busca con lupa desperfectos REALES, también los leves: rozaduras y rayadas (en paragolpes, esquinas, puertas,
bajo los faros), golpes y abolladuras (chapa o paragolpes hundidos, pliegues, reflejos deformados), grietas o
piezas desencajadas, llantas rascadas en el borde, picotazos, pintura o barniz quemado/descolorido/desconchado,
faros amarillentos u opacos, piezas que faltan (tapacubos, embellecedores).
NO cuentes gotas de agua, suciedad, reflejos del entorno, sombras, pegatinas ni líneas de diseño.
Si el mismo desperfecto se ve en varios fotogramas, ponlo UNA vez (en el fotograma donde mejor se ve).
Además di hacia dónde queda el FRONTAL del coche en estos fotogramas (faros/rejilla delante, pilotos traseros
detrás): "frontal_en_la_imagen": "izquierda" si la parte delantera del coche queda a la izquierda de la imagen,
"derecha" si queda a la derecha, o null si estás viendo el coche de frente o por detrás.
Devuelve solo JSON: {{{{"vista": una de {list(VISTAS)}, "frontal_en_la_imagen": "izquierda"|"derecha"|null,
"danos": [{{{{"fotograma": número 1-{{n}},
"pieza": una de {sorted(PIEZAS)}, "zona": "como en una ficha de taller", "tipo": uno de {list(TIPOS)},
"desperfecto": "frase corta", "gravedad": uno de {list(GRAVEDADES)}, "confianza": 0-1}}}}]}}}}
Si no ves ningún desperfecto: {{{{"vista": ..., "danos": []}}}}."""
PROMPT_FRAMES = PROMPT_FRAMES.replace("{{", "{").replace("}}", "}")  # JSON braces (the f-string doubled them)


def _muestrear(ruta: Path, cada_s: float = 0.6, lado: int = 960,
               giro: Optional[dict] = None) -> list[tuple[float, Path]]:
    """Sharpest frame of each `cada_s` window, resized to `lado` px, saved in the frame cache.
    Returns [(t_seconds, jpg_path)]. `giro` (a dict) receives `sentido`: which way the camera walks round the car,
    from the optical flow of the car in the middle of the picture (T-197): +1 = the car slides to the RIGHT of the
    image (the camera moves to its left: rear → car's left side → front → right side), -1 = the other way round,
    0 = not clear. Measured on 7 videos: 76-97 % of the frame pairs agree on the sign."""
    cv2 = _cv2()
    if cv2 is None:
        return []
    carpeta = DIR_FRAMES / _id_video(ruta) / "muestras"
    carpeta.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(ruta))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    out: list[tuple[float, Path]] = []
    ventana, mejor, mejor_n, i = 0, None, -1.0, 0
    previo, desplazamientos = None, []
    try:
        while True:
            ok, img = cap.read()
            if not ok:
                break
            t = i / fps
            i += 1
            if giro is not None and i % 3 == 0:
                try:
                    h0, w0 = img.shape[:2]
                    gris = cv2.cvtColor(cv2.resize(img, (160, max(2, int(160 * h0 / w0)))), cv2.COLOR_BGR2GRAY)
                    if previo is not None and previo.shape == gris.shape:
                        flujo = cv2.calcOpticalFlowFarneback(previo, gris, None, 0.5, 3, 21, 3, 5, 1.1, 0)
                        hh, ww = gris.shape
                        centro = flujo[int(.35 * hh):int(.85 * hh), int(.15 * ww):int(.85 * ww), 0]
                        desplazamientos.append(float(_mediana(centro)))
                    previo = gris
                except Exception:  # noqa: BLE001 — the walk direction is a bonus, never a failure
                    previo = None
            w = int(t // cada_s)
            if w != ventana and mejor is not None:
                out.append(mejor)
                mejor, mejor_n = None, -1.0
            ventana = w
            if i % 2:  # half the frames are enough to find the sharpest one
                continue
            g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            n = cv2.Laplacian(cv2.resize(g, (320, int(320 * g.shape[0] / g.shape[1]))), cv2.CV_64F).var()
            if n > mejor_n:
                e = lado / max(img.shape[:2])
                peq = cv2.resize(img, None, fx=e, fy=e, interpolation=cv2.INTER_AREA) if e < 1 else img
                destino = carpeta / f"{int(round(t * 100)):06d}.jpg"
                mejor, mejor_n = (round(t, 2), (destino, peq)), n
        if mejor is not None:
            out.append(mejor)
    finally:
        cap.release()
    if giro is not None:
        a_derecha = sum(1 for d in desplazamientos if d > 0.05)
        a_izquierda = sum(1 for d in desplazamientos if d < -0.05)
        claro = len(desplazamientos) >= 20 and max(a_derecha, a_izquierda) >= 0.6 * len(desplazamientos) \
            and max(a_derecha, a_izquierda) >= 3 * min(a_derecha, a_izquierda)
        giro.update(sentido=(1 if a_derecha > a_izquierda else -1) if claro else 0,
                    pares=len(desplazamientos), a_derecha=a_derecha, a_izquierda=a_izquierda)
    res = []
    mejora = os.environ.get("RODI_N5_MEJORA") == "1"  # T-112 opt-in (dark/wet frames); measured: no recall gain, off
    for t, (destino, peq) in out:
        if mejora:
            from nivel5.mejora import mejorar
            peq2, ops = mejorar(peq)
            if ops:  # own file name, so the LLM cache never mixes raw and enhanced frames
                destino, peq = destino.with_name(f"{destino.stem}_m.jpg"), peq2
        if not destino.is_file():
            cv2.imwrite(str(destino), peq, [cv2.IMWRITE_JPEG_QUALITY, 85])
        res.append((t, destino))
    return res


def _mediana(m) -> float:
    import numpy as np
    return float(np.median(m))


HILOS = int(os.environ.get("RODI_N5_HILOS", "4"))      # parallel model calls (free tier: keep the per-minute rate low)
LOTE = int(os.environ.get("RODI_N5_LOTE", "6"))         # sampled frames per model call
PLAZO_S = float(os.environ.get("RODI_N5_PLAZO_S", "90"))  # whole frame pass gives up after this (what came back is kept)


def _pedir_lote(grupo: list[tuple[float, Path]], proveedor: str, modelo: Optional[str]):
    etiquetas = ", ".join(f"fotograma {j + 1} (t={t:.1f} s)" for j, (t, _) in enumerate(grupo))
    prompt = PROMPT_FRAMES.replace("{n}", str(len(grupo))).replace("{etiquetas}", etiquetas)
    return llm.pedir_json(prompt, imagenes=[str(pth) for _, pth in grupo], proveedor=proveedor, modelo=modelo)


def _danos_por_fotogramas(ruta: Path, proveedor: str, modelo: Optional[str], lote: int | None = None,
                          info: Optional[dict] = None) -> tuple[list[dict], list[str]]:
    """Damages found on sampled sharp frames, batches sent in parallel (T-114). A failed or late batch never fails
    the video: the others are kept and a warning says part of the video was not analysed."""
    giro: dict = {}
    muestras = _muestrear(ruta, giro=giro)
    lote = lote or LOTE
    grupos = [muestras[k:k + lote] for k in range(0, len(muestras), lote)]
    respuestas: dict[int, object] = {}
    fallidos = 0
    pool = ThreadPoolExecutor(max_workers=max(1, HILOS))
    try:
        futuros = {pool.submit(_pedir_lote, g, proveedor, modelo): i for i, g in enumerate(grupos)}
        hechos, pendientes = wait(futuros, timeout=PLAZO_S)
        errores: list[BaseException] = []
        for f in hechos:
            try:
                respuestas[futuros[f]] = f.result()
            except Exception as e:  # noqa: BLE001 — one failed batch must not lose the others
                fallidos += 1
                errores.append(e)
        fallidos += len(pendientes)
        errores += [TimeoutError("batch over the deadline")] * len(pendientes)
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    if info is not None:  # T-130: lets detectar() tell "analysis unavailable" / "partial" from "no damages"
        info.update(total=len(grupos), ok=len(respuestas), errores=errores, giro=giro)
    avisos = []
    if fallidos:
        avisos.append(f"{fallidos} de {len(grupos)} tramos del vídeo no se pudieron analizar: "
                      "revisa esa parte a mano o repite la grabación.")
    danos: list[dict] = []
    lotes: list[dict] = []
    for i, grupo in enumerate(grupos):
        if i not in respuestas:
            continue
        for k, r in _partes_lote(respuestas[i], len(grupo)):
            # Car side by geometry, not by the model's left/right (it mirrors them): looking at the car's LEFT
            # side, its front is on the LEFT of the image; looking at its RIGHT side, the front is on the RIGHT.
            lado_geo = _enum(r.get("frontal_en_la_imagen"), ("izquierda", "derecha"))
            t0, t1 = (grupo[0][0], grupo[-1][0]) if k is None else (grupo[k][0], grupo[k][0])
            lotes.append({"t0": t0, "t1": t1, "vista": _enum(r.get("vista"), VISTAS), "lado_geo": lado_geo})
            for d in r.get("danos") or []:
                if not isinstance(d, dict):
                    continue
                j = k if k is not None else int(_num(d.get("fotograma")) or 1) - 1
                j = min(max(j, 0), len(grupo) - 1)
                t = grupo[j][0]
                pieza = _pieza(d.get("pieza"))
                if lado_geo and PIEZAS.get(pieza) in ("izquierda", "derecha") and PIEZAS[pieza] != lado_geo:
                    pieza = _otro_lado(pieza)
                danos.append({**d, "pieza": pieza, "timestamp_s": t, "t_ini": t, "t_fin": t,
                              "lado_geometria": lado_geo})
    tramos = _lados_por_tramo(danos, lotes, giro.get("sentido", 0))
    _guardar_tramos(ruta, tramos, lotes, giro.get("sentido", 0))
    return danos, avisos


def _partes_lote(r, n: int) -> list[tuple[Optional[int], dict]]:
    """A batch answer as [(frame index or None, {"vista", "frontal_en_la_imagen", "danos"})]. The model is asked
    for ONE object per batch, but on some videos it answers a LIST: one object per frame, or a list with a single
    object (Isaac's street car, T-197: every batch). Read as a bare list of damages, each of those objects became
    an empty damage on part "otro" and the real damages inside them were lost."""
    if isinstance(r, dict):
        return [(None, r)]
    if not isinstance(r, list):
        return []
    objs = [x for x in r if isinstance(x, dict)]
    if objs and all(("danos" in x or "vista" in x) and "pieza" not in x for x in objs):
        por_fotograma = len(objs) == n and n > 1
        return [(k if por_fotograma else None, x) for k, x in enumerate(objs)]
    return [(None, {"danos": objs})]  # a bare list of damages


# Order of the views for each walking direction (`sentido` of `_muestrear`), as a cycle
_CICLO = {1: ("trasera", "izquierda", "frontal", "derecha"), -1: ("trasera", "derecha", "frontal", "izquierda")}


def _lado_por_giro(tramo: dict, lotes: list[dict], sentido: int) -> Optional[str]:
    """Side of a lateral stretch from the walking direction and the nearest front/rear view (the model tells
    front from rear reliably — lights, plate — but mirrors left and right)."""
    if sentido not in _CICLO:
        return None
    ciclo = _CICLO[sentido]
    mejor = None
    for b in lotes:
        if b["vista"] not in ("frontal", "trasera"):
            continue
        if b["t1"] <= tramo["t0"]:
            hueco, paso = tramo["t0"] - b["t1"], 1      # the stretch comes right after this view
        elif b["t0"] >= tramo["t1"]:
            hueco, paso = b["t0"] - tramo["t1"], -1     # the stretch comes right before this view
        else:
            continue
        if mejor is None or hueco < mejor[0]:
            mejor = (hueco, ciclo[(ciclo.index(b["vista"]) + paso) % 4])
    return mejor[1] if mejor and mejor[0] <= 8.0 else None


def _lados_por_tramo(danos: list[dict], lotes: list[dict], sentido: int = 0) -> None:
    """A 360° walk-around has two lateral stretches and they are OPPOSITE sides. Consecutive lateral batches form
    a stretch; its side = the walking direction + the nearest front/rear view when the direction is clear (T-197),
    otherwise the majority of the per-batch geometric answers (if both stretches come out equal, the weaker
    majority is flipped). Then every damage on a lateral (sided) part takes the side of its stretch."""
    tramos: list[dict] = []
    corte = False  # a front/rear view seen since the last lateral batch: the next lateral batch is the OTHER side
    for b in lotes:
        lateral = (b["vista"] or "").startswith("lateral") or b["lado_geo"] is not None
        if not lateral:
            corte = corte or (sentido in _CICLO and b["vista"] in ("frontal", "trasera")
                              and bool(tramos) and b["t0"] >= tramos[-1]["t1"])
            continue
        unir = bool(tramos) and b["t0"] - tramos[-1]["t1"] <= 4.0 and not corte
        corte = False
        if unir:
            tramos[-1]["t1"] = b["t1"]
            tramos[-1]["votos"].append(b["lado_geo"])
        else:
            tramos.append({"t0": b["t0"], "t1": b["t1"], "votos": [b["lado_geo"]]})
    for tr in tramos:
        iz, de = tr["votos"].count("izquierda"), tr["votos"].count("derecha")
        tr["lado"] = "izquierda" if iz > de else "derecha" if de > iz else None
        tr["margen"] = abs(iz - de) / max(iz + de, 1)
        por_giro = _lado_por_giro(tr, lotes, sentido)
        if por_giro:
            tr["lado"], tr["margen"] = por_giro, 2.0  # stronger than any vote
    largos = sorted(tramos, key=lambda tr: -(tr["t1"] - tr["t0"]))[:2]
    if len(largos) == 2 and largos[0]["lado"] and largos[0]["lado"] == largos[1]["lado"]:
        debil = min(largos, key=lambda tr: tr["margen"])
        debil["lado"] = "derecha" if debil["lado"] == "izquierda" else "izquierda"
    elif len(largos) == 2 and (largos[0]["lado"] is None) != (largos[1]["lado"] is None):
        conocido = largos[0] if largos[0]["lado"] else largos[1]
        otro = largos[1] if largos[0]["lado"] else largos[0]
        otro["lado"] = "derecha" if conocido["lado"] == "izquierda" else "izquierda"
    for d in danos:
        lado_pieza = PIEZAS.get(d["pieza"])
        if lado_pieza not in ("izquierda", "derecha"):
            continue
        t = d["timestamp_s"]
        tr = next((x for x in tramos if x["t0"] - 0.7 <= t <= x["t1"] + 0.7 and x.get("lado")), None)
        if tr and tr["lado"] != lado_pieza:
            d["pieza"] = _otro_lado(d["pieza"])
    return tramos


def _guardar_tramos(ruta: Path, tramos: list[dict], lotes: list[dict], sentido: int = 0) -> None:
    """Which side of the car is seen when, saved next to the sampled frames (data/cache/nivel5/<id>/tramos.json):
    `comparar` uses it to find the entry frames of the side where an exit damage looks new (T-197)."""
    try:
        vistas = [{"t0": tr["t0"], "t1": tr["t1"], "lado": tr["lado"]} for tr in tramos or [] if tr.get("lado")]
        vistas += [{"t0": b["t0"], "t1": b["t1"], "lado": _LADO_DE_VISTA[b["vista"]]} for b in lotes
                   if b["vista"] in ("frontal", "trasera")]
        destino = DIR_FRAMES / _id_video(ruta) / "tramos.json"
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(json.dumps({"sentido": sentido, "vistas": sorted(vistas, key=lambda v: v["t0"])}),
                           encoding="utf-8")
    except Exception:  # noqa: BLE001 — a convenience for comparar(), never a failure
        pass


def _otro_lado(pieza: str) -> str:
    return pieza.replace("izquierd", "#").replace("derech", "izquierd").replace("#", "derech")


# ------------------------------------------------------------------ normalisation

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
    """Free-text part -> part of the closed list (or "otro")."""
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
    """Confidence 0-1 -> the scale used in Rodi's sheets."""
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


# ------------------------------------------------------------------ video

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
        # MediaRecorder webm: no frame count -> walk through the video.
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
    """Saves the sharpest frame within t ± 0.4 s."""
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


# ------------------------------------------------------------------ merging

_ORDEN_GRAV = {None: -1, "leve": 0, "media": 1, "grave": 2}


def _solapan(a: dict, b: dict, margen: float = 1.0) -> bool:
    ai, af = a.get("t_ini"), a.get("t_fin")
    bi, bf = b.get("t_ini"), b.get("t_fin")
    if None in (ai, af, bi, bf):
        ta, tb = a.get("timestamp_s"), b.get("timestamp_s")
        return ta is not None and tb is not None and abs(ta - tb) < 2
    return ai <= bf + margen and bi <= af + margen


def _fusionar(danos: list[dict]) -> list[dict]:
    """Merges damages of the same part with the same type or overlapping times."""
    out: list[dict] = []
    for d in sorted(danos, key=lambda x: -(x["confianza"] or 0)):
        igual = next((o for o in out if o["pieza"] == d["pieza"] and d["pieza"] != "otro" and (
            (o["tipo"] == d["tipo"] and o["tipo"] != "otro") or _solapan(o, d))), None)
        if igual is None:
            out.append(dict(d, vistas=1))
            continue
        igual["vistas"] += 1
        # T-197: a dent/knock that absorbs a scrape or paint damage of the same part remembers it — if the
        # "deformation or reflection?" check of nivel5.postproceso then rejects the dent, the scrape is still real
        if (igual["tipo"] in ("golpe", "abolladura") and d["tipo"] not in ("golpe", "abolladura", "otro")
                and "alternativa" not in igual):
            igual["alternativa"] = {k: d.get(k) for k in ("tipo", "gravedad", "descripcion", "zona", "confianza",
                                                          "seguridad", "timestamp_s")}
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

MENSAJE_NO_DISPONIBLE = {
    "sin_cuota": "No se ha podido analizar el vídeo: el servicio de IA no tiene cuota ahora mismo. "
                 "Repítelo más tarde o anota los daños a mano.",
    "sin_clave": "No se ha podido analizar el vídeo: el servicio de IA no está configurado en este equipo. "
                 "Anota los daños a mano.",
    "sin_conexion": "No se ha podido analizar el vídeo: no hay conexión con el servicio de IA. "
                    "Repítelo más tarde o anota los daños a mano.",
    "video_ilegible": "No se ha podido leer el vídeo: repite la grabación.",
    "error": "No se ha podido analizar el vídeo: repite la grabación o anota los daños a mano.",
}
_RED = ("connect", "getaddrinfo", "network", "name resolution", "timed out", "timeout", "unreachable",
        "ssl", "connection", "dns", "socket")


def _motivo(errores: list) -> str:
    """Why the AI did not answer: sin_cuota > sin_clave > sin_conexion > error."""
    errores = [e for e in errores if e is not None]
    if any(isinstance(e, llm.LLMCuotaAgotada) for e in errores):
        return "sin_cuota"
    if any(isinstance(e, llm.LLMNoDisponible) for e in errores):
        return "sin_clave"
    if any(isinstance(e, (ConnectionError, TimeoutError)) or any(w in f"{type(e).__name__} {e}".lower() for w in _RED)
           for e in errores):
        return "sin_conexion"
    return "error"


def _no_disponible(motivo: str, t0: float) -> dict:
    """Contract-valid answer when there is no analysis: empty list, but NOT "no damages" (`analisis`)."""
    return {"danos": [], "avisos": [MENSAJE_NO_DISPONIBLE.get(motivo, MENSAJE_NO_DISPONIBLE["error"])],
            "analisis": "no_disponible", "motivo": motivo, "motor_usado": "ninguno",
            "tiempo_s": round(time.time() - t0, 1)}


def detectar(ruta_video: str, proveedor: str = "gemini", modelo: str | None = None,
             guardar_frames: bool = True) -> dict:
    """Level 5. Never raises (no key / no quota / no network → `analisis: "no_disponible"` + `motivo`, T-130).
    Root status fields: `analisis` = completo | parcial | no_disponible, `motivo` (when not completo),
    `motor_usado` = gemini | ninguno, `tiempo_s`."""
    t0 = time.time()
    try:
        out = _detectar(ruta_video, proveedor, modelo, guardar_frames, t0)
    except Exception as e:  # noqa: BLE001 — /api/n5 must never answer 500
        return _no_disponible(_motivo([e]), t0)
    out["tiempo_s"] = round(time.time() - t0, 1)
    return out


def _detectar(ruta_video: str, proveedor: str, modelo: Optional[str], guardar_frames: bool, t0: float) -> dict:
    ruta = Path(ruta_video)
    if not ruta.is_file():
        out = _no_disponible("video_ilegible", t0)
        out["avisos"] = [f"No se encuentra el vídeo: {ruta_video}"]
        return out
    por_frames = os.environ.get("RODI_N5_MODO", "frames") == "frames"
    info: dict = {}
    # T-114: the frame pass runs while the whole-video pass (upload + walk-around/plate/vehicle) is in flight.
    fondo = ThreadPoolExecutor(max_workers=1)
    fut_frames = fondo.submit(_danos_por_fotogramas, ruta, proveedor, modelo, None, info) if por_frames else None
    fondo.shutdown(wait=False)
    try:
        resp = llm.pedir_json(PROMPT, video=ruta, proveedor=proveedor, modelo=modelo)
        error_video = None
    except Exception as e:  # no key, quota, unreadable video, D-006... -> never raises
        resp, error_video = {}, e
    danos_f, avisos_f = [], []
    error_frames = None
    if fut_frames is not None:
        try:
            danos_f, avisos_f = fut_frames.result()
        except Exception as e:  # noqa: BLE001
            error_frames = e
    errores = [error_video, error_frames] + list(info.get("errores") or [])
    lotes_ok, lotes = info.get("ok", 0), info.get("total", 0)
    if por_frames:
        sin_analisis = lotes_ok == 0 and (lotes > 0 or error_video is not None or error_frames is not None)
        parcial = not sin_analisis and (lotes_ok < lotes or error_video is not None)
    else:
        sin_analisis, parcial = error_video is not None, False
    if sin_analisis:
        return _no_disponible(_motivo(errores), t0)
    if isinstance(resp, list):
        resp = {"danos": resp}
    if not isinstance(resp, dict):
        resp = {}
    duracion = _duracion(ruta)
    recorrido = _recorrido(resp.get("recorrido"))
    avisos: list[str] = []
    if error_video is not None:
        avisos.append("No se pudo leer la matrícula ni el recorrido del vídeo; los daños sí se han analizado.")
    # T-092: damages from sharp sampled frames, batch by batch (the whole-video pass is too conservative: it
    # found 1 of 11 damages on Rodi's sheets); the whole-video answer keeps the walk-around, plate and vehicle.
    if por_frames:
        resp["danos"] = danos_f
        avisos += avisos_f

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
        elif (not por_frames and lado_vista in ("izquierda", "derecha") and lado in ("izquierda", "derecha")
              and lado_vista != lado):
            # whole-video mode only: in frame mode the side comes from geometry, and the model's walk-around is
            # the mirrored one on Rodi's videos (T-177) → this warning would only confuse the receptionist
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

    # T-108: precision post-processing — canonical names, duplicate merge (also adjacent parts), and a
    # "deformation or reflection?" second look at each dent/knock on its frame (RODI_N5_SIN_VERIFICAR=1 = off).
    from nivel5.postproceso import limpiar
    _precalentar_verificacion(danos)
    danos = limpiar(danos, frames_dir=DIR_FRAMES)
    out: dict = {"danos": danos, "avisos": avisos, "analisis": "parcial" if parcial else "completo",
                 "motor_usado": proveedor}
    if parcial:
        out["motivo"] = _motivo(errores)
    mat = resp.get("matricula")
    if isinstance(mat, str) and len(re.sub(r"\W", "", mat)) >= 4:
        out["matricula"] = re.sub(r"\s+", " ", mat.strip().upper())
    if isinstance(resp.get("vehiculo"), str) and resp["vehiculo"].strip():
        out["vehiculo"] = resp["vehiculo"].strip()
    if recorrido:
        out["recorrido"] = recorrido
    if not danos:
        avisos.append("No se han detectado daños en la parte analizada: revisa el resto a mano" if parcial
                      else "No se han detectado daños: revisa el vídeo por si acaso")
    if duracion and duracion < 8:
        avisos.append("Vídeo muy corto: da la vuelta completa al coche (20-60 s)")
    return out


def _precalentar_verificacion(danos: list[dict]) -> None:
    """T-114: limpiar() checks each dent/knock/rim scuff with one model call, one after another. Run the same calls first in
    parallel (identical prompt + frame → limpiar() then reads them from the LLM cache). Never raises."""
    try:
        from nivel5 import postproceso as pp
        if os.environ.get("RODI_N5_SIN_VERIFICAR") == "1":
            return
        candidatos = []
        for d in danos:
            c = dict(d)
            c["pieza"] = pp.canonical(c.get("pieza"))
            if c.get("tipo") in pp.VERIFIED_TYPES and pp._frame_path(c, DIR_FRAMES) is not None:
                candidatos.append(c)
        if len(candidatos) < 2:
            return
        with ThreadPoolExecutor(max_workers=max(1, HILOS)) as pool:
            list(pool.map(lambda c: pp._looks_real(c, DIR_FRAMES), candidatos))
    except Exception:  # noqa: BLE001 — only a speed-up
        return


# ------------------------------------------------------------------ check-in vs. check-out

def _lateral(pieza: str) -> Optional[str]:
    return "izquierda" if "izquierd" in pieza else "derecha" if "derech" in pieza else None


# T-129: types that the model swaps between two runs of the same damage (a scratch read as paint damage, a knock as a
# dent). "otro" only matches "otro": a piece of tape on a door that already had a scratch must come out as NEW.
_GRUPO_TIPO = {"rayon": "superficie", "pintura": "superficie", "picotazo": "superficie",
               "golpe": "deformacion", "abolladura": "deformacion", "rotura": "deformacion"}
# Neighbouring parts (without side): one damage at the border is reported on either of them.
_VECINAS = {frozenset(p) for p in (
    ("aleta_delantera", "llanta_delantera"), ("aleta_delantera", "puerta_delantera"),
    ("aleta_delantera", "parachoques_delantero"), ("puerta_delantera", "puerta_trasera"),
    ("puerta_trasera", "aleta_trasera"), ("aleta_trasera", "llanta_trasera"), ("aleta_trasera", "parachoques_trasero"),
    ("aleta_trasera", "maletero"), ("estribo", "puerta_delantera"), ("estribo", "puerta_trasera"))}


def _sin_lado(pieza: str) -> str:
    return re.sub(r"_(izquierd|derech)[ao]$", "", pieza)


def _norm_dano(d: dict) -> dict:
    from nivel5.postproceso import _side_from_part, canonical
    x = dict(d)
    x["pieza"] = canonical(x.get("pieza"))
    x["lado"] = _side_from_part(x["pieza"], x.get("lado"))
    return x


def _mismo_dano(a: dict, b: dict, vecinas: bool = True) -> bool:
    """Same damage in two videos: same part (or a neighbouring part on the same side, if `vecinas`) and a
    compatible type. Part names are compared after canonicalisation (paragolpes = parachoques…)."""
    a, b = _norm_dano(a), _norm_dano(b)
    if a["pieza"] == "otro" or b["pieza"] == "otro":
        return False
    ta, tb = a.get("tipo"), b.get("tipo")
    if not (ta == tb or (_GRUPO_TIPO.get(ta) is not None and _GRUPO_TIPO.get(ta) == _GRUPO_TIPO.get(tb))):
        return False
    if a["pieza"] == b["pieza"]:
        return True
    la, lb = _lateral(a["pieza"]), _lateral(b["pieza"])
    return (vecinas and (la == lb or None in (la, lb))
            and frozenset((_sin_lado(a["pieza"]), _sin_lado(b["pieza"]))) in _VECINAS)


PROMPT_YA_ESTABA = (
    "Eres perito de un taller y comparas la SALIDA de un coche con su ENTRADA. La imagen 1 es de la salida: en la "
    "pieza «{pieza}» se ha marcado «{tipo}» ({descripcion}). Las imágenes 2 a {n} son del MISMO coche a la entrada, "
    "por el mismo lado. Una cinta, pegatina o marca pegada que no estaba a la entrada cuenta igual que un "
    "desperfecto. Decir que algo es NUEVO es acusar al taller: hace falta verlo claro. Responde "
    'SOLO JSON: {{"ya_estaba": true|false|null, "seguro": 0-1, "motivo": "texto corto"}}. '
    "true = en alguna imagen de la entrada se ve el mismo desperfecto en la misma zona (aunque cambien la luz o el "
    "ángulo). false = SOLO si se cumplen las dos cosas: el desperfecto se ve con claridad en la imagen 1 (no es un "
    "reflejo, una sombra, suciedad ni el efecto de la luz) Y esa misma zona se ve con claridad, de cerca, en la "
    "entrada y allí NO está. null = cualquier otro caso (el desperfecto no se aprecia bien en la imagen 1, o esa "
    "zona no se ve bien, se ve de lejos o con otra luz en la entrada).")
PLAZO_COMPARAR_S = 25.0
MAX_VERIFICAR_NUEVOS = 6


def _id_de(danos: list[dict]) -> Optional[str]:
    """Video id of a detectar() result, from the saved frame of any of its damages (frames/<id>/NN_tttt.jpg)."""
    for d in danos:
        m = re.search(r"frames/([^/]+)/", str(d.get("frame") or ""))
        if m:
            return m.group(1)
    return None


def _tramos_de(vid: str) -> tuple[int, list[dict]]:
    """(walking direction, [{t0, t1, lado}]) saved by detectar() for that video; (0, []) if there is none."""
    try:
        d = json.loads((DIR_FRAMES / vid / "tramos.json").read_text(encoding="utf-8"))
        return int(d.get("sentido") or 0), [v for v in d.get("vistas") or [] if v.get("lado")]
    except Exception:  # noqa: BLE001
        return 0, []


def _frames_de_entrada(vid: str, lado: Optional[str], n: int = 4, vid_salida: Optional[str] = None,
                       t_salida: Optional[float] = None) -> list[Path]:
    """Up to `n` sampled frames of the entry video that show `lado`. When the exit video's stretches are known
    too, the frames NEAREST to the same place along that side: the damage was seen at a fraction f of the exit
    stretch, so it is at f of the entry stretch (1 - f if the two walks go opposite ways) — a close view of the
    same panel instead of four views spread over the whole side."""
    sentido_e, vistas = _tramos_de(vid)
    try:
        tiempos = sorted((int(f.stem.split("_")[0]) / 100.0, f) for f in (DIR_FRAMES / vid / "muestras").glob("*.jpg")
                         if f.stem.split("_")[0].isdigit())
    except Exception:  # noqa: BLE001
        return []
    mias = [v for v in vistas if v["lado"] == lado]
    if not mias or not tiempos:
        return []
    tramo = max(mias, key=lambda v: v["t1"] - v["t0"])
    dentro = [(t, f) for t, f in tiempos if tramo["t0"] - 0.4 <= t <= tramo["t1"] + 0.4]
    if len(dentro) <= n:
        return [f for _, f in dentro]
    objetivo = None
    if vid_salida and t_salida is not None:
        sentido_s, vistas_s = _tramos_de(vid_salida)
        suyo = next((v for v in vistas_s if v["lado"] == lado and v["t0"] - 0.7 <= t_salida <= v["t1"] + 0.7), None)
        if suyo and sentido_e and sentido_s and suyo["t1"] > suyo["t0"]:
            f = min(1.0, max(0.0, (t_salida - suyo["t0"]) / (suyo["t1"] - suyo["t0"])))
            if sentido_e != sentido_s:
                f = 1.0 - f
            objetivo = tramo["t0"] + f * (tramo["t1"] - tramo["t0"])
    if objetivo is None:
        return [dentro[int(round(k * (len(dentro) - 1) / (n - 1)))][1] for k in range(n)]
    cerca = sorted(sorted(dentro, key=lambda tf: abs(tf[0] - objetivo))[:n])
    return [f for _, f in cerca]


def _ya_estaba(dano: dict, vid_entrada: str, vid_salida: Optional[str] = None) -> Optional[bool]:
    """Was this exit damage already there at the entry? True / False / None (cannot tell: no frames, no key, the
    area is not visible at the entry). One model call with the exit frame + the entry frames of that side."""
    frame = DIR_FRAMES / str(dano.get("frame") or "").split("frames/", 1)[-1]
    entrada = _frames_de_entrada(vid_entrada, dano.get("lado") or PIEZAS.get(_pieza(dano.get("pieza"))),
                                 vid_salida=vid_salida, t_salida=_num(dano.get("timestamp_s")))
    if not dano.get("frame") or not frame.is_file() or not entrada:
        return None
    try:
        r = llm.pedir_json(PROMPT_YA_ESTABA.format(pieza=str(dano.get("pieza")).replace("_", " "), tipo=dano.get("tipo"),
                                                   descripcion=dano.get("descripcion") or "sin descripción",
                                                   n=len(entrada) + 1),
                           imagenes=[str(frame)] + [str(f) for f in entrada])
        if isinstance(r, list) and r:
            r = r[0]
        v = r.get("ya_estaba") if isinstance(r, dict) else None
        return v if isinstance(v, bool) else None
    except Exception:  # noqa: BLE001 — no key, quota, network: the comparison stays as the name matching left it
        return None


def _verificar_nuevos(nuevos: list[dict], ent: list[dict], sal: list[dict]) -> tuple[list[dict], list[dict]]:
    """(new, already there). Two passes of the detector over the same car never report the same subset of
    damages, so "only at the exit" is not "new" yet (T-197: 8 false new damages between two videos of the same
    untouched car): each candidate is looked up in the entry frames of the same place. Seen there → already there.
    Clearly absent there → new. Cannot tell → still new (nothing is hidden) but flagged `sin_confirmar`.
    Needs both videos' frames in this server's cache; otherwise everything stays as the name matching left it."""
    vid, vid_s = _id_de(ent), _id_de(sal)
    if not nuevos or not vid or os.environ.get("RODI_N5_SIN_VERIFICAR") == "1":
        return nuevos, []
    candidatos = nuevos[:MAX_VERIFICAR_NUEVOS]
    pool = ThreadPoolExecutor(max_workers=max(1, HILOS))
    try:
        futuros = [pool.submit(_ya_estaba, d, vid, vid_s) for d in candidatos]
        wait(futuros, timeout=PLAZO_COMPARAR_S)
        veredictos = [f.result() if f.done() and not f.exception() else None for f in futuros]
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    veredictos += [None] * (len(nuevos) - len(candidatos))
    if all(v is None for v in veredictos):
        return nuevos, []  # nothing could be checked (no frames / no key): exactly the old behaviour
    siguen = [d if v is False else dict(d, sin_confirmar=True) for d, v in zip(nuevos, veredictos) if v is not True]
    estaban = [dict(d, visto_en_entrada=True) for d, v in zip(nuevos, veredictos) if v is True]
    return siguen, estaban


def comparar(antes, despues) -> dict:
    """New damages between check-in and check-out at the workshop.

    `antes`/`despues`: video path or a `detectar` result. Returns
    {"nuevos": [...], "agravados": [...], "ya_estaban": [...], "desaparecidos": [...], "avisos": [...]}.
    A damage that was already there but got more severe goes into `agravados`; an entry damage not seen at the exit
    goes into `desaparecidos` (T-129). Matching ignores time and walk-around direction: same part first, then a
    neighbouring part; an exit damage that repeats an already matched entry damage (one damage reported twice) is
    not new.
    """
    a = detectar(antes) if isinstance(antes, (str, Path)) else antes
    d = detectar(despues) if isinstance(despues, (str, Path)) else despues
    avisos = [f"entrada: {x}" for x in a.get("avisos", [])] +              [f"salida: {x}" for x in d.get("avisos", [])]
    ent, sal = list(a.get("danos", [])), list(d.get("danos", []))
    libres = list(range(len(ent)))
    pares: dict[int, int] = {}
    for vecinas in (False, True):
        for j, dano in enumerate(sal):
            if j in pares:
                continue
            i = next((i for i in libres if _mismo_dano(ent[i], dano, vecinas)), None)
            if i is not None:
                pares[j] = i
                libres.remove(i)
    nuevos, agravados, ya = [], [], []
    for j, dano in enumerate(sal):
        if j not in pares:
            if any(_mismo_dano(ent[i], dano) for i in pares.values()):
                ya.append(dict(dano, repetido=True))   # the same entry damage reported twice at the exit
            else:
                nuevos.append(dano)
            continue
        par = ent[pares[j]]
        if _ORDEN_GRAV.get(dano.get("gravedad"), -1) > _ORDEN_GRAV.get(par.get("gravedad"), -1):
            agravados.append(dict(dano, gravedad_antes=par.get("gravedad")))
        else:
            ya.append(dano)
    desaparecidos = [ent[i] for i in libres]
    nuevos, vistos = _verificar_nuevos(nuevos, ent, sal)
    ya += vistos
    if nuevos:
        avisos.append(f"{len(nuevos)} daño(s) nuevo(s) respecto a la entrada: revisar con el cliente")
    dudosos = sum(1 for d in nuevos if d.get("sin_confirmar"))
    if dudosos:  # only at the exit, and that place is not clear enough in the entry video to say "new" for sure
        avisos.append(f"{dudosos} de ellos sin confirmar: esa zona no se ve bien en el vídeo de entrada")
    return {"nuevos": nuevos, "agravados": agravados, "ya_estaban": ya, "desaparecidos": desaparecidos,
            "avisos": avisos}

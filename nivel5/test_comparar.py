"""T-129: robustness of nivel5.api.comparar(entry, exit) with synthetic exit sheets built from the cached detections
of Rodi's videos (data/rodi/nivel5/auditoria/<video>_deteccion.json). No LLM call, no video decoding.

Expected in every family: only the added damage is NEW, the removed one is GONE, everything else is SAME.
"""
import copy
import json
from pathlib import Path

import pytest

from nivel5 import api

AUD = Path(__file__).resolve().parents[1] / "data/rodi/nivel5/auditoria"
VIDEOS = ("elisenda", "jordi", "sergi")

# (f) a second real detection of jordi: same video, other frames (RODI_N5_MEJORA=1 run, from the LLM cache).
JORDI_RUN2 = [
    ["puerta_trasera_derecha", "derecha", "rayon", "leve", 0.3], ["techo", "izquierda", "pintura", "media", 5.5],
    ["puerta_delantera_derecha", "derecha", "rayon", "leve", 5.5], ["aleta_delantera_derecha", "derecha", "rayon", "leve", 12.6],
    ["llanta_delantera_derecha", "derecha", "llanta_rascada", "leve", 12.6], ["parachoques_delantero", "delante", "rayon", "leve", 17.9],
    ["capo", "delante", "pintura", "media", 20.9], ["faro_delantero_izquierdo", "izquierda", "optica_opaca", "media", 24.0],
    ["faro_delantero_derecho", "derecha", "optica_opaca", "media", 28.2], ["aleta_delantera_derecha", "derecha", "pintura", "media", 32.8],
    ["aleta_delantera_izquierda", "izquierda", "pintura", "media", 36.2], ["llanta_delantera_izquierda", "izquierda", "falta_pieza", "leve", 36.2],
    ["aleta_delantera_izquierda", "izquierda", "otro", "media", 43.3], ["estribo_izquierdo", "izquierda", "rayon", "leve", 43.9],
    ["puerta_delantera_izquierda", "izquierda", "rayon", "leve", 45.0], ["techo", "derecha", "abolladura", "media", 50.4],
    ["aleta_trasera_izquierda", "izquierda", "rayon", "leve", 61.1], ["parachoques_trasero", "detras", "rayon", "leve", 61.8],
    ["aleta_trasera_derecha", "derecha", "falta_pieza", "media", 71.0]]

TAPE = {"pieza": "puerta_trasera_izquierda", "lado": "izquierda", "tipo": "otro", "gravedad": "leve",
        "descripcion": "cinta adhesiva en la puerta", "timestamp_s": 33.0, "confianza": 0.8}


def entry(video):
    f = AUD / f"{video}_deteccion.json"
    if not f.exists():
        pytest.skip("cached detections not available")
    return json.loads(f.read_text(encoding="utf-8"))


def keys(ds):
    return sorted((d["pieza"], d["tipo"]) for d in ds)


@pytest.mark.parametrize("video", VIDEOS)
def test_a_added_damage_is_the_only_new(video):
    a = entry(video)
    d = copy.deepcopy(a)
    d["danos"].append(dict(TAPE))
    r = api.comparar(a, d)
    assert keys(r["nuevos"]) == [("puerta_trasera_izquierda", "otro")]
    assert len(r["ya_estaban"]) + len(r["agravados"]) == len(a["danos"])


@pytest.mark.parametrize("video", VIDEOS)
def test_b_removed_damage_is_gone_not_new(video):
    a = entry(video)
    d = copy.deepcopy(a)
    gone = d["danos"].pop(1)
    r = api.comparar(a, d)
    assert r["nuevos"] == []
    assert keys(r.get("desaparecidos", [])) == [(gone["pieza"], gone["tipo"])]


@pytest.mark.parametrize("video", VIDEOS)
def test_c_synonym_or_plural_part_name_is_the_same_damage(video):
    a = entry(video)
    d = copy.deepcopy(a)
    for x in d["danos"]:
        x["pieza"] = x["pieza"].replace("parachoques", "paragolpes").replace("aleta", "guardabarros")
    r = api.comparar(a, d)
    assert r["nuevos"] == [] and r.get("desaparecidos", []) == []


@pytest.mark.parametrize("video", VIDEOS)
def test_d_shifted_times_and_reversed_walk_around(video):
    a = entry(video)
    d = copy.deepcopy(a)
    dur = max(x.get("timestamp_s") or 0 for x in d["danos"]) + 5
    for x in d["danos"]:
        x["timestamp_s"] = x["t_ini"] = x["t_fin"] = round(dur - (x.get("timestamp_s") or 0) + 7, 1)
    d["danos"].reverse()
    r = api.comparar(a, d)
    assert r["nuevos"] == [] and r.get("desaparecidos", []) == []


@pytest.mark.parametrize("video", VIDEOS)
def test_e_damage_repeated_on_the_adjacent_part_is_not_new(video):
    a = entry(video)
    d = copy.deepcopy(a)
    lateral = next((x for x in d["danos"] if x["pieza"].startswith(("puerta_delantera", "aleta_trasera",
                                                                     "llanta_delantera"))), None)
    if lateral is None:
        pytest.skip("no lateral damage to duplicate")
    twin = dict(lateral)
    twin["pieza"] = (lateral["pieza"].replace("puerta_delantera", "aleta_delantera")
                     .replace("aleta_trasera", "puerta_trasera").replace("llanta_delantera", "aleta_delantera"))
    d["danos"].append(twin)
    r = api.comparar(a, d)
    assert r["nuevos"] == []


def test_f_same_car_detected_twice_gives_almost_no_new():
    a = entry("jordi")
    d = {"danos": [{"pieza": p, "lado": l, "tipo": t, "gravedad": g, "timestamp_s": s} for p, l, t, g, s in JORDI_RUN2]}
    r = api.comparar(a, d)
    # Two runs of the same video: what remains NEW is the model's run-to-run noise (a damage seen in one run only:
    # here a missing trim "otro" and a rim scratch). Before T-129 it was 6 of 19.
    assert len(r["nuevos"]) <= 2, keys(r["nuevos"])

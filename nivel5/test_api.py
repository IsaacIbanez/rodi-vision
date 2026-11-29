from pathlib import Path
import numpy as np
import pytest

from core.esquemas import validar
from nivel5 import api


@pytest.fixture
def video(tmp_path, monkeypatch):
    cv2 = pytest.importorskip("cv2")
    ruta = tmp_path / "coche.mp4"
    w = cv2.VideoWriter(str(ruta), cv2.VideoWriter_fourcc(*"mp4v"), 10, (64, 48))
    for i in range(200):  # 20 s
        w.write(np.full((48, 64, 3), i % 250, np.uint8))
    w.release()
    monkeypatch.setattr(api, "DIR_FRAMES", tmp_path / "frames")
    monkeypatch.setenv("RODI_N5_MODO", "video")  # these tests stub the whole-video answer
    return ruta


def _resp(monkeypatch, resp):
    monkeypatch.setattr(api.llm, "pedir_json", lambda *a, **k: resp)


def test_normalises_and_saves_frame(video, monkeypatch, tmp_path):
    _resp(monkeypatch, {"primer_lateral": "izquierda", "matricula": " 1234 abc ", "danos": [
        {"pieza": "Parachoques Delantero", "lado": "frontal", "tipo": "arañazo",
         "gravedad": "Leve", "descripcion": "Rayón 20 cm", "timestamp_s": "0.8", "confianza": 0.7},
        {"pieza": "rueda trasera izquierda", "tipo": "llanta_rascada",
         "gravedad": "media", "timestamp_s": 99, "confianza": 1.4},
        "basura",
    ]})
    r = api.detectar(str(video))
    assert validar(5, r)[1] == []
    assert r["matricula"] == "1234 ABC"
    d1, d2 = r["danos"]
    assert (d1["id"], d1["pieza"], d1["lado"], d1["tipo"], d1["gravedad"]) == (
        1, "parachoques_delantero", "delante", "rayon", "leve")
    assert d1["frame"].startswith("frames/") and d1["frame"].endswith("_0008.jpg")
    archivo = tmp_path / "frames" / d1["frame"].removeprefix("frames/")
    assert archivo.is_file()
    assert d2["pieza"] == "llanta_trasera_izquierda" and d2["lado"] == "izquierda"
    assert d2["timestamp_s"] is None and d2["frame"] is None  # outside the video
    assert d2["confianza"] == 1.0


def test_side_from_walk_around(video, monkeypatch):
    # Rodi-style walk-around that starts at the rear.
    _resp(monkeypatch, {"recorrido": [
        {"vista": "trasera", "t_ini": 0, "t_fin": 4}, {"vista": "lateral izquierdo", "t_ini": 4, "t_fin": 9},
        {"vista": "frontal", "t_ini": 9, "t_fin": 13}, {"vista": "lateral_derecho", "t_ini": 13, "t_fin": 20}],
        "vehiculo": "Renault Clio V (azul)", "danos": [
        {"pieza": "puerta_delantera_derecha", "tipo": "golpe", "timestamp_s": 6, "confianza": 0.8,
         "zona": "Puerta delantera derecha", "desperfecto": "Golpe", "t_ini": 5, "t_fin": 7},
        {"pieza": "techo", "tipo": "otro", "timestamp_s": 15, "confianza": 0.4,
         "desperfecto": "Pintura quemada"},
    ]})
    r = api.detectar(str(video), guardar_frames=False)
    d1, d2 = r["danos"]
    assert d1["pieza"] == "puerta_delantera_derecha" and d1["lado"] == "derecha"  # not corrected
    assert any("comprobar el lado" in a for a in r["avisos"])
    assert d1["donde_se_ve"] == "0:05-0:07" and d1["seguridad"] == "media-alta"
    assert d1["zona"] == "Puerta delantera derecha"
    assert d2["lado"] == "derecha" and d2["seguridad"] == "media-baja"
    assert d2["descripcion"] == "Pintura quemada"
    assert r["vehiculo"] == "Renault Clio V (azul)" and r["recorrido"][1]["vista"] == "lateral_izquierdo"
    assert validar(5, r)[1] == []


def test_merges_duplicates(video, monkeypatch):
    _resp(monkeypatch, {"danos": [
        {"pieza": "aleta_trasera_derecha", "tipo": "rayon", "gravedad": "leve",
         "timestamp_s": 14, "confianza": 0.6},
        {"pieza": "aleta_trasera_derecha", "tipo": "rayon", "gravedad": "media",
         "timestamp_s": 15.5, "confianza": 0.9},
        {"pieza": "otro", "tipo": "otro", "timestamp_s": 3, "confianza": 0.3},
        {"pieza": "otro", "tipo": "otro", "timestamp_s": 3.5, "confianza": 0.3},
    ]})
    r = api.detectar(str(video), guardar_frames=False)
    aletas = [d for d in r["danos"] if d["pieza"] == "aleta_trasera_derecha"]
    assert len(aletas) == 1 and aletas[0]["vistas"] == 2
    assert aletas[0]["timestamp_s"] == 15.5 and aletas[0]["gravedad"] == "media"
    assert sum(d["pieza"] == "otro" for d in r["danos"]) == 2  # "otro" is not merged
    assert [d["id"] for d in r["danos"]] == [1, 2, 3]


def test_part_synonyms():
    assert api._pieza("Paragolpes trasero") == "parachoques_trasero"
    assert api._pieza("espejo izquierdo") == "retrovisor_izquierdo"
    assert api._pieza("faro derecho") == "faro_delantero_derecho"
    assert api._pieza("ventanilla trasera derecha") == "cristal_trasero_derecho"
    assert api._pieza("cosa rara") == "otro"
    assert all(("delanter" in p or "traser" in p or "izquierd" in p or "derech" in p)
               or l is None or p in ("capo", "parabrisas", "rejilla", "maletero", "luna_trasera")
               for p, l in api.PIEZAS.items())


def test_missing_video_never_raises():
    r = api.detectar("no_existe.mp4")
    assert r["danos"] == [] and r["avisos"]


def test_llm_error_never_raises(video, monkeypatch):
    def falla(*a, **k):
        raise RuntimeError("cuota")
    monkeypatch.setattr(api.llm, "pedir_json", falla)
    r = api.detectar(str(video))
    assert r["danos"] == [] and "No se ha podido" in r["avisos"][0]
    assert r["analisis"] == "no_disponible" and r["motivo"] == "error"
    assert validar(5, r)[1] == []


def _d(pieza, tipo="rayon", gravedad="leve", t=1.0):
    return {"id": 1, "pieza": pieza, "lado": None, "tipo": tipo, "gravedad": gravedad,
            "timestamp_s": t, "confianza": 0.8}


def test_compare():
    antes = {"danos": [_d("parachoques_delantero"), _d("puerta_delantera_izquierda", "golpe")],
             "avisos": []}
    despues = {"danos": [_d("parachoques_delantero"),
                         _d("aleta_delantera_izquierda", "golpe", "media"),  # neighbour -> same
                         _d("retrovisor_derecho", "rotura", "grave")], "avisos": []}
    r = api.comparar(antes, despues)
    assert [x["pieza"] for x in r["nuevos"]] == ["retrovisor_derecho"]
    assert [x["pieza"] for x in r["agravados"]] == ["aleta_delantera_izquierda"]
    assert r["agravados"][0]["gravedad_antes"] == "leve"
    assert [x["pieza"] for x in r["ya_estaban"]] == ["parachoques_delantero"]
    assert any("nuevo" in a for a in r["avisos"])


def test_compare_different_sides_do_not_match():
    r = api.comparar({"danos": [_d("puerta_delantera_izquierda")]},
                     {"danos": [_d("puerta_delantera_derecha")]})
    assert len(r["nuevos"]) == 1


def test_evaluate_matching():
    from nivel5.evaluar import emparejar, pieza_real
    assert pieza_real("puerta trasera", "izq") == ("puerta_trasera_izquierda", "izquierda")
    assert pieza_real("retrovisor", "derecha") == ("retrovisor_derecho", "derecha")
    assert pieza_real("paragolpes delantero", "delante") == ("parachoques_delantero", "delante")
    reales = [{"pieza": "puerta_trasera_izquierda", "lado": "izquierda"},
              {"pieza": "parachoques_delantero", "lado": "delante"},
              {"pieza": "retrovisor_derecho", "lado": "derecha"}]
    det = [{"pieza": "parachoques_delantero", "lado": "delante"},
           {"pieza": "aleta_trasera_izquierda", "lado": "izquierda"},
           {"pieza": "capo", "lado": "delante"}]
    e = emparejar(reales, det)
    assert len(e["exactos"]) == 1 and len(e["zona"]) == 1
    assert [d["pieza"] for d in e["falsos_positivos"]] == ["capo"]
    assert [r["pieza"] for r in e["no_detectados"]] == ["retrovisor_derecho"]



def test_frame_mode_side_by_geometry(video, monkeypatch):
    """T-092: frame batches; the car side comes from where the FRONT is in the image, not from the model's
    left/right (it mirrors them on Rodi's videos)."""
    monkeypatch.setenv("RODI_N5_MODO", "frames")

    def fake(prompt, imagenes=(), video=None, **k):
        if video is not None:  # whole-video pass: walk-around, plate, vehicle only
            return {"recorrido": [], "matricula": "1234 ABC", "danos": []}
        return {"vista": "lateral_derecho", "frontal_en_la_imagen": "derecha", "danos": [
            {"fotograma": 2, "pieza": "puerta delantera izquierda", "tipo": "rayon", "gravedad": "leve",
             "confianza": 0.8, "desperfecto": "rayada"}]}

    monkeypatch.setattr(api.llm, "pedir_json", fake)
    r = api.detectar(str(video), guardar_frames=False)
    assert r["danos"], r
    assert r["danos"][0]["pieza"] == "puerta_delantera_derecha" and r["danos"][0]["lado"] == "derecha"
    assert r["matricula"] == "1234 ABC"



def test_two_lateral_stretches_get_opposite_sides():
    """Both lateral stretches voted 'izquierda': the weaker majority is flipped, and damages follow their stretch."""
    lotes = [{"t0": 0, "t1": 3, "vista": "lateral_izquierdo", "lado_geo": "izquierda"},
             {"t0": 3.6, "t1": 6, "vista": "lateral_izquierdo", "lado_geo": "izquierda"},
             {"t0": 7, "t1": 10, "vista": "frontal", "lado_geo": None},
             {"t0": 11, "t1": 14, "vista": "frontal", "lado_geo": None},
             {"t0": 20, "t1": 23, "vista": "lateral_derecho", "lado_geo": "izquierda"},
             {"t0": 23.6, "t1": 26, "vista": "lateral_derecho", "lado_geo": "derecha"},
             {"t0": 26.6, "t1": 29, "vista": "lateral_derecho", "lado_geo": "izquierda"}]
    danos = [{"pieza": "puerta_delantera_izquierda", "timestamp_s": 24.0},
             {"pieza": "puerta_trasera_derecha", "timestamp_s": 2.0},
             {"pieza": "capo", "timestamp_s": 8.0}]
    api._lados_por_tramo(danos, lotes)
    assert danos[0]["pieza"] == "puerta_delantera_derecha"  # second stretch flipped to 'derecha'
    assert danos[1]["pieza"] == "puerta_trasera_izquierda"  # first stretch is 'izquierda'
    assert danos[2]["pieza"] == "capo"



def test_one_failed_batch_never_fails_the_video(video, monkeypatch):
    """T-114: batches run in parallel; one that raises is reported as a warning, the others are kept."""
    monkeypatch.setenv("RODI_N5_MODO", "frames")
    monkeypatch.setenv("RODI_N5_SIN_VERIFICAR", "1")
    muestras = [(i * 0.6, Path(f"f{i}.jpg")) for i in range(12)]  # 2 batches of 6
    monkeypatch.setattr(api, "_muestrear", lambda ruta: muestras)

    def fake(prompt, imagenes=(), video=None, **k):
        if video is not None:
            raise RuntimeError("upload failed")  # whole-video pass down too: frames still answer
        if "f0.jpg" in imagenes[0]:
            raise RuntimeError("429 quota")
        return {"vista": "frontal", "frontal_en_la_imagen": None, "danos": [
            {"fotograma": 1, "pieza": "capo", "tipo": "rayon", "gravedad": "leve", "confianza": 0.7}]}

    monkeypatch.setattr(api.llm, "pedir_json", fake)
    r = api.detectar(str(video), guardar_frames=False)
    assert [d["pieza"] for d in r["danos"]] == ["capo"]
    assert any("1 de 2 tramos" in a for a in r["avisos"]), r["avisos"]
    assert any("matrícula" in a for a in r["avisos"]), r["avisos"]



# ---- T-130: Level 5 without LLM (no key / quota exhausted / no network) — zero real calls

import time as _time

import pytest
from core import llm as _llm


def _frames_mode(monkeypatch, n_batches=3):
    monkeypatch.setenv("RODI_N5_MODO", "frames")
    monkeypatch.setenv("RODI_N5_SIN_VERIFICAR", "1")
    muestras = [(i * 0.6, Path(f"f{i}.jpg")) for i in range(6 * n_batches)]
    monkeypatch.setattr(api, "_muestrear", lambda ruta: muestras)


@pytest.mark.parametrize("error, motivo", [
    (_llm.LLMNoDisponible("Falta GEMINI_API_KEY en .env"), "sin_clave"),
    (_llm.LLMCuotaAgotada("Quota exhausted for gemini-3.5-flash-lite", 3600), "sin_cuota"),
    (_llm.LLMError("ConnectError: [Errno 11001] getaddrinfo failed"), "sin_conexion"),
])
def test_no_llm_is_not_no_damages(video, monkeypatch, error, motivo):
    _frames_mode(monkeypatch)

    def falla(*a, **k):
        raise error
    monkeypatch.setattr(api.llm, "pedir_json", falla)
    t = _time.time()
    r = api.detectar(str(video))
    assert _time.time() - t < 2
    assert r["danos"] == [] and r["analisis"] == "no_disponible" and r["motivo"] == motivo
    assert r["motor_usado"] == "ninguno" and "No se ha podido analizar" in r["avisos"][0]
    assert not any("No se han detectado daños" in a for a in r["avisos"])
    assert validar(5, r)[1] == []


def test_partial_when_quota_ends_midway(video, monkeypatch):
    _frames_mode(monkeypatch)

    def fake(prompt, imagenes=(), video=None, **k):
        if video is not None or "f0.jpg" not in imagenes[0]:
            raise _llm.LLMCuotaAgotada("Quota exhausted", 3600)
        return {"vista": "frontal", "danos": [{"fotograma": 1, "pieza": "capo", "tipo": "rayon", "confianza": 0.6}]}
    monkeypatch.setattr(api.llm, "pedir_json", fake)
    r = api.detectar(str(video), guardar_frames=False)
    assert [d["pieza"] for d in r["danos"]] == ["capo"]
    assert r["analisis"] == "parcial" and r["motivo"] == "sin_cuota"
    assert any("2 de 3 tramos" in a for a in r["avisos"])
    assert validar(5, r)[1] == []


def test_complete_analysis_with_no_damages(video, monkeypatch):
    _frames_mode(monkeypatch, n_batches=1)
    monkeypatch.setattr(api.llm, "pedir_json", lambda *a, **k: {"vista": "frontal", "danos": []})
    r = api.detectar(str(video), guardar_frames=False)
    assert r["danos"] == [] and r["analisis"] == "completo" and "motivo" not in r
    assert any("No se han detectado daños" in a for a in r["avisos"])


def test_internal_crash_never_raises(video, monkeypatch):
    """Whatever breaks inside (here frame extraction), /api/n5 gets a valid answer, never a 500."""
    monkeypatch.setenv("RODI_N5_MODO", "frames")

    def rompe(ruta):
        raise RuntimeError("cv2 exploded")
    monkeypatch.setattr(api, "_muestrear", rompe)
    monkeypatch.setattr(api.llm, "pedir_json", lambda *a, **k: (_ for _ in ()).throw(_llm.LLMNoDisponible("x")))
    r = api.detectar(str(video))
    assert r["analisis"] == "no_disponible" and r["danos"] == [] and validar(5, r)[1] == []


def test_missing_video_is_unreadable():
    r = api.detectar("no/existe.mp4")
    assert r["analisis"] == "no_disponible" and r["motivo"] == "video_ilegible"


def test_frames_dir_does_not_depend_on_cwd():
    """T-145: the backend serves /frames and cache_demo imports frames from ROOT/data/cache/nivel5; a relative path
    broke both when the server was started from another folder."""
    import importlib
    from nivel5 import postproceso
    root = Path(__file__).resolve().parents[1]
    api_fresh = importlib.reload(api)
    assert api_fresh.DIR_FRAMES == root / "data" / "cache" / "nivel5"
    assert postproceso.FRAMES_DIR == root / "data" / "cache" / "nivel5"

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
    monkeypatch.setattr(api, "_muestrear", lambda ruta, **k: muestras)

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
    monkeypatch.setattr(api, "_muestrear", lambda ruta, **k: muestras)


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


# ---------------------------------------------------------------- T-197: Isaac's street car (night, many damages)
def test_batch_answer_as_a_list_of_objects_is_read_frame_by_frame():
    """The model sometimes answers one object per frame (or a list with one object) instead of one per batch: the
    damages inside must be read, not turned into empty 'otro' damages."""
    per_frame = [{"vista": "trasera", "frontal_en_la_imagen": None,
                  "danos": [{"fotograma": 1, "pieza": "parachoques_trasero", "tipo": "rayon"}]},
                 {"vista": "lateral_izquierdo", "frontal_en_la_imagen": "izquierda", "danos": []},
                 {"vista": "lateral_izquierdo", "frontal_en_la_imagen": "izquierda",
                  "danos": [{"fotograma": 1, "pieza": "puerta_trasera_izquierda", "tipo": "rayon"}]}]
    parts = api._partes_lote(per_frame, 3)
    assert [k for k, _ in parts] == [0, 1, 2] and parts[2][1]["danos"][0]["pieza"] == "puerta_trasera_izquierda"
    single = api._partes_lote([{"vista": "lateral_derecho", "danos": [{"fotograma": 4, "pieza": "capo"}]}], 6)
    assert single[0][0] is None and single[0][1]["danos"][0]["fotograma"] == 4
    assert api._partes_lote({"vista": "frontal", "danos": []}, 6) == [(None, {"vista": "frontal", "danos": []})]
    bare = api._partes_lote([{"pieza": "capo", "tipo": "rayon"}], 6)          # a bare list of damages, as before
    assert bare == [(None, {"danos": [{"pieza": "capo", "tipo": "rayon"}]})]
    assert api._partes_lote("nonsense", 6) == []


def test_side_from_the_walking_direction_beats_the_models_left_and_right():
    """Rear view, then a lateral stretch the model calls the RIGHT side with the front on the right of the image.
    The car slides to the right of the picture (camera walking to its left): after the rear comes the LEFT side;
    after the front, the RIGHT one. Walking the other way round, the opposite."""
    def lotes():
        return [{"t0": 0.0, "t1": 3.0, "vista": "trasera", "lado_geo": None},
                {"t0": 3.5, "t1": 9.0, "vista": "lateral_derecho", "lado_geo": "derecha"},
                {"t0": 10.0, "t1": 16.0, "vista": "frontal", "lado_geo": None},
                {"t0": 17.0, "t1": 24.0, "vista": "lateral_derecho", "lado_geo": "derecha"}]

    def danos():
        return [{"pieza": "aleta_trasera_derecha", "timestamp_s": 5.0}, {"pieza": "puerta_delantera_derecha", "timestamp_s": 20.0},
                {"pieza": "parachoques_trasero", "timestamp_s": 1.0}]
    d = danos()
    api._lados_por_tramo(d, lotes(), 1)
    assert [x["pieza"] for x in d] == ["aleta_trasera_izquierda", "puerta_delantera_derecha", "parachoques_trasero"]
    d = danos()
    api._lados_por_tramo(d, lotes(), -1)
    assert [x["pieza"] for x in d] == ["aleta_trasera_derecha", "puerta_delantera_izquierda", "parachoques_trasero"]
    d = danos()
    api._lados_por_tramo(d, lotes(), 0)       # direction not clear: the old vote (both stretches equal → one flips)
    assert {x["pieza"] for x in d[:2]} in ({"aleta_trasera_derecha", "puerta_delantera_izquierda"},
                                           {"aleta_trasera_izquierda", "puerta_delantera_derecha"})


def test_two_sides_seen_within_seconds_are_not_one_stretch_when_the_rear_is_in_between():
    lotes = [{"t0": 0.2, "t1": 6.8, "vista": "lateral_izquierdo", "lado_geo": "izquierda"},
             {"t0": 7.6, "t1": 10.8, "vista": "trasera", "lado_geo": None},
             {"t0": 10.8, "t1": 17.4, "vista": "lateral_derecho", "lado_geo": "izquierda"},
             {"t0": 18.1, "t1": 24.9, "vista": "frontal", "lado_geo": None}]
    danos = [{"pieza": "aleta_delantera_derecha", "timestamp_s": 0.2}, {"pieza": "puerta_delantera_izquierda", "timestamp_s": 14.8}]
    api._lados_por_tramo(danos, lotes, -1)    # camera walking to its right: … left side → rear → right side → front
    assert [x["pieza"] for x in danos] == ["aleta_delantera_izquierda", "puerta_delantera_derecha"]


def test_walking_direction_from_the_video(tmp_path):
    """A textured 'car' sliding to the right of the picture frame after frame → sentido +1; to the left → -1."""
    cv2 = pytest.importorskip("cv2")
    import numpy as np
    rng = np.random.default_rng(0)
    textura = cv2.GaussianBlur((rng.random((240, 2000)) * 255).astype(np.uint8), (0, 0), 3)
    for signo in (1, -1):
        ruta = tmp_path / f"giro{signo}.avi"
        w = cv2.VideoWriter(str(ruta), cv2.VideoWriter_fourcc(*"MJPG"), 30, (320, 240))
        for i in range(90):
            x = 800 - signo * 4 * i
            w.write(cv2.cvtColor(textura[:, x:x + 320], cv2.COLOR_GRAY2BGR))
        w.release()
        giro: dict = {}
        api._muestrear(ruta, giro=giro)
        assert giro["sentido"] == signo, giro


def test_a_rejected_dent_gives_back_the_scrape_it_had_absorbed(tmp_path, monkeypatch):
    from nivel5 import postproceso as pp
    monkeypatch.setattr(pp, "_looks_real", lambda d, frames_dir: False)
    golpe = {"pieza": "parachoques_delantero", "lado": "delante", "tipo": "golpe", "gravedad": "media", "confianza": 0.9,
             "timestamp_s": 22.0, "descripcion": "hundimiento central",
             "alternativa": {"tipo": "rayon", "gravedad": "leve", "descripcion": "rozadura en la esquina", "confianza": 0.9}}
    solo = {"pieza": "capo", "lado": "delante", "tipo": "abolladura", "confianza": 0.9, "timestamp_s": 5.0}
    out = pp.limpiar([golpe, solo], frames_dir=tmp_path)
    assert [(d["pieza"], d["tipo"], d["descripcion"]) for d in out] == [("parachoques_delantero", "rayon", "rozadura en la esquina")]
    assert "alternativa" not in out[0]
    fused = api._fusionar([{"pieza": "parachoques_delantero", "tipo": "golpe", "gravedad": "media", "confianza": 0.9,
                            "timestamp_s": 22.0, "t_ini": 22.0, "t_fin": 22.0, "descripcion": "hundimiento"},
                           {"pieza": "parachoques_delantero", "tipo": "rayon", "gravedad": "leve", "confianza": 0.8,
                            "timestamp_s": 22.0, "t_ini": 22.0, "t_fin": 22.0, "descripcion": "rozadura"}])
    assert len(fused) == 1 and fused[0]["tipo"] == "golpe" and fused[0]["alternativa"]["tipo"] == "rayon"


def _cached_video(tmp_path, monkeypatch, vid, sentido, vistas, tiempos):
    """A video as detectar() leaves it in the cache: sampled frames + tramos.json."""
    monkeypatch.setattr(api, "DIR_FRAMES", tmp_path)
    (tmp_path / vid / "muestras").mkdir(parents=True, exist_ok=True)
    for t in tiempos:
        (tmp_path / vid / "muestras" / f"{int(round(t * 100)):06d}.jpg").write_bytes(b"jpg")
    (tmp_path / vid / "tramos.json").write_text(__import__("json").dumps({"sentido": sentido, "vistas": vistas}))


def test_entry_frames_of_the_same_place_along_the_side(tmp_path, monkeypatch):
    lados = [{"t0": 0.0, "t1": 2.0, "lado": "detras"}, {"t0": 3.0, "t1": 11.0, "lado": "izquierda"},
             {"t0": 12.0, "t1": 20.0, "lado": "delante"}, {"t0": 21.0, "t1": 29.0, "lado": "derecha"}]
    _cached_video(tmp_path, monkeypatch, "ent", 1, lados, [k * 0.5 for k in range(60)])
    _cached_video(tmp_path, monkeypatch, "sal", -1, [{"t0": 0.0, "t1": 8.0, "lado": "izquierda"},
                                                      {"t0": 10.0, "t1": 18.0, "lado": "derecha"}], [])
    nombres = lambda fs: [int(f.stem) / 100 for f in fs]                              # noqa: E731
    assert nombres(api._frames_de_entrada("ent", "derecha")) == [21.0, 23.5, 26.5, 29.0]     # spread over the side
    # exit: right side seen at 10-18 s, damage at 12 s = a quarter of the way; the entry walks the OTHER way round,
    # so the same panel is three quarters along its right-side stretch (21-29 s → 27 s)
    assert nombres(api._frames_de_entrada("ent", "derecha", vid_salida="sal", t_salida=12.0)) == [26.0, 26.5, 27.0, 27.5]
    assert api._frames_de_entrada("ent", "techo") == [] and api._frames_de_entrada("nope", "derecha") == []


def test_new_damage_is_looked_up_in_the_entry_video_before_it_is_called_new(tmp_path, monkeypatch):
    lados = [{"t0": 0.0, "t1": 9.0, "lado": "izquierda"}, {"t0": 10.0, "t1": 19.0, "lado": "derecha"}]
    _cached_video(tmp_path, monkeypatch, "ent", 1, lados, [k * 0.5 for k in range(40)])
    _cached_video(tmp_path, monkeypatch, "sal", 1, lados, [])
    for n in ("01", "02", "03"):
        (tmp_path / "sal" / f"{n}.jpg").write_bytes(b"jpg")
    ent = {"danos": [{"pieza": "capo", "lado": "delante", "tipo": "rayon", "frame": "frames/ent/01_0010.jpg"}]}
    sal = {"danos": [{"pieza": "capo", "lado": "delante", "tipo": "rayon", "frame": "frames/sal/00.jpg"},
                     {"pieza": "puerta_trasera_izquierda", "lado": "izquierda", "tipo": "rayon", "timestamp_s": 4.0,
                      "descripcion": "rayada en la moldura", "frame": "frames/sal/01.jpg"},
                     {"pieza": "puerta_delantera_derecha", "lado": "derecha", "tipo": "otro", "timestamp_s": 15.0,
                      "descripcion": "cinta pegada", "frame": "frames/sal/02.jpg"},
                     {"pieza": "llanta_delantera_derecha", "lado": "derecha", "tipo": "llanta_rascada",
                      "timestamp_s": 17.0, "frame": "frames/sal/03.jpg"}]}
    respuestas = {"01.jpg": True, "02.jpg": False, "03.jpg": None}
    vistos = []

    def pedir_json(prompt, imagenes, **k):
        vistos.append(len(imagenes))
        return {"ya_estaba": respuestas[Path(imagenes[0]).name]}
    monkeypatch.setattr(api.llm, "pedir_json", pedir_json)
    c = api.comparar(ent, sal)
    assert [(d["pieza"], d.get("sin_confirmar", False)) for d in c["nuevos"]] == [
        ("puerta_delantera_derecha", False), ("llanta_delantera_derecha", True)]   # the tape is new; the rim, unsure
    assert [d["pieza"] for d in c["ya_estaban"] if d.get("visto_en_entrada")] == ["puerta_trasera_izquierda"]
    assert vistos == [5, 5, 5] and any("sin confirmar" in a for a in c["avisos"])
    # no model (no key / quota): exactly what the name matching says, nothing flagged
    monkeypatch.setattr(api.llm, "pedir_json", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("sin clave")))
    c = api.comparar(ent, sal)
    assert len(c["nuevos"]) == 3 and not any(d.get("sin_confirmar") for d in c["nuevos"])

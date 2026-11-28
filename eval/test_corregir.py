"""Tests for the grading script with fake levels (does not depend on levelX/)."""
import json

import pytest

from core.esquemas import estado_profundidad, validar
from eval.corregir import corregir, descubrir, escribir, main, posicion_desde_nombre


def fake_n1(texto):
    if texto == "ROMPE":
        raise ValueError("texto ilegible")
    ancho, resto = texto.split("/", 1)
    return {"ancho_mm": int(ancho), "texto_leido": texto, "confianza": 0.9, "origen": "auto", "avisos": []}


def test_level1_folder_and_errors(tmp_path):
    (tmp_path / "a.txt").write_text("205/55 R16 91V", encoding="utf-8")
    (tmp_path / "b.txt").write_text("ROMPE", encoding="utf-8")
    (tmp_path / "ignorar.jpg").write_bytes(b"")
    inf = corregir(1, tmp_path, fake_n1)
    assert inf["total"] == 2 and inf["errores"] == 1
    assert inf["resultados"]["a"]["ancho_mm"] == 205
    assert "error" in inf["resultados"]["b"]


def test_level1_file_one_line_per_code(tmp_path):
    f = tmp_path / "codigos.txt"
    f.write_text("205/55 R16 91V\n\n195/65 R15 91H\n", encoding="utf-8")
    inf = corregir(1, f, fake_n1)
    assert list(inf["resultados"]) == ["0001", "0003"]


def test_broken_contract_is_reported_without_crashing(tmp_path):
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    inf = corregir(1, tmp_path, lambda t: {"confianza": 7})
    assert inf["errores"] == 0
    assert inf["resultados"]["a"]["avisos_contrato"]


def test_level3_subfolders_and_position(tmp_path):
    (tmp_path / "coche1_DI").mkdir()
    (tmp_path / "coche1_DI" / "1.jpg").write_bytes(b"")
    (tmp_path / "coche1_DI" / "2.jpg").write_bytes(b"")
    (tmp_path / "suelta.png").write_bytes(b"")
    vistos = {}

    def medir(rutas, posicion=None):
        vistos[posicion] = len(rutas)
        return {"posicion": posicion, "profundidad_mm": {"interior": 4.6, "centro": 4.9, "exterior": 4.7}}

    inf = corregir(3, tmp_path, medir)
    assert inf["total"] == 2 and vistos == {"DI": 2, None: 1}


def test_position_from_name():
    assert posicion_desde_nombre("coche1_TD") == "TD"
    assert posicion_desde_nombre("didac") is None  # "DI" inside a word does not count


def test_output_one_json_per_element(tmp_path):
    escribir(tmp_path / "out", {"resultados": {"a": {"x": 1}}})
    assert json.loads((tmp_path / "out" / "a.json").read_text(encoding="utf-8")) == {"x": 1}


def test_main_without_implemented_level(tmp_path, monkeypatch):
    import eval.corregir as c
    monkeypatch.setattr(c, "cargar_funcion", lambda n: (_ for _ in ()).throw(ImportError("no existe")))
    assert main(["--nivel", "1", "--entrada", str(tmp_path), "--salida", str(tmp_path / "o.json")]) == 3


def test_level5_summary_flags_videos_not_fully_analysed(tmp_path, capsys):
    # D-037: an empty `danos` is "no damage" only when `analisis` == "completo".
    import eval.corregir as c
    for v in ("a", "b", "c", "d"):
        (tmp_path / f"{v}.mp4").write_bytes(b"x")
    salida = {"a": {"danos": [], "analisis": "completo", "avisos": []},
              "b": {"danos": [], "analisis": "no_disponible", "motivo": "sin_cuota", "avisos": ["sin cuota"]},
              "c": {"danos": [], "analisis": "parcial", "avisos": []},
              "d": {"danos": [], "avisos": []}}  # older detectar() without the field: not flagged
    inf = corregir(5, tmp_path, lambda ruta: salida[__import__("pathlib").Path(ruta).stem])
    r = c.resumen(inf)
    assert r["n5_sin_analisis_completo"] == {"b": "no_disponible (sin_cuota)", "c": "parcial"}
    assert "n5_sin_analisis_completo" not in c.resumen(corregir(1, tmp_path, fake_n1))


def test_main_with_cp1252_stdout_does_not_crash(tmp_path, monkeypatch):
    # T-106: `python -m eval.corregir ... > log.txt` on Windows → cp1252 stdout → UnicodeEncodeError on "✅".
    import io
    import sys

    import eval.corregir as c
    raw = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(raw, encoding="cp1252"))
    monkeypatch.setattr(c, "cargar_funcion", lambda n: fake_n1)
    (tmp_path / "a.txt").write_text("205/55 R16 91V", encoding="utf-8")
    assert main(["--nivel", "1", "--entrada", str(tmp_path), "--salida", str(tmp_path / "o.json")]) == 0
    sys.stdout.flush()
    assert "Level 1" in raw.getvalue().decode("utf-8")


@pytest.mark.parametrize("mm,estado", [(1.5, "ilegal"), (1.6, "cambiar"), (3.0, "planificar"),
                                       (4.0, "planificar"), (4.1, "correcto"), (None, None)])
def test_traffic_light(mm, estado):
    assert estado_profundidad(mm) == estado


def test_validate_levels():
    assert validar(5, {"danos": [{"id": 1, "pieza": "puerta", "tipo": "rayon"}]})[1] == []
    assert validar(4, {"neumaticos": {"XX": {}}})[1]  # invalid position
    assert validar(9, {})[1]


def test_level3_groove_order_from_name(tmp_path):
    d = tmp_path / "R01_TD"
    d.mkdir()
    for n in ("R01_ext.jpg", "R01_int.jpg", "R01_cen.jpg"):  # alphabetical: cen, ext, int
        (d / n).write_bytes(b"")
    vistos = []
    corregir(3, tmp_path, lambda rutas, posicion=None: vistos.append([r.split("_")[-1] for r in rutas]) or {})
    assert vistos == [["int.jpg", "cen.jpg", "ext.jpg"]]


def test_level3_no_grooves_in_name_alphabetical(tmp_path):
    from eval.corregir import ordenar_zonas
    from pathlib import Path
    photos = [Path("a.jpg"), Path("b.jpg"), Path("c.jpg")]  # a lone "c" does not count if the others have no groove
    assert ordenar_zonas(photos) == photos
    assert [p.name for p in ordenar_zonas([Path("3.jpg"), Path("1.jpg"), Path("2.jpg")])] == ["1.jpg", "2.jpg", "3.jpg"]


def test_output_folder_with_summary(tmp_path):
    (tmp_path / "in").mkdir()
    (tmp_path / "in" / "a.txt").write_text("205/55 R16 91V", encoding="utf-8")
    (tmp_path / "in" / "b.txt").write_text("ROMPE", encoding="utf-8")
    assert main(["--nivel", "1", "--entrada", str(tmp_path / "in"), "--salida", str(tmp_path / "out")]) in (0,)
    r = json.loads((tmp_path / "out" / "_resumen.json").read_text(encoding="utf-8"))
    assert r["total"] == 2 and r["elementos"] == ["a", "b"]
    assert (tmp_path / "out" / "a.json").is_file()



# ---------------------------------------------------------------- T-096: level 3 after D-030 (wear indicator / ToF)
def _fake_medir(values):
    """Level-3 double that knows testigo_estria / capturas_xr, like nivel3.api.medir."""
    calls = []

    def medir(rutas, posicion=None, testigo_estria=None, capturas_xr=None):
        calls.append((len(rutas), testigo_estria, capturas_xr))
        prof = {z: None for z in ("interior", "centro", "exterior")}
        if capturas_xr:
            prof = {"interior": 5.0, "centro": 5.1, "exterior": 4.9}
            return {"posicion": posicion, "profundidad_mm": prof, "confianza": 0.7, "origen": "auto", "avisos": [],
                    "metodo_usado": "tof"}
        prof[testigo_estria] = values.get(testigo_estria)
        return {"posicion": posicion, "profundidad_mm": prof, "confianza": 0.8, "origen": "auto",
                "avisos": [f"Estrías x e y sin medida: usa el escáner ToF o la foto de su testigo."],
                "metodo_usado": "testigo", "testigo_mm": values.get(testigo_estria)}
    return medir, calls


def test_level3_one_indicator_photo_per_groove(tmp_path):
    d = tmp_path / "R01_DI"
    d.mkdir()
    for n in ("R01_ext.jpg", "R01_int.jpg", "R01_cen.jpg"):
        (d / n).write_bytes(b"")
    medir, calls = _fake_medir({"interior": 6.1, "centro": 5.2, "exterior": 4.0})
    r = corregir(3, tmp_path, medir)["resultados"]["R01_DI"]
    assert r["profundidad_mm"] == {"interior": 6.1, "centro": 5.2, "exterior": 4.0}
    assert sorted(c[1] for c in calls) == ["centro", "exterior", "interior"] and all(c[0] == 1 for c in calls)
    assert set(r["por_estria"]) == {"interior", "centro", "exterior"} and r["posicion"] == "DI"
    assert not any("sin medida" in a for a in r["avisos"])


def test_level3_single_photo_groove_from_name_and_tof_json(tmp_path):
    (tmp_path / "R02_TD_ext.jpg").write_bytes(b"")
    (tmp_path / "R03_DD.json").write_text("{}", encoding="utf-8")
    medir, calls = _fake_medir({"exterior": 3.3})
    res = corregir(3, tmp_path, medir)["resultados"]
    assert res["R02_TD_ext"]["profundidad_mm"]["exterior"] == 3.3 and res["R02_TD_ext"]["posicion"] == "TD"
    assert res["R03_DD"]["metodo_usado"] == "tof" and res["R03_DD"]["posicion"] == "DD"

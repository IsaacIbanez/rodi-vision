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

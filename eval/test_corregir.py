"""Tests del script de corrección con niveles falsos (no depende de nivelX/)."""
import json

import pytest

from core.esquemas import estado_profundidad, validar
from eval.corregir import corregir, descubrir, escribir, main, posicion_desde_nombre


def falso_n1(texto):
    if texto == "ROMPE":
        raise ValueError("texto ilegible")
    ancho, resto = texto.split("/", 1)
    return {"ancho_mm": int(ancho), "texto_leido": texto, "confianza": 0.9, "origen": "auto", "avisos": []}


def test_nivel1_carpeta_y_errores(tmp_path):
    (tmp_path / "a.txt").write_text("205/55 R16 91V", encoding="utf-8")
    (tmp_path / "b.txt").write_text("ROMPE", encoding="utf-8")
    (tmp_path / "ignorar.jpg").write_bytes(b"")
    inf = corregir(1, tmp_path, falso_n1)
    assert inf["total"] == 2 and inf["errores"] == 1
    assert inf["resultados"]["a"]["ancho_mm"] == 205
    assert "error" in inf["resultados"]["b"]


def test_nivel1_archivo_una_linea_por_codigo(tmp_path):
    f = tmp_path / "codigos.txt"
    f.write_text("205/55 R16 91V\n\n195/65 R15 91H\n", encoding="utf-8")
    inf = corregir(1, f, falso_n1)
    assert list(inf["resultados"]) == ["0001", "0003"]


def test_contrato_roto_se_avisa_sin_romper(tmp_path):
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    inf = corregir(1, tmp_path, lambda t: {"confianza": 7})
    assert inf["errores"] == 0
    assert inf["resultados"]["a"]["avisos_contrato"]


def test_nivel3_subcarpetas_y_posicion(tmp_path):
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


def test_posicion_desde_nombre():
    assert posicion_desde_nombre("coche1_TD") == "TD"
    assert posicion_desde_nombre("didac") is None  # "DI" dentro de una palabra no cuenta


def test_salida_un_json_por_elemento(tmp_path):
    escribir(tmp_path / "out", {"resultados": {"a": {"x": 1}}})
    assert json.loads((tmp_path / "out" / "a.json").read_text(encoding="utf-8")) == {"x": 1}


def test_main_sin_nivel_implementado(tmp_path, monkeypatch):
    import eval.corregir as c
    monkeypatch.setattr(c, "cargar_funcion", lambda n: (_ for _ in ()).throw(ImportError("no existe")))
    assert main(["--nivel", "1", "--entrada", str(tmp_path), "--salida", str(tmp_path / "o.json")]) == 3


@pytest.mark.parametrize("mm,estado", [(1.5, "ilegal"), (1.6, "cambiar"), (3.0, "planificar"),
                                       (4.0, "planificar"), (4.1, "correcto"), (None, None)])
def test_semaforo(mm, estado):
    assert estado_profundidad(mm) == estado


def test_validar_niveles():
    assert validar(5, {"danos": [{"id": 1, "pieza": "puerta", "tipo": "rayon"}]})[1] == []
    assert validar(4, {"neumaticos": {"XX": {}}})[1]  # posición inválida
    assert validar(9, {})[1]

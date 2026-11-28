"""The example JSON blocks of docs/CONTRATOS.md must validate against core/esquemas.py.

If someone changes the contract but not the schemas (or the other way round), this test fails.
"""
import json
import re
from pathlib import Path

import pytest

from core.esquemas import validar

DOC = Path(__file__).resolve().parent.parent / "docs" / "CONTRATOS.md"


def _ejemplos():
    texto = DOC.read_text(encoding="utf-8")
    nivel, salida = None, []
    for linea_titulo, bloque in re.findall(r"(^## [^\n]*)|```json\n(.*?)```", texto, re.M | re.S):
        if linea_titulo:
            cabeza = linea_titulo.split("—")[0]
            nivel = [int(n) for n in re.findall(r"\d", cabeza)] if cabeza.startswith("## Nivel") else []
            continue
        datos = json.loads(bloque)
        if not nivel or "matricula" in datos:  # N4 input, not a level output
            continue
        for n in nivel:
            salida.append((n, datos))
    return salida


EJEMPLOS = _ejemplos()


def test_hay_ejemplos_de_todos_los_niveles():
    assert {n for n, _ in EJEMPLOS} == {1, 2, 3, 4, 5}


@pytest.mark.parametrize("nivel,datos", EJEMPLOS)
def test_ejemplo_valida(nivel, datos):
    _, errores = validar(nivel, datos)
    assert errores == []

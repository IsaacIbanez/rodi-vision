"""Tests de core/llm.py sin red: parseo de JSON, caché y bloqueo D-006."""
import pytest

from core import llm


def test_extraer_json_variantes():
    assert llm.extraer_json('{"a": 1}') == {"a": 1}
    assert llm.extraer_json('```json\n{"a": 2}\n```') == {"a": 2}
    assert llm.extraer_json('Aquí tienes: [1, 2] ¡listo!') == [1, 2]
    with pytest.raises(llm.LLMError):
        llm.extraer_json("nada de json")


def test_cache_evita_segunda_llamada(tmp_path, monkeypatch):
    monkeypatch.setattr(llm, "DIR_CACHE", tmp_path / "cache")
    llamadas = []

    def falso(prompt, imgs, vid, modelo, como_json, t):
        llamadas.append(prompt)
        return '{"ok": true}'

    monkeypatch.setitem(llm._PROVEEDORES, "gemini", (falso, lambda: "m"))
    img = tmp_path / "f.jpg"
    img.write_bytes(b"x")
    assert llm.pedir_json("hola", imagenes=[img]) == {"ok": True}
    assert llm.pedir_json("hola", imagenes=[img]) == {"ok": True}
    assert len(llamadas) == 1
    img.write_bytes(b"y")  # otra imagen → otra huella
    llm.pedir_json("hola", imagenes=[img])
    assert len(llamadas) == 2


def test_d006_bloquea_datos_rodi(tmp_path, monkeypatch):
    monkeypatch.setattr(llm, "RAIZ", tmp_path)
    monkeypatch.delenv("RODI_PERMITIR_DATOS_RODI", raising=False)
    f = tmp_path / "data" / "rodi" / "a.jpg"
    f.parent.mkdir(parents=True)
    f.write_bytes(b"x")
    with pytest.raises(llm.LLMError, match="D-006"):
        llm.pedir_texto("x", imagenes=[f], cache=False)


def test_sin_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    assert not llm.disponible("gemini")
    with pytest.raises(llm.LLMNoDisponible):
        llm._key("gemini")

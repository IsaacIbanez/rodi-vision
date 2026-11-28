"""Tests of core/llm.py without network: JSON parsing, cache and the D-006 hook."""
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
    img.write_bytes(b"y")  # another image → another fingerprint
    llm.pedir_json("hola", imagenes=[img])
    assert len(llamadas) == 2


def test_d011_datos_rodi_bloqueables_solo_si_se_pide(tmp_path, monkeypatch):
    # D-011: by default Rodi data DOES go to the API; it is only blocked with the variable.
    monkeypatch.setattr(llm, "RAIZ", tmp_path)
    monkeypatch.setenv("RODI_BLOQUEAR_DATOS_RODI", "1")
    f = tmp_path / "data" / "rodi" / "a.jpg"
    f.parent.mkdir(parents=True)
    f.write_bytes(b"x")
    with pytest.raises(llm.LLMError, match="RODI_BLOQUEAR_DATOS_RODI"):
        llm.pedir_texto("x", imagenes=[f], cache=False)
    monkeypatch.delenv("RODI_BLOQUEAR_DATOS_RODI")
    llm._comprobar_d006([f])  # does not raise


def test_sin_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    assert not llm.disponible("gemini")
    with pytest.raises(llm.LLMNoDisponible):
        llm._key("gemini")

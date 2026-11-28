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


# ---- T-124: per-day quota (free tier) must not burn the backoff ----

_DIARIA = ("429 RESOURCE_EXHAUSTED. {'error': {'code': 429, 'message': 'You exceeded your current quota. "
           "Please retry in 34800.5s.', 'status': 'RESOURCE_EXHAUSTED', 'details': [{'violations': "
           "[{'quotaMetric': 'generativelanguage.googleapis.com/generate_content_free_tier_requests', "
           "'quotaId': 'GenerateRequestsPerDayPerProjectPerModel-FreeTier'}]}, {'retryDelay': '34800s'}]}}")
_MINUTO = ("429 RESOURCE_EXHAUSTED. {'error': {'code': 429, 'details': [{'violations': [{'quotaId': "
           "'GenerateRequestsPerMinutePerProjectPerModel-FreeTier'}]}, {'retryDelay': '21s'}]}}")


def test_cuota_larga_distingue_dia_de_minuto():
    assert llm._cuota_larga(RuntimeError(_DIARIA)) == llm._SALTO_MAX_S      # 34800 s capped to the maximum skip
    assert llm._cuota_larga(RuntimeError(_MINUTO)) is None                  # per-minute: normal backoff
    assert llm._cuota_larga(RuntimeError("503 UNAVAILABLE overloaded")) is None
    assert llm._cuota_larga(RuntimeError("429 quotaId: RequestsPerDay")) == llm._SALTO_DEFECTO_S
    assert llm._cuota_larga(RuntimeError("429 Please retry in 90s")) == 90.0


def test_cuota_diaria_no_se_reintenta(monkeypatch):
    dormido = []
    monkeypatch.setattr(llm.time, "sleep", dormido.append)
    llamadas = []

    def fn():
        llamadas.append(1)
        raise RuntimeError(_DIARIA)

    with pytest.raises(llm.LLMCuotaAgotada):
        llm._con_reintentos(fn)
    assert len(llamadas) == 1 and dormido == []

    llamadas.clear()

    def fn_minuto():
        llamadas.append(1)
        raise RuntimeError(_MINUTO)

    with pytest.raises(llm.LLMError):
        llm._con_reintentos(fn_minuto)
    assert len(llamadas) == llm.REINTENTOS + 1 and len(dormido) == llm.REINTENTOS


def test_modelo_agotado_pasa_a_la_reserva_y_se_salta(tmp_path, monkeypatch):
    llm.olvidar_agotados()
    monkeypatch.setattr(llm, "DIR_CACHE", tmp_path / "cache")
    monkeypatch.setattr(llm, "MODELO_GEMINI", "principal")
    monkeypatch.setattr(llm, "RESERVA_GEMINI", ["reserva"])
    usados = []

    def falso(prompt, imgs, vid, modelo, como_json, t):
        usados.append(modelo)
        if modelo == "principal":
            raise llm.LLMCuotaAgotada("429 PerDay", 3600)
        return "ok"

    monkeypatch.setitem(llm._PROVEEDORES, "gemini", (falso, lambda: "principal"))
    assert llm.pedir_texto("a") == "ok"
    assert usados == ["principal", "reserva"]
    assert llm.pedir_texto("b") == "ok"            # the exhausted model is not even tried again
    assert usados == ["principal", "reserva", "reserva"]

    monkeypatch.setitem(llm._AGOTADOS, "reserva", llm.time.time() + 3600)
    with pytest.raises(llm.LLMCuotaAgotada):        # everything exhausted: fail at once, no call
        llm.pedir_texto("c")
    assert len(usados) == 3

    monkeypatch.setitem(llm._AGOTADOS, "principal", llm.time.time() - 1)   # quota back
    monkeypatch.setitem(llm._AGOTADOS, "reserva", llm.time.time() - 1)
    usados.clear()

    def bien(prompt, imgs, vid, modelo, como_json, t):
        usados.append(modelo)
        return "ok"

    monkeypatch.setitem(llm._PROVEEDORES, "gemini", (bien, lambda: "principal"))
    assert llm.pedir_texto("d") == "ok" and usados == ["principal"]
    llm.olvidar_agotados()


# ---- T-146 / T-147: video polling inside the retry wrapper, uploaded video deleted afterwards ----

class _Estado:
    def __init__(self, name):
        self.name = name


class _Archivo:
    def __init__(self, estado):
        self.name = "files/abc"
        self.state = _Estado(estado)


def _cliente_falso(monkeypatch, get, generar):
    """Installs a fake google.genai whose Client records uploads/deletes; returns the record dict."""
    import sys
    import types as pytypes

    reg = {"subidos": 0, "borrados": []}

    class _Files:
        def upload(self, file):
            reg["subidos"] += 1
            return _Archivo("PROCESSING")

        def get(self, name):
            return get()

        def delete(self, name):
            reg["borrados"].append(name)

    class _Models:
        def generate_content(self, model, contents, config):
            return generar(model)

    class _Client:
        def __init__(self, api_key=None):
            self.files, self.models = _Files(), _Models()

    genai = pytypes.ModuleType("google.genai")
    genai.Client = _Client
    tipos = pytypes.ModuleType("google.genai.types")
    tipos.Part = pytypes.SimpleNamespace(from_bytes=lambda data, mime_type: ("img", mime_type))
    tipos.GenerateContentConfig = lambda **kw: kw
    genai.types = tipos
    google = pytypes.ModuleType("google")
    google.genai = genai
    monkeypatch.setitem(sys.modules, "google", google)
    monkeypatch.setitem(sys.modules, "google.genai", genai)
    monkeypatch.setitem(sys.modules, "google.genai.types", tipos)
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    return reg


def test_video_polling_se_reintenta_y_se_borra(tmp_path, monkeypatch):
    intentos = []

    def get():
        intentos.append(1)
        if len(intentos) == 1:
            raise RuntimeError("503 UNAVAILABLE")      # transient: must be retried, not escape raw
        return _Archivo("ACTIVE")

    reg = _cliente_falso(monkeypatch, get, lambda m: type("R", (), {"text": "ok"})())
    vid = tmp_path / "v.mp4"
    vid.write_bytes(b"x")
    assert llm._gemini("p", [], vid, "m", False, 0.0) == "ok"
    assert len(intentos) == 2 and reg["borrados"] == ["files/abc"]


def test_video_polling_roto_es_llmerror_y_borra(tmp_path, monkeypatch):
    def get():
        raise RuntimeError("400 INVALID_ARGUMENT")     # not retryable → LLMError (so the reserve model is tried)

    reg = _cliente_falso(monkeypatch, get, lambda m: type("R", (), {"text": "ok"})())
    vid = tmp_path / "v.mp4"
    vid.write_bytes(b"x")
    with pytest.raises(llm.LLMError):
        llm._gemini("p", [], vid, "m", False, 0.0)
    assert reg["borrados"] == ["files/abc"]           # deleted even when the call fails

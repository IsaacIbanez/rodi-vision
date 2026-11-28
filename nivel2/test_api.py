import numpy as np
import pytest

from core.esquemas import validar
from nivel2 import api, preproceso


@pytest.fixture
def foto(tmp_path, monkeypatch):
    cv2 = pytest.importorskip("cv2")
    ruta = tmp_path / "flanco.jpg"
    img = np.full((300, 400, 3), 40, np.uint8)
    cv2.putText(img, "205/55 R16 91V", (20, 150), cv2.FONT_HERSHEY_SIMPLEX, 1, (60, 60, 60), 2)
    cv2.imwrite(str(ruta), img)
    monkeypatch.setattr(preproceso, "DIR", tmp_path / "cache")
    return ruta


def _llm_falso(monkeypatch, respuestas):
    llamadas = []

    def pedir_json(prompt, imagenes, **k):
        llamadas.append(imagenes[0])
        r = respuestas[len(llamadas) - 1]
        if isinstance(r, Exception):
            raise r
        return r
    monkeypatch.setattr(api.llm, "pedir_json", pedir_json)
    return llamadas


def test_lectura_completa_sin_reintento(foto, monkeypatch):
    ll = _llm_falso(monkeypatch, [{"medida": "205/55 R16", "servicio": "91V", "dot": "EJ8J 3423"}])
    r = api.leer_flanco(str(foto))
    assert len(ll) == 1 and "reintento" not in r
    assert r["ancho_mm"] == 205 and r["dot"]["anyo"] == 2023 and r["confianza"] == 1.0
    assert validar(2, r)[1] == []


def test_reintento_rellena_dot(foto, monkeypatch):
    ll = _llm_falso(monkeypatch, [
        {"medida": "205/55 R16", "servicio": "91V", "dot": None, "dudas": ["DOT con reflejo"]},
        {"medida": "205/55 R16", "servicio": "91V", "dot": "DOT 3423"},
    ])
    r = api.leer_flanco(str(foto))
    assert len(ll) == 2 and str(ll[1]).endswith("_clahe.jpg")
    assert r["reintento"] == "clahe" and r["dot"]["semana"] == 34
    assert not any(a.startswith("No se encuentra el DOT") for a in r["avisos"])
    assert r["confianza"] > 0.9
    assert validar(2, r)[1] == []


def test_reintento_discrepa(foto, monkeypatch):
    _llm_falso(monkeypatch, [
        {"medida": "205/55 R16", "servicio": "91V", "dot": None},
        {"medida": "205/65 R16", "servicio": "91V", "dot": "3423"},
    ])
    r = api.leer_flanco(str(foto))
    assert r["perfil_pct"] == 55 and any("no coinciden" in a for a in r["avisos"])
    assert r["confianza"] < 0.9


def test_falla_llm_no_lanza(foto, monkeypatch):
    _llm_falso(monkeypatch, [RuntimeError("cuota"), RuntimeError("cuota")])
    r = api.leer_flanco(str(foto))
    assert r["ancho_mm"] is None and "No se pudo leer" in r["avisos"][0]
    assert validar(2, r)[1] == []


def test_realzar(foto):
    out = preproceso.realzar(foto)
    assert out and out.is_file()

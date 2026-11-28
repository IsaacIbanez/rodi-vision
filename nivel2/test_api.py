import numpy as np
import pytest

from core.esquemas import validar
from nivel2 import api, preproceso


@pytest.fixture
def foto(tmp_path, monkeypatch):
    """Neumático sintético: corona negra sobre fondo claro, con texto."""
    cv2 = pytest.importorskip("cv2")
    ruta = tmp_path / "flanco.jpg"
    img = np.full((600, 800, 3), 200, np.uint8)
    cv2.circle(img, (400, 300), 260, (30, 30, 30), -1)
    cv2.circle(img, (400, 300), 150, (120, 120, 120), -1)
    cv2.putText(img, "205/55 R16 91V", (250, 90), cv2.FONT_HERSHEY_SIMPLEX, 1, (70, 70, 70), 2)
    cv2.imwrite(str(ruta), img)
    monkeypatch.setattr(preproceso, "DIR", tmp_path / "cache")
    return ruta


def _llm_falso(monkeypatch, respuestas):
    llamadas = []

    def pedir_json(prompt, imagenes, **k):
        llamadas.append((prompt, imagenes[0]))
        r = respuestas[len(llamadas) - 1]
        if isinstance(r, Exception):
            raise r
        return r
    monkeypatch.setattr(api.llm, "pedir_json", pedir_json)
    return llamadas


BUENA = {"medida": "205/55 R16", "servicio": "91V", "dot_completo": "DOT EJ8J 3RT1 3423",
         "dot_fecha": "3423", "marcas": ["XL"]}


def test_dos_lecturas_coinciden(foto, monkeypatch):
    ll = _llm_falso(monkeypatch, [BUENA, dict(BUENA)])
    r = api.leer_flanco(str(foto), motor="completo")
    assert len(ll) == 2 and ll[0][0] == api.PROMPT_A and ll[1][0] == api.PROMPT_B
    assert str(ll[0][1]).endswith("_recorte.jpg") and str(ll[1][1]).endswith("_clahe.jpg")
    assert r["ancho_mm"] == 205 and r["indice_carga"] == 91 and r["dot"]["semana"] == 34
    assert r["xl"] is True
    assert r["confianza"] == 1.0 and r["avisos"] == []
    assert r["dot_completo"] == "DOT EJ8J 3RT1 3423" and r["dot_fecha"] == "3423"
    assert "fecha 3423" in r["texto_leido"] and "205/55 R16 91V" in r["texto_leido"]
    assert validar(2, r)[1] == []


def test_discrepancia_desempata_c(foto, monkeypatch):
    mala = dict(BUENA, dot_fecha="3421", dot_completo="DOT EJ8J 3RT1 3421")
    ll = _llm_falso(monkeypatch, [mala, BUENA, BUENA])
    r = api.leer_flanco(str(foto), motor="completo")
    assert len(ll) == 3 and ll[2][0] == api.PROMPT_C
    assert r["dot"]["anyo"] == 2023 and r["acuerdo"]["dot"] == "mayoria"
    assert r["dot_fecha"] == "3423"
    assert 0.8 < r["confianza"] < 1.0


def test_empate_sin_c_baja_confianza(foto, monkeypatch):
    mala = dict(BUENA, medida="205/65 R16")
    _llm_falso(monkeypatch, [BUENA, mala])
    monkeypatch.setattr(preproceso, "desenrollar", lambda r: None)
    r = api.leer_flanco(str(foto), motor="completo")
    assert r["perfil_pct"] == 55  # gana la lectura A
    assert r["acuerdo"]["medida"] == "empate"
    assert any("revisar" in a for a in r["avisos"]) and r["confianza"] < 0.85


def test_dot_solo_en_dot_completo(foto, monkeypatch):
    sin_fecha = dict(BUENA, dot_fecha=None)
    _llm_falso(monkeypatch, [sin_fecha, sin_fecha])
    r = api.leer_flanco(str(foto), motor="completo")
    assert r["dot"]["anyo"] == 2023 and r["dot_fecha"] == "3423"


def test_nada_legible(foto, monkeypatch):
    vacia = {"medida": None, "servicio": None, "dot_completo": None, "dot_fecha": None,
             "dudas": ["foto borrosa"]}
    _llm_falso(monkeypatch, [vacia, vacia, vacia])
    r = api.leer_flanco(str(foto), motor="completo")
    assert r["ancho_mm"] is None and r["confianza"] == 0.0
    assert any("a mano" in a for a in r["avisos"])
    assert validar(2, r)[1] == []


def test_falla_llm_no_lanza(foto, monkeypatch):
    _llm_falso(monkeypatch, [RuntimeError("cuota"), RuntimeError("cuota")])
    r = api.leer_flanco(str(foto), motor="completo")
    assert r["ancho_mm"] is None and "No se pudo leer" in r["avisos"][0]
    assert validar(2, r)[1] == []


def test_sin_imagen():
    r = api.leer_flanco("no_existe.jpg")
    assert r["avisos"] and r["ancho_mm"] is None


def test_preproceso(foto):
    import cv2
    c = preproceso.circulo(cv2.imread(str(foto)))
    assert c and abs(c[0] - 400) < 20 and abs(c[1] - 300) < 20 and abs(c[2] - 260) < 25
    rec = preproceso.recortar(foto)
    h, w = cv2.imread(str(rec)).shape[:2]
    assert w < 800 and abs(w - h) < 30
    assert preproceso.realzar(foto).is_file()
    pol = preproceso.desenrollar(foto)
    assert pol and pol.is_file()


def _ocr_falso(monkeypatch, texto, conf=0.8):
    import sys
    import types
    import nivel2
    falso = types.ModuleType("nivel2.ocr_local")
    falso.leer = lambda ruta: {"texto": texto, "confianza": conf, "avisos": []}
    monkeypatch.setitem(sys.modules, "nivel2.ocr_local", falso)
    monkeypatch.setattr(nivel2, "ocr_local", falso, raising=False)


def test_proveedor_local(foto, monkeypatch):
    _ocr_falso(monkeypatch, "205/55 R16 91V DOT 3423")
    r = api.leer_flanco(str(foto), proveedor="local")
    assert r["ancho_mm"] == 205 and r["dot"]["anyo"] == 2023 and r["confianza"] > 0.85
    assert r["motor_usado"] == "local" and r["coste_estimado_eur"] == 0.0


def test_auto_local_confirmado(foto, monkeypatch):
    monkeypatch.setattr(api, "CONFIRMAR", True)
    # T-027: el local seguro se confirma con 1 llamada barata; si coinciden, no hay más llamadas.
    _ocr_falso(monkeypatch, "205/55 R16 91V DOT 3423", conf=0.9)
    ll = _llm_falso(monkeypatch, [BUENA])
    r = api.leer_flanco(str(foto))  # motor="auto" por defecto
    assert len(ll) == 1 and r["motor_usado"] == "local+barato" and r.get("confirmado") is True
    assert 0 < r["coste_estimado_eur"] < 0.001 and r["dot_fecha"] == "3423"


def test_auto_sin_red_manda_el_local(foto, monkeypatch):
    _ocr_falso(monkeypatch, "205/55 R16 91V DOT 3423", conf=0.9)
    _llm_falso(monkeypatch, [RuntimeError("sin red")])
    r = api.leer_flanco(str(foto))
    assert r["motor_usado"] == "local" and r["coste_estimado_eur"] == 0.0 and r["ancho_mm"] == 205


def test_auto_discrepa_lectura_completa(foto, monkeypatch):
    monkeypatch.setattr(api, "CONFIRMAR", True)
    # didac_04: el local lee 93Y con confianza alta; el barato lee 98Y -> lectura completa y voto.
    _ocr_falso(monkeypatch, "225/50 R17 93Y DOT 3423", conf=0.96)
    b = dict(BUENA, medida="225/50 R17", servicio="98Y")
    ll = _llm_falso(monkeypatch, [b, b, b, b])
    r = api.leer_flanco(str(foto))
    assert len(ll) >= 3 and r["motor_usado"] == "local+barato"
    assert r["indice_carga"] == 98

def test_auto_recurre_al_barato(foto, monkeypatch):
    _ocr_falso(monkeypatch, "TUBELESS 205/55", conf=0.4)  # sin servicio ni DOT
    ll = _llm_falso(monkeypatch, [BUENA, BUENA])
    modelos = []
    orig = api.llm.pedir_json
    def espia(prompt, imagenes, **k):
        modelos.append(k.get("modelo"))
        return orig(prompt, imagenes, **k)
    monkeypatch.setattr(api.llm, "pedir_json", espia)
    r = api.leer_flanco(str(foto), motor="auto")
    assert len(ll) == 2 and set(modelos) == {api.MODELO_BARATO}
    assert r["motor_usado"] == "local+barato" and r["coste_estimado_eur"] > 0
    assert r["indice_carga"] == 91 and r["dot"]["anyo"] == 2023
    assert validar(2, r)[1] == []


def test_motor_barato_usa_lite(foto, monkeypatch):
    modelos = []
    def pedir_json(prompt, imagenes, **k):
        modelos.append(k.get("modelo"))
        return BUENA
    monkeypatch.setattr(api.llm, "pedir_json", pedir_json)
    r = api.leer_flanco(str(foto), motor="barato")
    assert modelos == [api.MODELO_BARATO] * 2 and r["motor_usado"] == "barato"
    assert "lite" in r["modelo_ia"]


def test_archivo_no_imagen_no_gasta(tmp_path, monkeypatch):
    ll = _llm_falso(monkeypatch, [])
    f = tmp_path / "x.jpg"
    f.write_text("no soy una imagen")
    r = api.leer_flanco(str(f), motor="barato")
    assert ll == [] and r["motor_usado"] == "ninguno" and "no es una imagen" in r["avisos"][0]


def test_auto_sin_dudas_del_local_si_lee_el_llm(foto, monkeypatch):
    import nivel2
    _ocr_falso(monkeypatch, "TUBELESS", conf=0.3)
    nivel2.ocr_local.leer = lambda ruta: {"texto": "TUBELESS", "confianza": 0.3,
                                         "avisos": ["El OCR local no reconoce medida ni DOT"]}
    _llm_falso(monkeypatch, [BUENA, BUENA])
    r = api.leer_flanco(str(foto), motor="auto")
    assert r["motor_usado"] == "local+barato"
    assert not any("OCR local" in a for a in r["avisos"])


def test_postproceso_enganchado(foto, monkeypatch):
    # T-021: el texto del OCR pasa por nivel2.postproceso.corregir antes del parser N1.
    _ocr_falso(monkeypatch, "RADIAL 205155R16 9IV DOT 2826", conf=0.9)
    r = api.leer_flanco(str(foto), motor="local")
    assert (r["ancho_mm"], r["perfil_pct"], r["llanta_pulgadas"]) == (205, 55, 16)
    assert r["indice_carga"] == 91 and r["codigo_velocidad"] == "V"


def test_tope_llm_auto_manda_el_local(foto, monkeypatch):
    monkeypatch.setattr(api, "CONFIRMAR", True)
    # T-033: si Gemini tarda (límite de peticiones), en auto manda el OCR local y se avisa.
    import time as _t
    _ocr_falso(monkeypatch, "205/55 R16 91V DOT 3423", conf=0.9)
    monkeypatch.setattr(api, "TOPE_LLM_S", 0.2)
    monkeypatch.setattr(api.llm, "pedir_json", lambda *a, **k: (_t.sleep(2), BUENA)[1])
    t0 = _t.perf_counter()
    r = api.leer_flanco(str(foto), motor="auto")
    assert _t.perf_counter() - t0 < 1.5
    assert r["motor_usado"] == "local" and r["ancho_mm"] == 205
    assert any("tarda" in a for a in r["avisos"])


def test_tope_llm_barato_no_encadena_esperas(foto, monkeypatch):
    import time as _t
    llamadas = []
    monkeypatch.setattr(api, "TOPE_LLM_S", 0.2)
    def lento(*a, **k):
        llamadas.append(1)
        _t.sleep(1)
        return BUENA
    monkeypatch.setattr(api.llm, "pedir_json", lento)
    t0 = _t.perf_counter()
    r = api.leer_flanco(str(foto), motor="barato")
    assert _t.perf_counter() - t0 < 1.0 and len(llamadas) == 1
    assert r["ancho_mm"] is None and any("tarda" in a for a in r["avisos"])


def test_dudas_no_contradicen_ni_en_ingles(foto, monkeypatch):
    # T-067: si medida, carga y DOT coinciden entre lecturas, no se enseña "no se ve la medida";
    # y las dudas en inglés no llegan al recepcionista.
    con_duda = dict(BUENA, dudas=["No se ve la medida completa ni el índice", "DOT code is partially obscured"])
    _llm_falso(monkeypatch, [con_duda, con_duda])
    r = api.leer_flanco(str(foto), motor="barato")
    assert r["ancho_mm"] == 205 and not any("Lectura dudosa" in a for a in r["avisos"])
    dudosa = dict(BUENA, dot_fecha=None, dot_completo=None,
                  dudas=["último dígito del DOT dudoso", "DOT code is partially obscured"])
    _llm_falso(monkeypatch, [dudosa, dudosa, dudosa])
    r = api.leer_flanco(str(foto), motor="barato")
    dudas = [a for a in r["avisos"] if a.startswith("Lectura dudosa")]
    assert dudas == ["Lectura dudosa: último dígito del DOT dudoso"]


def test_auto_local_first_por_defecto(foto, monkeypatch):
    # T-074 / D-032: with a confident local read, auto does not touch the network by default.
    _ocr_falso(monkeypatch, "205/55 R16 91V DOT 3423", conf=0.9)
    ll = _llm_falso(monkeypatch, [])
    r = api.leer_flanco(str(foto))
    assert ll == [] and r["motor_usado"] == "local" and r["coste_estimado_eur"] == 0.0

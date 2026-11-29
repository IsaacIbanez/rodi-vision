import numpy as np
import pytest

from core.esquemas import validar
from nivel2 import api, preproceso


@pytest.fixture
def photo(tmp_path, monkeypatch):
    """Synthetic tyre: black ring on a light background, with text."""
    cv2 = pytest.importorskip("cv2")
    ruta = tmp_path / "flanco.jpg"
    img = np.full((600, 800, 3), 200, np.uint8)
    cv2.circle(img, (400, 300), 260, (30, 30, 30), -1)
    cv2.circle(img, (400, 300), 150, (120, 120, 120), -1)
    cv2.putText(img, "205/55 R16 91V", (250, 90), cv2.FONT_HERSHEY_SIMPLEX, 1, (70, 70, 70), 2)
    cv2.imwrite(str(ruta), img)
    monkeypatch.setattr(preproceso, "DIR", tmp_path / "cache")
    return ruta


def _fake_llm(monkeypatch, answers):
    llamadas = []

    def pedir_json(prompt, imagenes, **k):
        llamadas.append((prompt, imagenes[0]))
        r = answers[len(llamadas) - 1]
        if isinstance(r, Exception):
            raise r
        return r
    monkeypatch.setattr(api.llm, "pedir_json", pedir_json)
    return llamadas


BUENA = {"medida": "205/55 R16", "servicio": "91V", "dot_completo": "DOT EJ8J 3RT1 3423",
         "dot_fecha": "3423", "marcas": ["XL"]}


def test_two_reads_agree(photo, monkeypatch):
    ll = _fake_llm(monkeypatch, [BUENA, dict(BUENA)])
    r = api.leer_flanco(str(photo), motor="completo")
    assert len(ll) == 2 and ll[0][0] == api.PROMPT_A and ll[1][0] == api.PROMPT_B
    assert str(ll[0][1]).endswith("_recorte.jpg") and str(ll[1][1]).endswith("_clahe.jpg")
    assert r["ancho_mm"] == 205 and r["indice_carga"] == 91 and r["dot"]["semana"] == 34
    assert r["xl"] is True
    assert r["confianza"] == 1.0 and r["avisos"] == []
    assert r["dot_completo"] == "DOT EJ8J 3RT1 3423" and r["dot_fecha"] == "3423"
    assert "fecha 3423" in r["texto_leido"] and "205/55 R16 91V" in r["texto_leido"]
    assert validar(2, r)[1] == []


def test_disagreement_tie_broken_by_c(photo, monkeypatch):
    mala = dict(BUENA, dot_fecha="3421", dot_completo="DOT EJ8J 3RT1 3421")
    ll = _fake_llm(monkeypatch, [mala, BUENA, BUENA])
    r = api.leer_flanco(str(photo), motor="completo")
    assert len(ll) == 3 and ll[2][0] == api.PROMPT_C
    assert r["dot"]["anyo"] == 2023 and r["acuerdo"]["dot"] == "mayoria"
    assert r["dot_fecha"] == "3423"
    assert 0.8 < r["confianza"] < 1.0


def test_tie_without_c_lowers_confidence(photo, monkeypatch):
    mala = dict(BUENA, medida="205/65 R16")
    _fake_llm(monkeypatch, [BUENA, mala])
    monkeypatch.setattr(preproceso, "desenrollar", lambda r: None)
    r = api.leer_flanco(str(photo), motor="completo")
    assert r["perfil_pct"] == 55  # gana la lectura A
    assert r["acuerdo"]["medida"] == "empate"
    assert any("revisar" in a for a in r["avisos"]) and r["confianza"] < 0.85


def test_dot_only_in_dot_completo(photo, monkeypatch):
    sin_fecha = dict(BUENA, dot_fecha=None)
    _fake_llm(monkeypatch, [sin_fecha, sin_fecha])
    r = api.leer_flanco(str(photo), motor="completo")
    assert r["dot"]["anyo"] == 2023 and r["dot_fecha"] == "3423"


def test_nothing_legible(photo, monkeypatch):
    vacia = {"medida": None, "servicio": None, "dot_completo": None, "dot_fecha": None,
             "dudas": ["photo borrosa"]}
    _fake_llm(monkeypatch, [vacia, vacia, vacia])
    r = api.leer_flanco(str(photo), motor="completo")
    assert r["ancho_mm"] is None and r["confianza"] == 0.0
    assert any("a mano" in a for a in r["avisos"])
    assert validar(2, r)[1] == []


def test_llm_failure_never_raises(photo, monkeypatch):
    _fake_llm(monkeypatch, [RuntimeError("cuota"), RuntimeError("cuota")])
    r = api.leer_flanco(str(photo), motor="completo")
    assert r["ancho_mm"] is None and "No se pudo leer" in r["avisos"][0]
    assert validar(2, r)[1] == []


def test_missing_image():
    r = api.leer_flanco("no_existe.jpg")
    assert r["avisos"] and r["ancho_mm"] is None


def test_preprocessing(photo):
    import cv2
    c = preproceso.circulo(cv2.imread(str(photo)))
    assert c and abs(c[0] - 400) < 20 and abs(c[1] - 300) < 20 and abs(c[2] - 260) < 25
    rec = preproceso.recortar(photo)
    h, w = cv2.imread(str(rec)).shape[:2]
    assert w < 800 and abs(w - h) < 30
    assert preproceso.realzar(photo).is_file()
    pol = preproceso.desenrollar(photo)
    assert pol and pol.is_file()


def _fake_ocr(monkeypatch, texto, conf=0.8):
    import sys
    import types
    import nivel2
    falso = types.ModuleType("nivel2.ocr_local")
    falso.leer = lambda ruta, **k: {"texto": texto, "confianza": conf, "avisos": []}
    monkeypatch.setitem(sys.modules, "nivel2.ocr_local", falso)
    monkeypatch.setattr(nivel2, "ocr_local", falso, raising=False)


def test_local_provider(photo, monkeypatch):
    _fake_ocr(monkeypatch, "205/55 R16 91V DOT 3423")
    r = api.leer_flanco(str(photo), proveedor="local")
    assert r["ancho_mm"] == 205 and r["dot"]["anyo"] == 2023 and r["confianza"] > 0.85
    assert r["motor_usado"] == "local" and r["coste_estimado_eur"] == 0.0


def test_auto_local_confirmed(photo, monkeypatch):
    monkeypatch.setattr(api, "CONFIRM", True)
    monkeypatch.setattr(api, "PARALELO", False)  # sequential path (T-194 parallel path: own tests below)
    # T-027: a confident local read is confirmed with 1 cheap call; if they agree, no more calls.
    _fake_ocr(monkeypatch, "205/55 R16 91V DOT 3423", conf=0.9)
    ll = _fake_llm(monkeypatch, [BUENA])
    r = api.leer_flanco(str(photo))  # motor="auto" por defecto
    assert len(ll) == 1 and r["motor_usado"] == "local+barato" and r.get("confirmado") is True
    assert 0 < r["coste_estimado_eur"] < 0.001 and r["dot_fecha"] == "3423"


def test_auto_offline_local_wins(photo, monkeypatch):
    _fake_ocr(monkeypatch, "205/55 R16 91V DOT 3423", conf=0.9)
    _fake_llm(monkeypatch, [RuntimeError("sin red")])
    r = api.leer_flanco(str(photo))
    assert r["motor_usado"] == "local" and r["coste_estimado_eur"] == 0.0 and r["ancho_mm"] == 205


def test_auto_disagreement_full_read(photo, monkeypatch):
    monkeypatch.setattr(api, "CONFIRM", True)
    # didac_04: the local OCR reads 93Y with high confidence; the cheap model reads 98Y -> full read and vote.
    _fake_ocr(monkeypatch, "225/50 R17 93Y DOT 3423", conf=0.96)
    b = dict(BUENA, medida="225/50 R17", servicio="98Y")
    ll = _fake_llm(monkeypatch, [b, b, b, b])
    r = api.leer_flanco(str(photo))
    assert len(ll) >= 3 and r["motor_usado"] == "local+barato"
    assert r["indice_carga"] == 98

def test_auto_falls_back_to_cheap(photo, monkeypatch):
    _fake_ocr(monkeypatch, "TUBELESS 205/55", conf=0.4)  # sin servicio ni DOT
    ll = _fake_llm(monkeypatch, [BUENA, BUENA])
    modelos = []
    orig = api.llm.pedir_json
    def espia(prompt, imagenes, **k):
        modelos.append(k.get("modelo"))
        return orig(prompt, imagenes, **k)
    monkeypatch.setattr(api.llm, "pedir_json", espia)
    r = api.leer_flanco(str(photo), motor="auto")
    # D-039: read A runs in parallel with the local OCR, then A (core.llm cache in real life) + B (+C) break the tie
    assert len(ll) >= 2 and set(modelos) == {api.CHEAP_MODEL}
    assert r["motor_usado"] == "local+barato" and r["coste_estimado_eur"] > 0
    assert r["indice_carga"] == 91 and r["dot"]["anyo"] == 2023
    assert validar(2, r)[1] == []


def test_cheap_engine_uses_lite(photo, monkeypatch):
    modelos = []
    def pedir_json(prompt, imagenes, **k):
        modelos.append(k.get("modelo"))
        return BUENA
    monkeypatch.setattr(api.llm, "pedir_json", pedir_json)
    r = api.leer_flanco(str(photo), motor="barato")
    assert modelos == [api.CHEAP_MODEL] * 2 and r["motor_usado"] == "barato"
    assert "lite" in r["modelo_ia"]


def test_non_image_spends_nothing(tmp_path, monkeypatch):
    ll = _fake_llm(monkeypatch, [])
    f = tmp_path / "x.jpg"
    f.write_text("no soy una imagen")
    r = api.leer_flanco(str(f), motor="barato")
    assert ll == [] and r["motor_usado"] == "ninguno" and "no es una imagen" in r["avisos"][0]


def test_auto_drops_local_doubts_when_llm_reads(photo, monkeypatch):
    import nivel2
    _fake_ocr(monkeypatch, "TUBELESS", conf=0.3)
    nivel2.ocr_local.leer = lambda ruta, **k: {"texto": "TUBELESS", "confianza": 0.3,
                                              "avisos": ["El OCR local no reconoce medida ni DOT"]}
    _fake_llm(monkeypatch, [BUENA, BUENA])
    r = api.leer_flanco(str(photo), motor="auto")
    assert r["motor_usado"] == "local+barato"
    assert not any("OCR local" in a for a in r["avisos"])


def test_postprocessing_hooked(photo, monkeypatch):
    # T-021: the OCR text goes through nivel2.postproceso.corregir before the N1 parser.
    _fake_ocr(monkeypatch, "RADIAL 205155R16 9IV DOT 2826", conf=0.9)
    r = api.leer_flanco(str(photo), motor="local")
    assert (r["ancho_mm"], r["perfil_pct"], r["llanta_pulgadas"]) == (205, 55, 16)
    assert r["indice_carga"] == 91 and r["codigo_velocidad"] == "V"


def test_llm_timeout_auto_keeps_local(photo, monkeypatch):
    monkeypatch.setattr(api, "CONFIRM", True)
    # T-034: if Gemini is slow (rate limit), auto keeps the local OCR and warns.
    import time as _t
    _fake_ocr(monkeypatch, "205/55 R16 91V DOT 3423", conf=0.9)
    monkeypatch.setattr(api, "LLM_TIMEOUT_S", 0.2)
    monkeypatch.setattr(api.llm, "pedir_json", lambda *a, **k: (_t.sleep(2), BUENA)[1])
    t0 = _t.perf_counter()
    r = api.leer_flanco(str(photo), motor="auto")
    assert _t.perf_counter() - t0 < 1.5
    assert r["motor_usado"] == "local" and r["ancho_mm"] == 205
    assert r["respaldo_local"] == "tiempo" and any("a tiempo" in a for a in r["avisos"])


def test_llm_timeout_cheap_does_not_chain_waits(photo, monkeypatch):
    import time as _t
    llamadas = []
    monkeypatch.setattr(api, "LLM_TIMEOUT_S", 0.2)
    def lento(*a, **k):
        llamadas.append(1)
        _t.sleep(1)
        return BUENA
    monkeypatch.setattr(api.llm, "pedir_json", lento)
    t0 = _t.perf_counter()
    r = api.leer_flanco(str(photo), motor="barato")
    assert _t.perf_counter() - t0 < 1.0 and len(llamadas) == 1
    assert r["ancho_mm"] is None and any("tarda" in a for a in r["avisos"])


def test_doubts_not_contradictory_nor_english(photo, monkeypatch):
    # T-067: if size, load and DOT agree across reads, "the size cannot be seen" is not shown;
    # and doubts in English never reach the receptionist.
    con_duda = dict(BUENA, dudas=["No se ve la medida completa ni el índice", "DOT code is partially obscured"])
    _fake_llm(monkeypatch, [con_duda, con_duda])
    r = api.leer_flanco(str(photo), motor="barato")
    assert r["ancho_mm"] == 205 and not any("Lectura dudosa" in a for a in r["avisos"])
    dudosa = dict(BUENA, dot_fecha=None, dot_completo=None,
                  dudas=["último dígito del DOT dudoso", "DOT code is partially obscured"])
    _fake_llm(monkeypatch, [dudosa, dudosa, dudosa])
    r = api.leer_flanco(str(photo), motor="barato")
    dudas = [a for a in r["avisos"] if a.startswith("Lectura dudosa")]
    assert dudas == ["Lectura dudosa: último dígito del DOT dudoso"]


def test_auto_local_first_when_confirm_is_off(photo, monkeypatch):
    # T-074 / D-032 behaviour, now behind RODI_N2_CONFIRM=0 (D-039): a confident local read does not touch the network.
    monkeypatch.setattr(api, "CONFIRM", False)
    _fake_ocr(monkeypatch, "205/55 R16 91V DOT 3423", conf=0.9)
    ll = _fake_llm(monkeypatch, [])
    r = api.leer_flanco(str(photo))
    assert ll == [] and r["motor_usado"] == "local" and r["coste_estimado_eur"] == 0.0


def test_auto_reads_every_photo_with_the_cheap_model_by_default(photo, monkeypatch):
    # D-039 / T-165: with a key, auto asks the cheap model on every photo; local and model agree → one call, done.
    assert api.CONFIRM is True
    monkeypatch.setattr(api, "PARALELO", False)
    _fake_ocr(monkeypatch, "205/55 R16 91V DOT 3423", conf=0.9)
    ll = _fake_llm(monkeypatch, [BUENA])
    r = api.leer_flanco(str(photo))
    assert len(ll) == 1 and r["motor_usado"] == "local+barato" and r.get("confirmado") is True
    assert r["ancho_mm"] == 205 and "respaldo_local" not in r and r["coste_estimado_eur"] > 0


def test_auto_without_key_is_labelled_local(photo, monkeypatch):
    # D-039: no key → the local read is the answer, labelled (motor_usado stays "local" for the app's badge).
    _fake_ocr(monkeypatch, "205/55 R16 91V DOT 3423", conf=0.9)

    def sin_clave(*a, **k):
        raise api.llm.LLMNoDisponible("Falta GEMINI_API_KEY en .env")
    monkeypatch.setattr(api.llm, "pedir_json", sin_clave)
    r = api.leer_flanco(str(photo))
    assert r["motor_usado"] == "local" and r["respaldo_local"] == "sin_clave" and r["ancho_mm"] == 205
    assert any("solo local" in a for a in r["avisos"]) and r["coste_estimado_eur"] == 0.0


def test_model_image_is_resized_for_the_call(photo, monkeypatch):
    # T-165: the model gets the crop with its longest side <= LADO_LLM (1024 px read better than 1600 on real photos)
    import cv2
    _fake_ocr(monkeypatch, "205/55 R16 91V DOT 3423", conf=0.9)
    sizes = []

    def mira(prompt, imagenes=(), **k):
        if prompt in (api.PROMPT_A, api.PROMPT_B):  # the unwrapped strip (C) is sent as it is
            im = cv2.imread(str(imagenes[0]))
            sizes.append(max(im.shape[:2]))
        return BUENA
    monkeypatch.setattr(api, "LADO_LLM", 64)
    monkeypatch.setattr(api.llm, "pedir_json", mira)
    api.leer_flanco(str(photo))
    assert sizes and max(sizes) <= 64


# --- T-150: retake signal when the size cannot be read ---
def test_t150_no_size_asks_to_retake(photo, monkeypatch):
    _fake_ocr(monkeypatch, "RADIAL TUBELESS DOT 3423")
    r = api.leer_flanco(str(photo), proveedor="local")
    assert r["repetir"] is True and r["motivo_repetir"] in ("demasiado_lejos", "borrosa", "sin_texto")
    assert "repite la foto" in r["avisos"][0]
    assert validar(2, r)[1] == []


def test_t150_size_read_never_asks_to_retake(photo, monkeypatch):
    _fake_ocr(monkeypatch, "205/55 R16 91V DOT 3423")
    r = api.leer_flanco(str(photo), proveedor="local")
    assert "repetir" not in r


def test_t150_dark_photo(tmp_path, monkeypatch):
    cv2 = pytest.importorskip("cv2")
    ruta = tmp_path / "oscura.jpg"
    cv2.imwrite(str(ruta), np.full((400, 600, 3), 15, np.uint8))
    monkeypatch.setattr(preproceso, "DIR", tmp_path / "cache")
    _fake_ocr(monkeypatch, "")
    r = api.leer_flanco(str(ruta), proveedor="local")
    assert r["repetir"] is True and r["motivo_repetir"] == "oscura"


# ---------------------------------------------------------------- T-185: DOT-only second pass on sidewall tiles
SIN_DOT = dict(BUENA, dot_completo=None, dot_fecha=None)


@pytest.fixture
def tiles(photo, monkeypatch):
    """The synthetic wheel is too small for real tiles: pretend the sidewall was cut into two."""
    monkeypatch.setattr(preproceso, "teselas_dot", lambda r: [photo, photo])
    monkeypatch.setattr(preproceso, "desenrollar", lambda r: None)
    return photo


def test_dot_pass_settles_a_tie_between_the_normal_reads(tiles, monkeypatch):
    mala = dict(BUENA, dot_fecha="3421", dot_completo="DOT EJ8J 3RT1 3421")
    ll = _fake_llm(monkeypatch, [mala, BUENA, {"dot_completo": "DOT EJ8J 3RT1 3423", "dot_fecha": "3423", "seguro": True}])
    r = api.leer_flanco(str(tiles), motor="barato")
    assert len(ll) == 3 and ll[2][0] == api.PROMPT_DOT
    assert r["dot_fecha"] == "3423" and r["dot"]["anyo"] == 2023 and r["acuerdo"]["dot"] == "mayoria"
    assert r["dot_completo"] == "DOT EJ8J 3RT1 3423" and r["pase_dot"] == {"llamadas": 1, "leido": True}
    assert "dot_motivo" not in r and r["ancho_mm"] == 205
    assert validar(2, r)[1] == []


def test_dot_pass_reads_the_date_the_normal_reads_missed(tiles, monkeypatch):
    _fake_llm(monkeypatch, [SIN_DOT, dict(SIN_DOT), {"dot_completo": None, "dot_fecha": "0924", "seguro": True}])
    r = api.leer_flanco(str(tiles), motor="barato")
    assert r["dot"] == {"semana": 9, "anyo": 2024, "edad_anyos": r["dot"]["edad_anyos"]}
    assert r["acuerdo"]["dot"] == "uno" and any("solo se ha leído una vez" in a for a in r["avisos"])


def test_dot_not_found_says_so_and_asks_for_a_close_up(tiles, monkeypatch):
    _fake_llm(monkeypatch, [SIN_DOT, dict(SIN_DOT), {"dot_completo": None, "dot_fecha": None, "seguro": False}])
    r = api.leer_flanco(str(tiles), motor="barato")
    assert r["dot"] is None and r["dot_motivo"] == "no_encontrado" and r["pase_dot"]["leido"] is False
    assert [a for a in r["avisos"] if "DOT" in a] == [api._MSG_DOT["no_encontrado"]]
    assert r["ancho_mm"] == 205 and not r.get("repetir")


def test_dot_pass_ignores_unsure_or_impossible_dates_and_is_skipped_when_settled(tiles, monkeypatch):
    mala = dict(BUENA, dot_fecha="3421", dot_completo="DOT EJ8J 3RT1 3421")
    for answer in ({"dot_fecha": "3422", "seguro": False}, {"dot_fecha": "6023", "seguro": True}, RuntimeError("quota")):
        _fake_llm(monkeypatch, [mala, BUENA, answer])
        r = api.leer_flanco(str(tiles), motor="barato")
        assert r["dot_fecha"] == "3421" and r["acuerdo"]["dot"] == "empate" and r["dot_motivo"] == "dudoso"
        assert api._MSG_DOT["dudoso"] in r["avisos"]
    ll = _fake_llm(monkeypatch, [BUENA, dict(BUENA)])
    r = api.leer_flanco(str(tiles), motor="barato")
    assert len(ll) == 2 and "pase_dot" not in r
    monkeypatch.setattr(api, "DOT_PASS", False)
    ll = _fake_llm(monkeypatch, [mala, BUENA])
    assert "pase_dot" not in api.leer_flanco(str(tiles), motor="barato") and len(ll) == 2


def test_sidewall_tiles_cover_the_whole_ring_at_full_resolution(tmp_path, monkeypatch):
    cv2 = pytest.importorskip("cv2")
    monkeypatch.setattr(preproceso, "DIR", tmp_path / "cache")
    img = np.full((1800, 2400, 3), 200, np.uint8)
    cv2.circle(img, (1200, 900), 800, (30, 30, 30), -1)
    cv2.circle(img, (1200, 900), 480, (150, 150, 150), -1)
    ruta = tmp_path / "rueda.jpg"
    cv2.imwrite(str(ruta), img)
    ts = preproceso.teselas_dot(ruta)
    assert len(ts) == 5
    h, w = cv2.imread(str(ts[0])).shape[:2]
    assert 500 < h < 1000 and 2500 < w < 3600           # ring 0.45 r high ×2, 108° of arc ×2
    assert preproceso.teselas_dot(tmp_path / "nope.jpg") == []


def test_size_pass_reads_the_size_the_normal_reads_missed_and_ignores_its_dot(tiles, monkeypatch):
    """Whole-wheel photo where the crop misses the code: the pieces of the full photo give size and load/speed;
    the date of that read is NOT used (it has its own pass)."""
    monkeypatch.setattr(preproceso, "teselas_foto", lambda r: [tiles] * 6)
    nada = {"medida": None, "servicio": None, "dot_completo": None, "dot_fecha": None, "marcas": []}

    def pedir_json(prompt, imagenes, **k):
        if prompt == api.PROMPT_TESELAS:
            assert len(imagenes) == 6
            return dict(BUENA, dot_fecha="3421")
        if prompt == api.PROMPT_DOT:
            return {"dot_completo": None, "dot_fecha": None, "seguro": False}
        return dict(nada, marca_modelo="RADIAL TUBELESS")
    monkeypatch.setattr(api.llm, "pedir_json", pedir_json)
    r = api.leer_flanco(str(tiles), motor="barato")
    assert (r["ancho_mm"], r["perfil_pct"], r["llanta_pulgadas"], r["indice_carga"], r["codigo_velocidad"]) == (205, 55, 16, 91, "V")
    assert r["acuerdo"]["medida"] == "uno" and r["acuerdo"]["servicio"] == "uno" and r["pase_teselas"]["leido"] is True
    assert r["dot"] is None and r["dot_motivo"] == "no_encontrado" and not r.get("repetir")
    assert r["texto_leido"].startswith("205/55 R16 91V")


def test_size_pass_does_not_touch_a_settled_size_and_old_dates_need_a_second_witness(tiles, monkeypatch):
    monkeypatch.setattr(preproceso, "teselas_foto", lambda r: [tiles] * 6)
    seen = []

    def pedir_json(prompt, imagenes, **k):
        seen.append(prompt)
        if prompt == api.PROMPT_DOT:
            return {"dot_completo": None, "dot_fecha": "2602", "seguro": True}   # 2002: nobody else saw it
        return dict(SIN_DOT)
    monkeypatch.setattr(api.llm, "pedir_json", pedir_json)
    r = api.leer_flanco(str(tiles), motor="barato")
    assert api.PROMPT_TESELAS not in seen and "pase_teselas" not in r      # size was unanimous
    assert r["dot"] is None and r["pase_dot"]["leido"] is False and r["dot_motivo"] == "no_encontrado"


def test_photo_pieces_cover_the_photo(tmp_path, monkeypatch):
    cv2 = pytest.importorskip("cv2")
    monkeypatch.setattr(preproceso, "DIR", tmp_path / "cache")
    ruta = tmp_path / "rueda.jpg"
    cv2.imwrite(str(ruta), np.full((1800, 3200, 3), 90, np.uint8))
    ts = preproceso.teselas_foto(ruta)
    assert len(ts) == 6
    h, w = cv2.imread(str(ts[0])).shape[:2]
    assert (w, h) == (int(int(3200 / 2.5) * 1.5), int(int(1800 / 1.75) * 1.5))
    small = tmp_path / "small.jpg"
    cv2.imwrite(str(small), np.full((600, 800, 3), 90, np.uint8))
    assert preproceso.teselas_foto(small) == []


def test_parallel_auto_agreement_uses_local_and_a(photo, monkeypatch):
    monkeypatch.setattr(api.llm, "disponible", lambda *a: True)  # a key is configured
    # T-194: A, B and C start with the local OCR; when local and A agree the answer is theirs (B and C paid, unused)
    assert api.PARALELO is True
    _fake_ocr(monkeypatch, "205/55 R16 91V DOT 3423", conf=0.9)
    prompts = []

    def llm(prompt, imagenes=(), **k):
        prompts.append(prompt)
        return BUENA if prompt == api.PROMPT_A else dict(BUENA, medida="205/65 R16")
    monkeypatch.setattr(api.llm, "pedir_json", llm)
    r = api.leer_flanco(str(photo))
    assert set(prompts) >= {api.PROMPT_A, api.PROMPT_B} and r.get("confirmado") is True
    assert r["perfil_pct"] == 55 and r["acuerdo"]["medida"] == "unanime" and r["motor_usado"] == "local+barato"
    assert r["coste_estimado_eur"] == api._cost(api.CHEAP_MODEL, len(prompts))


def test_parallel_auto_same_decision_as_sequential(photo, monkeypatch):
    monkeypatch.setattr(api.llm, "disponible", lambda *a: True)  # a key is configured
    # T-194: on disagreement the parallel path votes on the same reads (local, A, B, C) as the sequential one
    _fake_ocr(monkeypatch, "225/50 R17 93Y DOT 3423", conf=0.96)
    b = dict(BUENA, medida="225/50 R17", servicio="98Y")
    monkeypatch.setattr(api.llm, "pedir_json", lambda prompt, imagenes=(), **k: dict(b))
    seq = []
    for par in (False, True):
        monkeypatch.setattr(api, "PARALELO", par)
        r = api.leer_flanco(str(photo))
        seq.append({k: r[k] for k in ("ancho_mm", "indice_carga", "codigo_velocidad", "dot_fecha", "acuerdo")})
    assert seq[0] == seq[1] and seq[1]["indice_carga"] == 98


def test_parallel_auto_does_not_chain_waits(photo, monkeypatch):
    monkeypatch.setattr(api.llm, "disponible", lambda *a: True)  # a key is configured
    monkeypatch.setattr(preproceso, "teselas_dot", lambda r: [photo, photo])  # synthetic wheel: fake tiles
    # T-194: local OCR, A, B, C and the second passes overlap: ~2 call durations, not 5
    import time as _t
    import nivel2

    def lento_ocr(ruta, **k):
        _t.sleep(0.4)
        return {"texto": "205/55 R16 91V", "confianza": 0.9, "avisos": []}
    _fake_ocr(monkeypatch, "x")
    monkeypatch.setattr(nivel2.ocr_local, "leer", lento_ocr)

    def lento(prompt, imagenes=(), **k):
        _t.sleep(0.4)
        return dict(BUENA, dot_fecha=None, dot_completo=None) if prompt != api.PROMPT_DOT else {
            "dot_fecha": "3423", "dot_completo": "DOT 3423", "seguro": True}
    monkeypatch.setattr(api.llm, "pedir_json", lento)
    t0 = _t.perf_counter()
    r = api.leer_flanco(str(photo))
    assert _t.perf_counter() - t0 < 1.3  # sequential: 0.4 local + 0.4 B + 0.4 C + 0.4 pass = 1.6+
    assert r["pase_dot"]["leido"] is True and r["dot_fecha"] == "3423"


def test_parallel_auto_b_stands_in_when_a_fails(photo, monkeypatch):
    monkeypatch.setattr(api.llm, "disponible", lambda *a: True)  # a key is configured
    # T-194: with three calls at once, A may hit the rate limit; B's read is used instead of falling back to local
    _fake_ocr(monkeypatch, "225/50 R17 93Y", conf=0.96)
    b = dict(BUENA, medida="225/50 R17", servicio="98Y")

    def llm(prompt, imagenes=(), **k):
        if prompt == api.PROMPT_A:
            raise RuntimeError("429")
        return dict(b)
    monkeypatch.setattr(api.llm, "pedir_json", llm)
    r = api.leer_flanco(str(photo))
    assert r["motor_usado"] == "local+barato" and "respaldo_local" not in r and r["indice_carga"] == 98


def test_parallel_auto_skips_the_local_tiled_pass(photo, monkeypatch):
    monkeypatch.setattr(api.llm, "disponible", lambda *a: True)  # a key is configured
    # T-194: with the cloud in use the local OCR skips its x2 tiled pass (offline rescue); offline keeps it
    import nivel2
    _fake_ocr(monkeypatch, "x")
    seen = []
    monkeypatch.setattr(nivel2.ocr_local, "leer",
                        lambda ruta, teselas=True: seen.append(teselas) or {"texto": "205/55 R16 91V", "confianza": 0.9})
    monkeypatch.setattr(api.llm, "pedir_json", lambda *a, **k: BUENA)
    api.leer_flanco(str(photo))
    monkeypatch.setattr(api.llm, "pedir_json", lambda *a, **k: (_ for _ in ()).throw(api.llm.LLMNoDisponible("x")))
    api.leer_flanco(str(photo), motor="local")
    assert seen == [False, True]


def test_parallel_auto_off_without_key_keeps_offline_path(photo, monkeypatch):
    # T-194: without a key the local OCR keeps its x2 tiled pass (offline 65 % untouched)
    import nivel2
    _fake_ocr(monkeypatch, "x")
    seen = []
    monkeypatch.setattr(nivel2.ocr_local, "leer",
                        lambda ruta, teselas=True: seen.append(teselas) or {"texto": "205/55 R16 91V", "confianza": 0.9})
    monkeypatch.setattr(api.llm, "disponible", lambda *a: False)
    monkeypatch.setattr(api.llm, "pedir_json", lambda *a, **k: (_ for _ in ()).throw(api.llm.LLMNoDisponible("x")))
    r = api.leer_flanco(str(photo))
    assert seen == [True] and r["respaldo_local"] == "sin_clave" and r["coste_estimado_eur"] == 0.0


def test_parallel_auto_model_fails_local_gets_its_tiles_back(photo, monkeypatch):
    # T-194: key present but every model read fails (quota) and the quick local read has no size -> tiled pass after all
    import nivel2
    monkeypatch.setattr(api.llm, "disponible", lambda *a: True)
    _fake_ocr(monkeypatch, "x")
    seen = []

    def ocr(ruta, teselas=True):
        seen.append(teselas)
        return {"texto": "205/55 R16 91V" if teselas else "TUBELESS", "confianza": 0.9}
    monkeypatch.setattr(nivel2.ocr_local, "leer", ocr)
    monkeypatch.setattr(api.llm, "pedir_json", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("429 quota")))
    r = api.leer_flanco(str(photo))
    assert seen == [False, True] and r["ancho_mm"] == 205 and r["respaldo_local"] == "sin_respuesta"


def test_parallel_auto_does_not_wait_for_a_straggler(photo, monkeypatch):
    # T-194: one model request stuck behind the rate limit does not hold the answer: B stands in, no "too slow" warning
    import time as _t
    monkeypatch.setattr(api.llm, "disponible", lambda *a: True)
    monkeypatch.setattr(api, "GRACIA_S", 0.3)
    _fake_ocr(monkeypatch, "205/55 R16 91V", conf=0.9)

    def llm(prompt, imagenes=(), **k):
        if prompt == api.PROMPT_A:
            _t.sleep(3)
        return dict(BUENA)
    monkeypatch.setattr(api.llm, "pedir_json", llm)
    t0 = _t.perf_counter()
    r = api.leer_flanco(str(photo))
    assert _t.perf_counter() - t0 < 1.5 and r["ancho_mm"] == 205 and "respaldo_local" not in r
    assert not any("tarda" in a for a in r["avisos"])

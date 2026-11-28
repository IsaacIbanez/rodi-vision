"""Tests for the level 4 rules: python -m pytest nivel4"""
import datetime as dt

import pytest

from core.esquemas import validar
from nivel4.api import desgaste_irregular, edad_anyos, estado_por_mm, informe

HOY = dt.date(2026, 11, 28)


def tyre(mm=(5, 5, 5), medida=(205, 55, 16), anyo=2023, semana=34):
    i, c, e = mm
    return {
        "datos": {"ancho_mm": medida[0], "perfil_pct": medida[1], "llanta_pulgadas": medida[2],
                  "dot": {"semana": semana, "anyo": anyo}},
        "profundidad": {"profundidad_mm": {"interior": i, "centro": c, "exterior": e}},
    }


def car(**kw):
    return {"matricula": "1234ABC", "neumaticos": {p: kw.get(p, tyre()) for p in ("DI", "DD", "TI", "TD")}}


def report_of(v):
    return informe(v, redactar=False, hoy=HOY)


def codes(r):
    return {x["codigo"] for x in r["recomendaciones"]}


@pytest.mark.parametrize("mm,status", [
    (0.5, "ilegal"), (1.59, "ilegal"), (1.6, "cambiar"), (2.9, "cambiar"),
    (3.0, "planificar"), (4.0, "planificar"), (4.1, "correcto"), (8, "correcto"), (None, None)])
def test_traffic_light(mm, status):
    assert estado_por_mm(mm) == status


def test_good_car_and_contract():
    r = report_of(car())
    assert all(n["estado"] == "correcto" for n in r["neumaticos"].values())
    assert codes(r) == {"correcto"}
    _, errors = validar(4, r)
    assert errors == []


def test_rodi_slide_example_change_rear_axle():
    r = report_of(car(DI=tyre((4.8, 4.9, 4.8)), DD=tyre((4.5, 4.6, 4.5)),
                  TI=tyre((2.7, 2.8, 2.7)), TD=tyre((2.9, 3.0, 2.9))))
    assert r["neumaticos"]["TI"]["estado"] == "cambiar"
    assert r["neumaticos"]["TI"]["min_mm"] == 2.7
    assert "cambiar_eje_trasero" in codes(r)
    assert "cambiar_eje_delantero" not in codes(r)
    assert r["recomendaciones"][0]["prioridad"] == "alta"


def test_illegal_do_not_drive():
    r = report_of(car(DI=tyre((1.2, 1.3, 1.2))))
    assert r["neumaticos"]["DI"]["estado"] == "ilegal"
    texto = next(x["texto"] for x in r["recomendaciones"] if x["codigo"] == "cambiar_eje_delantero")
    assert "legal" in texto
    assert "legal" in r["resumen_cliente"]


def test_dot_age():
    assert edad_anyos({"dot": {"semana": 34, "anyo": 2023}}, HOY) == pytest.approx(3.3, abs=0.1)
    assert edad_anyos({"dot": {"edad_anyos": 7}}) == 7
    assert edad_anyos({}) is None
    r = report_of(car(DI=tyre(anyo=2019), TI=tyre(anyo=2014)))
    assert any("revisar" in a for a in r["neumaticos"]["DI"]["avisos"])
    assert "cambiar_edad_DI" not in codes(r)
    assert "cambiar_edad_TI" in codes(r)


def test_difference_same_axle():
    r = report_of(car(TI=tyre((6, 6, 6)), TD=tyre((4.1, 4.2, 4.1))))
    assert "diferencia_eje_trasero" in codes(r)
    assert any("Diferencia" in a for a in r["neumaticos"]["TD"]["avisos"])
    assert "diferencia_eje_delantero" not in codes(r)


def test_different_sizes_same_axle_and_between_axles():
    r = report_of(car(DD=tyre(medida=(195, 65, 15))))
    assert "medidas_distintas_eje_delantero" in codes(r)
    r = report_of(car(TI=tyre(medida=(225, 45, 17)), TD=tyre(medida=(225, 45, 17))))
    assert "medidas_distintas_ejes" in codes(r)
    assert "medidas_distintas_eje_trasero" not in codes(r)


@pytest.mark.parametrize("mm,wear_type,code", [
    ((5.5, 3.5, 5.5), "centro", "revisar_presion"),
    ((3.5, 5.5, 3.5), "bordes", "revisar_presion"),
    ((3.0, 5.0, 5.5), "interior", "revisar_alineacion"),
    ((5.5, 5.0, 3.0), "exterior", "revisar_alineacion"),
])
def test_irregular_wear(mm, wear_type, code):
    assert desgaste_irregular(dict(zip(("interior", "centro", "exterior"), mm))) == wear_type
    assert code in codes(report_of(car(DI=tyre(mm))))


def test_incomplete_data_does_not_break():
    r = report_of({"matricula": "X", "neumaticos": {"DI": {}}})
    assert r["neumaticos"]["DI"]["min_mm"] is None
    assert r["neumaticos"]["DD"]["estado"] is None
    assert "Sin medida" in r["neumaticos"]["DI"]["avisos"][0]
    assert report_of({})["neumaticos"]["TD"]["min_mm"] is None
    # loose grooves: minimum of those present, no irregular wear
    r = report_of(car(DI={"profundidad": {"profundidad_mm": {"interior": None, "centro": 2.5, "exterior": None}}}))
    assert r["neumaticos"]["DI"]["min_mm"] == 2.5


def test_catalan_language():
    v = car(TI=tyre((2.7, 2.8, 2.7)), TD=tyre((2.9, 3.0, 2.9)))
    v["idioma"] = "ca"
    r = report_of(v)
    assert "eix posterior" in r["recomendaciones"][0]["texto"]
    assert r["resumen_cliente"].startswith("Hem revisat 4")
    assert report_of({**v, "idioma": "xx"})["resumen_cliente"].startswith("Hemos revisado")


def test_slow_llm_does_not_block_report(monkeypatch):
    """T-011: if Gemini is slow, the report comes back on time with the template (does not wait for the LLM)."""
    import time
    from core import llm
    from nivel4 import api

    monkeypatch.setattr(api, "TIEMPO_MAX_LLM_S", 0.2)
    monkeypatch.setattr(llm, "pedir_texto", lambda *a, **k: (time.sleep(1.0), "texto del LLM " * 3)[1])
    v = {"neumaticos": {p: tyre((2.5, 2.5, 2.5)) for p in ("DI", "DD", "TI", "TD")}}
    t = time.perf_counter()
    r = informe(v, redactar=True, hoy=HOY)
    assert time.perf_counter() - t < 0.6
    assert r["resumen_cliente"] == informe(v, redactar=False, hoy=HOY)["resumen_cliente"]



def partial(i, c, e, **kw):
    """D-023: a groove may arrive as null (failed photo)."""
    n = tyre((5, 5, 5), **kw)
    n["profundidad"]["profundidad_mm"] = {"interior": i, "centro": c, "exterior": e}
    return n


def test_three_grooves_light_by_minimum_and_pattern():
    v = {"neumaticos": {"DI": tyre((6.0, 6.0, 4.2)), "DD": tyre((6.0, 6.0, 6.0)),
                        "TI": tyre((5.0, 5.0, 5.0)), "TD": tyre((5.0, 5.0, 5.0))}}
    r = informe(v, redactar=False, hoy=HOY)
    assert validar(4, r)[1] == []
    assert r["neumaticos"]["DI"]["min_mm"] == 4.2
    codes = [x["codigo"] for x in r["recomendaciones"]]
    assert "revisar_alineacion" in codes          # one side more worn → alignment
    assert "revisar_taller_zonas" not in codes    # all 3 grooves measured
    assert "diagnóstico rápido" in r["resumen_cliente"]


def test_null_groove_is_not_invented_and_asks_workshop():
    v = {"neumaticos": {"DI": partial(None, 5.0, 4.8), "DD": tyre((5.0, 5.0, 5.0)),
                        "TI": tyre((5.0, 5.0, 5.0)), "TD": tyre((5.0, 5.0, 5.0))}}
    r = informe(v, redactar=False, hoy=HOY)
    assert r["neumaticos"]["DI"]["min_mm"] == 4.8
    assert any("Interior: sin medida" in a for a in r["neumaticos"]["DI"]["avisos"])
    codes = [x["codigo"] for x in r["recomendaciones"]]
    assert "revisar_taller_zonas" in codes
    assert not any(c.startswith(("revisar_presion", "revisar_alineacion")) for c in codes)


def test_null_grooves_in_catalan():
    v = {"idioma": "ca", "neumaticos": {p: partial(None, None, 5.0) for p in ("DI", "DD", "TI", "TD")}}
    r = informe(v, redactar=False, hoy=HOY)
    assert "diagnòstic ràpid" in r["resumen_cliente"]
    assert any("Interior i centre: sense mesura" in a for a in r["neumaticos"]["TD"]["avisos"])


def with_conf(mm, conf):
    n = tyre(mm)
    n["profundidad"]["confianza"] = conf
    return n


def test_unbelievable_or_unreliable_measure_is_not_green():
    """App feedback: 9-12 mm or confidence 0.4 (AI without a coin) must not come out 'correcto'."""
    v = {"idioma": "ca", "neumaticos": {"DI": with_conf((11.4, 11.4, 11.4), 0.89), "DD": with_conf((4.5, 4.5, 4.5), 0.4),
                                        "TI": with_conf((6.0, 6.0, 6.0), 0.9), "TD": with_conf((6.0, 6.0, 6.0), 0.9)}}
    r = informe(v, redactar=False, hoy=HOY)
    assert validar(4, r)[1] == []
    assert r["neumaticos"]["DI"]["estado"] is None and r["neumaticos"]["DD"]["estado"] is None
    assert r["neumaticos"]["TI"]["estado"] == "correcto"
    assert any("poc fiable" in a for a in r["neumaticos"]["DI"]["avisos"])
    codes = [x["codigo"] for x in r["recomendaciones"]]
    assert "repetir_medida_DI" in codes and "correcto" not in codes
    assert "bon estat" not in r["resumen_cliente"]


def test_summary_not_good_condition_with_high_priority_rec():
    v = {"idioma": "ca", "neumaticos": {p: tyre((6, 6, 6), anyo=2014) for p in ("DI", "DD", "TI", "TD")}}
    r = informe(v, redactar=False, hoy=HOY)
    assert any(x["prioridad"] == "alta" for x in r["recomendaciones"])
    assert "bon estat" not in r["resumen_cliente"]


def test_age_in_completed_years_like_n2():
    v = {"neumaticos": {"DI": tyre((6, 6, 6), anyo=2020, semana=5)}}  # ~6.8 years
    r = informe(v, redactar=False, hoy=HOY)
    assert any("Tiene 6 años" in a for a in r["neumaticos"]["DI"]["avisos"])


@pytest.mark.parametrize("vehiculo", [
    {"neumaticos": "not a dict"},
    {"neumaticos": ["DI", "DD"]},
    {"idioma": ["ca"], "neumaticos": {"DI": "x", "DD": {"datos": "y", "profundidad": 3}}},
    {"neumaticos": {"DI": {"datos": {"dot": "2020"}, "profundidad": {"profundidad_mm": [1, 2, 3]}}}},
])
def test_malformed_input_never_raises(vehiculo):
    """T-068 (found by eval/test_robustez.py): odd JSON from the app must not crash the report."""
    r = informe(vehiculo, redactar=False, hoy=HOY)
    assert validar(4, r)[1] == []


def test_negative_depth_is_not_a_traffic_light():
    v = {"neumaticos": {"DI": tyre((-3, 5, 5))}}
    r = informe(v, redactar=False, hoy=HOY)
    assert r["neumaticos"]["DI"]["estado"] is None


def test_local_template_by_default(monkeypatch):
    """D-032 / T-069: with a key but without RODI_N4_LLM=1 the LLM is not called."""
    from core import llm
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.delenv("RODI_N4_LLM", raising=False)
    monkeypatch.setattr(llm, "pedir_texto", lambda *a, **k: (_ for _ in ()).throw(AssertionError("LLM called")))
    r = informe({"neumaticos": {"DI": tyre((5, 5, 5))}}, hoy=HOY)
    assert r["redaccion"] == "plantilla"
    assert validar(4, r)[1] == []


def test_llm_wording_when_enabled(monkeypatch):
    from core import llm
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.setenv("RODI_N4_LLM", "1")
    monkeypatch.setattr(llm, "pedir_texto", lambda *a, **k: "Texto amable reescrito por el modelo para el cliente.")
    r = informe({"neumaticos": {"DI": tyre((5, 5, 5))}}, hoy=HOY)
    assert r["redaccion"] == "llm" and r["resumen_cliente"].startswith("Texto amable")


# ------------------------------------------------------------------ T-141: tonight's new inputs (no LLM)
def faceid(mm):
    """Depth from the Face ID scan (D-037): metodo_usado tof, confianza 0.5, calibracion block → ±1 mm."""
    i, c, e = mm
    t = tyre(mm)
    t["profundidad"].update({"confianza": 0.5, "metodo_usado": "tof",
                             "calibracion": {"sensor": "truedepth", "factor": 1.4, "neumaticos": 2}})
    return t


def test_faceid_near_legal_and_change_thresholds_gives_no_verdict():
    r = report_of(car(DI=faceid((2.2, 2.0, 2.3)), DD=faceid((3.4, 3.3, 3.5))))
    for p, lim in (("DI", "1,6"), ("DD", "3,0")):
        s = r["neumaticos"][p]
        assert s["estado"] is None, s
        assert any("orientativa" in a for a in s["avisos"]) and any(f"{lim} mm" in a for a in s["avisos"])
    assert {"confirmar_medida_DI", "confirmar_medida_DD"} <= codes(r)
    assert not codes(r) & {"cambiar_eje_delantero", "planificar_eje_delantero"}
    txt = r["resumen_cliente"]
    assert "cambiarlo ya" not in txt and "orientativas" in txt and "Los demás están en buen estado" in txt


def test_faceid_far_from_thresholds_concludes_but_is_labelled():
    r = report_of(car(DI=faceid((5.9, 6.0, 6.1)), TI=faceid((0.4, 0.5, 0.4))))
    assert r["neumaticos"]["DI"]["estado"] == "correcto"
    assert r["neumaticos"]["TI"]["estado"] == "ilegal"
    assert all(any("orientativa" in a for a in r["neumaticos"][p]["avisos"]) for p in ("DI", "TI"))


def test_wear_indicator_photo_is_not_orientative():
    t = tyre((None, 2.0, None))
    t["profundidad"].update({"confianza": 0.78, "metodo_usado": "testigo"})
    s = report_of(car(DI=t))["neumaticos"]["DI"]
    assert s["estado"] == "cambiar" and not any("orientativa" in a for a in s["avisos"])


def test_ai_estimate_never_gives_a_verdict():
    t = tyre((None, None, None))
    t["profundidad"].update({"estimacion_ia_mm": {"centro": 3.2}, "metodo_usado": "estimacion_ia", "confianza": 0.3})
    r = report_of(car(DD=t))
    assert r["neumaticos"]["DD"]["estado"] is None and r["neumaticos"]["DD"]["min_mm"] is None
    t2 = tyre((None, 3.2, None))  # even if a client put the AI number in profundidad_mm: confianza 0.3 → no light
    t2["profundidad"].update({"metodo_usado": "estimacion_ia", "confianza": 0.3})
    assert report_of(car(DD=t2))["neumaticos"]["DD"]["estado"] is None


def test_missing_wheels_are_named_in_the_summary():
    v = {"matricula": "1", "idioma": "ca", "neumaticos": {"DI": tyre((4.5, 4.6, 4.5)), "DD": tyre((4.6, 4.7, 4.6))}}
    txt = report_of(v)["resumen_cliente"]
    assert "Hem revisat 2 dels seus 4" in txt and "posterior esquerre i posterior dret" in txt
    assert "Els altres estan en bon estat" in txt


def test_decimal_comma_in_customer_text():
    r = report_of(car(TI=tyre((2.0, 2.0, 2.0)), TD=tyre((6.6, 6.6, 6.6))))
    assert any("Diferencia de 4,6 mm" in a for a in r["neumaticos"]["TD"]["avisos"])


def test_eval_readme_car1_regression():
    v = {"matricula": "1234ABC", "neumaticos": {
        "DI": {"datos": {"ancho_mm": 205, "perfil_pct": 55, "llanta_pulgadas": 16, "dot": {"semana": 12, "anyo": 2021}},
               "profundidad": {"profundidad_mm": {"interior": 5.7, "centro": 3.4, "exterior": 1.8}}},
        "DD": {"profundidad": {"profundidad_mm": {"interior": 6.1, "centro": 6.0, "exterior": 5.9}}},
        "TI": {"profundidad": {"profundidad_mm": {"interior": 1.4, "centro": 1.5, "exterior": 1.5}}},
        "TD": {"profundidad": {"profundidad_mm": {"interior": 3.5, "centro": 3.6, "exterior": 3.4}}}}}
    r = report_of(v)
    assert {p: s["estado"] for p, s in r["neumaticos"].items()} == \
        {"DI": "cambiar", "DD": "correcto", "TI": "ilegal", "TD": "planificar"}
    assert {"cambiar_eje_delantero", "cambiar_eje_trasero", "revisar_alineacion"} <= codes(r)
    assert validar(4, r)[1] == []


def test_report_is_fast():
    import time
    t0 = time.perf_counter()
    for _ in range(50):
        report_of(car(DI=faceid((2.2, 2.0, 2.3))))
    assert (time.perf_counter() - t0) / 50 < 1.0

"""Tests de las reglas del nivel 4: python -m pytest nivel4"""
import datetime as dt

import pytest

from core.esquemas import validar
from nivel4.api import desgaste_irregular, edad_anyos, estado_por_mm, informe

HOY = dt.date(2026, 11, 28)


def neum(mm=(5, 5, 5), medida=(205, 55, 16), anyo=2023, semana=34):
    i, c, e = mm
    return {
        "datos": {"ancho_mm": medida[0], "perfil_pct": medida[1], "llanta_pulgadas": medida[2],
                  "dot": {"semana": semana, "anyo": anyo}},
        "profundidad": {"profundidad_mm": {"interior": i, "centro": c, "exterior": e}},
    }


def coche(**kw):
    return {"matricula": "1234ABC", "neumaticos": {p: kw.get(p, neum()) for p in ("DI", "DD", "TI", "TD")}}


def inf(v):
    return informe(v, redactar=False, hoy=HOY)


def codigos(r):
    return {x["codigo"] for x in r["recomendaciones"]}


@pytest.mark.parametrize("mm,estado", [
    (0.5, "ilegal"), (1.59, "ilegal"), (1.6, "cambiar"), (2.9, "cambiar"),
    (3.0, "planificar"), (4.0, "planificar"), (4.1, "correcto"), (8, "correcto"), (None, None)])
def test_semaforo(mm, estado):
    assert estado_por_mm(mm) == estado


def test_coche_bien_y_contrato():
    r = inf(coche())
    assert all(n["estado"] == "correcto" for n in r["neumaticos"].values())
    assert codigos(r) == {"correcto"}
    _, errores = validar(4, r)
    assert errores == []


def test_ejemplo_slide_rodi_cambiar_eje_trasero():
    r = inf(coche(DI=neum((4.8, 4.9, 4.8)), DD=neum((4.5, 4.6, 4.5)),
                  TI=neum((2.7, 2.8, 2.7)), TD=neum((2.9, 3.0, 2.9))))
    assert r["neumaticos"]["TI"]["estado"] == "cambiar"
    assert r["neumaticos"]["TI"]["min_mm"] == 2.7
    assert "cambiar_eje_trasero" in codigos(r)
    assert "cambiar_eje_delantero" not in codigos(r)
    assert r["recomendaciones"][0]["prioridad"] == "alta"


def test_ilegal_no_circular():
    r = inf(coche(DI=neum((1.2, 1.3, 1.2))))
    assert r["neumaticos"]["DI"]["estado"] == "ilegal"
    texto = next(x["texto"] for x in r["recomendaciones"] if x["codigo"] == "cambiar_eje_delantero")
    assert "legal" in texto
    assert "legal" in r["resumen_cliente"]


def test_edad_dot():
    assert edad_anyos({"dot": {"semana": 34, "anyo": 2023}}, HOY) == pytest.approx(3.3, abs=0.1)
    assert edad_anyos({"dot": {"edad_anyos": 7}}) == 7
    assert edad_anyos({}) is None
    r = inf(coche(DI=neum(anyo=2019), TI=neum(anyo=2014)))
    assert any("revisar" in a for a in r["neumaticos"]["DI"]["avisos"])
    assert "cambiar_edad_DI" not in codigos(r)
    assert "cambiar_edad_TI" in codigos(r)


def test_diferencia_mismo_eje():
    r = inf(coche(TI=neum((6, 6, 6)), TD=neum((4.1, 4.2, 4.1))))
    assert "diferencia_eje_trasero" in codigos(r)
    assert any("Diferencia" in a for a in r["neumaticos"]["TD"]["avisos"])
    assert "diferencia_eje_delantero" not in codigos(r)


def test_medidas_distintas_mismo_eje_y_entre_ejes():
    r = inf(coche(DD=neum(medida=(195, 65, 15))))
    assert "medidas_distintas_eje_delantero" in codigos(r)
    r = inf(coche(TI=neum(medida=(225, 45, 17)), TD=neum(medida=(225, 45, 17))))
    assert "medidas_distintas_ejes" in codigos(r)
    assert "medidas_distintas_eje_trasero" not in codigos(r)


@pytest.mark.parametrize("mm,tipo,codigo", [
    ((5.5, 3.5, 5.5), "centro", "revisar_presion"),
    ((3.5, 5.5, 3.5), "bordes", "revisar_presion"),
    ((3.0, 5.0, 5.5), "interior", "revisar_alineacion"),
    ((5.5, 5.0, 3.0), "exterior", "revisar_alineacion"),
])
def test_desgaste_irregular(mm, tipo, codigo):
    assert desgaste_irregular(dict(zip(("interior", "centro", "exterior"), mm))) == tipo
    assert codigo in codigos(inf(coche(DI=neum(mm))))


def test_datos_incompletos_no_rompen():
    r = inf({"matricula": "X", "neumaticos": {"DI": {}}})
    assert r["neumaticos"]["DI"]["min_mm"] is None
    assert r["neumaticos"]["DD"]["estado"] is None
    assert "Sin medida" in r["neumaticos"]["DI"]["avisos"][0]
    assert inf({})["neumaticos"]["TD"]["min_mm"] is None
    # zonas sueltas: mínimo de las que haya, sin desgaste irregular
    r = inf(coche(DI={"profundidad": {"profundidad_mm": {"interior": None, "centro": 2.5, "exterior": None}}}))
    assert r["neumaticos"]["DI"]["min_mm"] == 2.5


def test_idioma_catalan():
    v = coche(TI=neum((2.7, 2.8, 2.7)), TD=neum((2.9, 3.0, 2.9)))
    v["idioma"] = "ca"
    r = inf(v)
    assert "eix posterior" in r["recomendaciones"][0]["texto"]
    assert r["resumen_cliente"].startswith("Hem revisat 4")
    assert inf({**v, "idioma": "xx"})["resumen_cliente"].startswith("Hemos revisado")


def test_llm_lento_no_bloquea_el_informe(monkeypatch):
    """T-011: si Gemini tarda, el informe sale a tiempo con la plantilla (no espera al LLM)."""
    import time
    from core import llm
    from nivel4 import api

    monkeypatch.setattr(api, "TIEMPO_MAX_LLM_S", 0.2)
    monkeypatch.setattr(llm, "pedir_texto", lambda *a, **k: (time.sleep(1.0), "texto del LLM " * 3)[1])
    v = {"neumaticos": {p: neum((2.5, 2.5, 2.5)) for p in ("DI", "DD", "TI", "TD")}}
    t = time.perf_counter()
    r = informe(v, redactar=True, hoy=HOY)
    assert time.perf_counter() - t < 0.6
    assert r["resumen_cliente"] == informe(v, redactar=False, hoy=HOY)["resumen_cliente"]



def parcial(i, c, e, **kw):
    """D-023: alguna estría puede llegar a null (foto fallida)."""
    n = neum((5, 5, 5), **kw)
    n["profundidad"]["profundidad_mm"] = {"interior": i, "centro": c, "exterior": e}
    return n


def test_tres_estrias_semaforo_por_la_minima_y_patron():
    v = {"neumaticos": {"DI": neum((6.0, 6.0, 4.2)), "DD": neum((6.0, 6.0, 6.0)),
                        "TI": neum((5.0, 5.0, 5.0)), "TD": neum((5.0, 5.0, 5.0))}}
    r = informe(v, redactar=False, hoy=HOY)
    assert validar(4, r)[1] == []
    assert r["neumaticos"]["DI"]["min_mm"] == 4.2
    codigos = [x["codigo"] for x in r["recomendaciones"]]
    assert "revisar_alineacion" in codigos          # un lado más gastado → alineación
    assert "revisar_taller_zonas" not in codigos    # las 3 estrías medidas
    assert "diagnóstico rápido" in r["resumen_cliente"]


def test_una_estria_null_no_se_inventa_y_pide_taller():
    v = {"neumaticos": {"DI": parcial(None, 5.0, 4.8), "DD": neum((5.0, 5.0, 5.0)),
                        "TI": neum((5.0, 5.0, 5.0)), "TD": neum((5.0, 5.0, 5.0))}}
    r = informe(v, redactar=False, hoy=HOY)
    assert r["neumaticos"]["DI"]["min_mm"] == 4.8
    assert any("Interior: sin medida" in a for a in r["neumaticos"]["DI"]["avisos"])
    codigos = [x["codigo"] for x in r["recomendaciones"]]
    assert "revisar_taller_zonas" in codigos
    assert not any(c.startswith(("revisar_presion", "revisar_alineacion")) for c in codigos)


def test_estrias_null_en_catalan():
    v = {"idioma": "ca", "neumaticos": {p: parcial(None, None, 5.0) for p in ("DI", "DD", "TI", "TD")}}
    r = informe(v, redactar=False, hoy=HOY)
    assert "diagnòstic ràpid" in r["resumen_cliente"]
    assert any("Interior i centre: sense mesura" in a for a in r["neumaticos"]["TD"]["avisos"])


def con_conf(mm, conf):
    n = neum(mm)
    n["profundidad"]["confianza"] = conf
    return n


def test_medida_no_creible_o_poco_fiable_no_da_verde():
    """Feedback de app: 9-12 mm o confianza 0,4 (IA sin moneda) no pueden salir 'correcto'."""
    v = {"idioma": "ca", "neumaticos": {"DI": con_conf((11.4, 11.4, 11.4), 0.89), "DD": con_conf((4.5, 4.5, 4.5), 0.4),
                                        "TI": con_conf((6.0, 6.0, 6.0), 0.9), "TD": con_conf((6.0, 6.0, 6.0), 0.9)}}
    r = informe(v, redactar=False, hoy=HOY)
    assert validar(4, r)[1] == []
    assert r["neumaticos"]["DI"]["estado"] is None and r["neumaticos"]["DD"]["estado"] is None
    assert r["neumaticos"]["TI"]["estado"] == "correcto"
    assert any("poc fiable" in a for a in r["neumaticos"]["DI"]["avisos"])
    codigos = [x["codigo"] for x in r["recomendaciones"]]
    assert "repetir_medida_DI" in codigos and "correcto" not in codigos
    assert "bon estat" not in r["resumen_cliente"]


def test_resumen_no_dice_buen_estado_con_recomendacion_alta():
    v = {"idioma": "ca", "neumaticos": {p: neum((6, 6, 6), anyo=2014) for p in ("DI", "DD", "TI", "TD")}}
    r = informe(v, redactar=False, hoy=HOY)
    assert any(x["prioridad"] == "alta" for x in r["recomendaciones"])
    assert "bon estat" not in r["resumen_cliente"]


def test_edad_en_anyos_cumplidos_como_el_n2():
    v = {"neumaticos": {"DI": neum((6, 6, 6), anyo=2020, semana=5)}}  # ~6,8 años
    r = informe(v, redactar=False, hoy=HOY)
    assert any("Tiene 6 años" in a for a in r["neumaticos"]["DI"]["avisos"])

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


def solo_exterior(mm_ext, **kw):
    """D-020: el N3 solo mide la estría exterior; centro e interior llegan a null."""
    n = neum((5, 5, 5), **kw)
    n["profundidad"]["profundidad_mm"] = {"interior": None, "centro": None, "exterior": mm_ext}
    return n


def test_solo_exterior_semaforo_por_la_exterior():
    v = {"neumaticos": {"DI": solo_exterior(5.0), "DD": solo_exterior(5.2),
                        "TI": solo_exterior(2.4), "TD": solo_exterior(2.6)}}
    r = informe(v, redactar=False, hoy=HOY)
    assert validar(4, r)[1] == []
    assert r["neumaticos"]["DI"]["min_mm"] == 5.0 and r["neumaticos"]["DI"]["estado"] == "correcto"
    assert r["neumaticos"]["TI"]["estado"] == "cambiar"
    codigos = [x["codigo"] for x in r["recomendaciones"]]
    assert "cambiar_eje_trasero" in codigos and "revisar_taller_zonas" in codigos
    # No se inventan zonas: ni desgaste irregular ni presión/alineación con una sola zona
    assert not any(c.startswith(("revisar_presion", "revisar_alineacion")) for c in codigos)
    assert any("revisión del mecánico" in a for a in r["neumaticos"]["DI"]["avisos"])


def test_solo_exterior_todo_bien_sigue_diciendo_correcto_y_taller():
    v = {"neumaticos": {p: solo_exterior(6.5) for p in ("DI", "DD", "TI", "TD")}}
    r = informe(v, redactar=False, hoy=HOY)
    codigos = [x["codigo"] for x in r["recomendaciones"]]
    assert "correcto" in codigos and "revisar_taller_zonas" in codigos
    assert "diagnóstico rápido" in r["resumen_cliente"]


def test_solo_exterior_diferencia_en_el_eje_pide_taller():
    v = {"neumaticos": {"DI": solo_exterior(6.5), "DD": solo_exterior(4.2),
                        "TI": solo_exterior(6.0), "TD": solo_exterior(6.0)}}
    r = informe(v, redactar=False, hoy=HOY)
    assert "diferencia_eje_delantero" in [x["codigo"] for x in r["recomendaciones"]]


def test_solo_exterior_en_catalan():
    v = {"idioma": "ca", "neumaticos": {p: solo_exterior(5.0) for p in ("DI", "DD", "TI", "TD")}}
    r = informe(v, redactar=False, hoy=HOY)
    assert "diagnòstic ràpid" in r["resumen_cliente"]
    assert any("revisió del mecànic" in a for a in r["neumaticos"]["TD"]["avisos"])

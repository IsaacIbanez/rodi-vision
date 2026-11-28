"""Compares detectar() with the real list of damages.

    python -m nivel5.evaluar                     # data/propio/nivel5/danos.csv
    python -m nivel5.evaluar --dir other/folder

Rodi mode (no danos.csv): `python -m nivel5.evaluar --dir data/rodi/nivel5` reads the sheets
<video>.txt (zone, damage, confidence, where it is seen) and also matches by time.

`<dir>/danos.csv` (one row per real damage; a video without damage = one row with an empty part):
    video,pieza,lado,tipo,gravedad,notas
    coche1.mp4,puerta trasera,izquierda,rayon,leve,rayón de 10 cm
`pieza` is free text ("puerta trasera"); it is combined with `lado` into the canonical part.
Each detected damage is matched with a real one: exact (same canonical part), by zone (neighbouring
part on the same side, or same side), or false positive.
"""
from __future__ import annotations

import argparse
import csv
import sys
import time
from collections import defaultdict
from pathlib import Path

from nivel5.api import LADOS, PIEZAS, _SINONIMOS, _enum, _pieza, _plano, detectar

DIR = Path("data/propio/nivel5")


def _estricta(texto: str) -> str:
    """Like _pieza, but requires the base word of the part to be in the text."""
    c = _pieza(texto)
    plano = _plano(texto)
    for a, b in _SINONIMOS:
        plano = plano.replace(a, b)
    return c if c.split("_")[0] in plano else "otro"


def _singular(texto: str) -> str:
    """'faros delanteros' -> 'faro delantero', 'retrovisores' -> 'retrovisor' (Rodi's sheets use plurals)."""
    out = []
    for w in (texto or "").split():
        if w.endswith("es") and w[:-2].endswith(("r", "l", "n")):
            w = w[:-2]
        elif w.endswith("s") and len(w) > 3:
            w = w[:-1]
        out.append(w)
    return " ".join(out)


def pieza_real(pieza: str, lado: str) -> tuple[str, str | None]:
    """Free-text part + side -> (canonical part, canonical side). Plurals and "ambos" (both sides, e.g.
    "retrovisores ambos") are understood: the part of one side is returned with side None (T-125)."""
    if _plano(lado or "") in ("ambos", "ambas", "los_dos", "las_dos"):
        return pieza_real(_singular(pieza), "izquierda")[0], None
    if pieza and _estricta(pieza) == "otro" and _estricta(_singular(pieza)) != "otro":
        pieza = _singular(pieza)
    p, side = _pieza_real(pieza, lado)
    if p == "otro" and pieza:
        p = _por_palabras(pieza, _enum(lado, LADOS))
        side = PIEZAS.get(p) or _enum(lado, LADOS) if p != "otro" else side
    return p, side


def _norm(w: str) -> str:
    w = _singular(w)
    return w[:-1] if len(w) > 3 and w[-1] in "ao" else w


def _por_palabras(texto: str, lado_c: str | None) -> str:
    """Last resort for free text ("Borde del techo", "Portón trasero", "Bajo de puerta / estribo izquierdo"):
    the canonical part whose words all appear in the text (most words first, then earliest in the text)."""
    plano = _plano(texto)
    for a, b in _SINONIMOS:
        plano = plano.replace(a, b)
    words = [_norm(w) for w in plano.split("_") if w]
    best, key = "otro", None
    for part in PIEZAS:
        base = part
        for suf in ("_izquierda", "_derecha", "_izquierdo", "_derecho"):
            base = base[: -len(suf)] if base.endswith(suf) else base
        toks = [_norm(t) for t in base.split("_")]
        if base == "otro" or not all(t in words for t in toks):
            continue
        k = (-len(toks), words.index(toks[0]))
        if key is None or k < key:
            best, key = base, k
    if best == "otro" or best in PIEZAS:
        return best
    side = lado_c if lado_c in ("izquierda", "derecha") else "izquierda"
    return next((p for p in (f"{best}_{side}", f"{best}_{side[:-1]}o") if p in PIEZAS), "otro")


def _pieza_real(pieza: str, lado: str) -> tuple[str, str | None]:
    lado_c = _enum(lado, LADOS)
    p = _estricta(pieza)
    propio = PIEZAS.get(p)
    if p != "otro" and propio not in ("izquierda", "derecha"):
        return p, propio or lado_c  # bumper, bonnet, roof...: the side is the part's own
    if lado_c in ("izquierda", "derecha"):
        if p == "otro" and pieza:
            # "puerta trasera" + izquierda -> puerta_trasera_izquierda (or retrovisor_izquierdo).
            for suf in ("a", "o"):
                cand = _estricta(f"{pieza} {lado_c[:-1]}{suf}")
                if lado_c[:-1] in cand:
                    p = cand
                    break
        elif propio != lado_c:
            p = p.replace("izquierd", "#").replace("derech", "izquierd").replace("#", "derech")
    return p, (PIEZAS.get(p) or lado_c)


def _base(p: str) -> str:
    return p.split("_")[0]


def _seg(mmss: str) -> float:
    m, s = mmss.split(":")
    return int(m) * 60 + int(s)


def leer_ficha(ruta: Path) -> dict:
    """Rodi .txt sheet -> {"matricula", "vehiculo", "recorrido", "danos": [...]}."""
    import re
    texto = ruta.read_text(encoding="utf-8", errors="replace")
    cab = {k: (re.search(rf"^{k}:\s*(.+)$", texto, re.M) or [None, None])[1]
           for k in ("Vehículo", "Matrícula", "Recorrido")}
    danos = []
    for linea in texto.splitlines():
        c = [x.strip() for x in linea.split("|")]
        if len(c) < 5 or not c[0].isdigit():
            continue
        zona, desperfecto, seg, donde = c[1], c[2], c[3].lower(), c[4]
        z = zona.lower()
        lado = ("izquierda" if re.search(r"izq", z) else "derecha" if re.search(r"derech|dcha", z)
                else None)
        primera = re.split(r"[,(]", zona)[0]
        if re.search(r"\bamb[oa]s\b|\b(los|las) dos\b", z):  # "Ambos faros delanteros", "Retrovisores (los dos)"
            lado = None
            pieza, lado_c = pieza_real(re.sub(r"(?i)\bamb[oa]s\b", "", primera).strip(), "ambos")
        else:
            pieza, lado_c = pieza_real(primera, lado or "")
        if pieza == "otro":
            pieza, lado_c = pieza_real(zona, lado or "")
        if pieza == "otro":
            lado_c = lado or ("detras" if "traser" in z else "delante" if "delanter" in z else None)
        if pieza in ("parachoques_delantero", "parachoques_trasero") and lado:
            lado_c = lado_c  # corner: the contract side is delante/detras
        rangos = []
        for a, b in re.findall(r"(\d+:\d{2})(?:\s*-\s*(\d+:\d{2}))?", donde):
            rangos.append((_seg(a), _seg(b or a)))
        danos.append({"pieza": pieza, "lado": lado_c, "esquina": lado, "texto": zona,
                      "desperfecto": desperfecto, "seguridad": seg, "rangos": rangos or None})
    return {"matricula": cab["Matrícula"], "vehiculo": cab["Vehículo"],
            "recorrido": cab["Recorrido"], "danos": danos}


def _en_tiempo(real: dict, det: dict, margen: float = 2.0) -> bool:
    if not real.get("rangos"):
        return True  # "Todo el vídeo" (whole video)
    ti = det.get("t_ini") if det.get("t_ini") is not None else det.get("timestamp_s")
    tf = det.get("t_fin") if det.get("t_fin") is not None else det.get("timestamp_s")
    if ti is None:
        return False
    return any(ti <= b + margen and a - margen <= tf for a, b in real["rangos"])


def emparejar_ficha(reales: list[dict], detectados: list[dict]) -> dict:
    """Exact (same part, in time) > zone (same side/neighbouring part, in time) >
    part without time > false positive."""
    libres_r, libres_d = list(reales), list(detectados)
    res = {"exactos": [], "zona": [], "pieza_fuera_de_tiempo": [], "falsos_positivos": [],
           "no_detectados": []}
    reglas = (
        ("exactos", lambda r, d: r["pieza"] == d["pieza"] and _en_tiempo(r, d)),
        ("zona", lambda r, d: _en_tiempo(r, d) and (
            (r["lado"] and r["lado"] == d.get("lado")) or
            (r["esquina"] and r["esquina"] in (d["pieza"].replace("izquierd", "izquierda_")
                                              .replace("derech", "derecha_")))
            or _base(r["pieza"]) == _base(d["pieza"]) != "otro")),
        ("pieza_fuera_de_tiempo", lambda r, d: r["pieza"] == d["pieza"] != "otro"),
    )
    for clave, regla in reglas:
        for r in list(libres_r):
            d = next((x for x in libres_d if regla(r, x)), None)
            if d:
                libres_r.remove(r)
                libres_d.remove(d)
                res[clave].append((r, d))
    res["falsos_positivos"] = libres_d
    res["no_detectados"] = libres_r
    return res


def emparejar(reales: list[dict], detectados: list[dict]) -> dict:
    libres = list(reales)
    res = {"exactos": [], "zona": [], "falsos_positivos": [], "no_detectados": []}
    # 1st exact, 2nd same zone (wing/door neighbours on the same side, or same side).
    pendientes = []
    for d in detectados:
        r = next((x for x in libres if x["pieza"] == d["pieza"]), None)
        if r:
            libres.remove(r)
            res["exactos"].append((r, d))
        else:
            pendientes.append(d)
    for d in pendientes:
        r = next((x for x in libres if x["lado"] and x["lado"] == d.get("lado")), None)
        if r:
            libres.remove(r)
            res["zona"].append((r, d))
        else:
            res["falsos_positivos"].append(d)
    res["no_detectados"] = libres
    return res


def evaluar_fichas(d: Path, solo: list[str] | None = None, modelo: str | None = None) -> None:
    """Rodi mode: each <video>.mp4 with its sheet <video>.txt."""
    tot = defaultdict(int)
    for ficha in sorted(d.glob("*.txt")):
        if solo and ficha.stem not in solo:
            continue
        video = next((v for v in d.glob(f"{ficha.stem}.*") if v.suffix.lower() in
                      (".mp4", ".mov", ".webm")), None)
        if video is None:
            continue
        real = leer_ficha(ficha)
        t0 = time.perf_counter()
        r = detectar(str(video), modelo=modelo)
        tot["segundos"] += time.perf_counter() - t0
        e = emparejar_ficha(real["danos"], r["danos"])
        print(f"\n## {video.name}:{len(real['danos'])} en la ficha, {len(r['danos'])} detectados")
        print(f"  matrícula: ficha {real['matricula']} · leída {r.get('matricula')}")
        print(f"  vehículo:  ficha {real['vehiculo']} · leído {r.get('vehiculo')}")
        print(f"  recorrido: ficha {real['recorrido']}")
        print(f"             leído {' > '.join(x['vista'] for x in r.get('recorrido', []))}")
        for clave, icono in (("exactos", "✅"), ("zona", "🟡"), ("pieza_fuera_de_tiempo", "🕒")):
            for x, y in e[clave]:
                print(f"  {icono} [{x['seguridad']}] {x['texto'][:40]:<40} → {y['pieza']} "
                      f"({y['tipo']}, {y.get('donde_se_ve')}, {y.get('seguridad')})")
        for y in e["falsos_positivos"]:
            print(f"  ❌ no está en la ficha: {y['pieza']} {y['tipo']} {y.get('donde_se_ve')} "
                  f"[{y.get('seguridad')}] · {y.get('descripcion')}")
        for x in e["no_detectados"]:
            print(f"  ⬜ no detectado [{x['seguridad']}]: {x['texto']} · {x['desperfecto']}")
        for av in r["avisos"]:
            print(f"  · {av}")
        tot["reales"] += len(real["danos"])
        tot["fuertes"] += sum(x["seguridad"] in ("alta", "media-alta") for x in real["danos"])
        tot["fuertes_ok"] += sum(x["seguridad"] in ("alta", "media-alta")
                                 for x, _ in e["exactos"] + e["zona"])
        tot["detectados"] += len(r["danos"])
        tot["exactos"] += len(e["exactos"])
        tot["zona"] += len(e["zona"])
        tot["fuera"] += len(e["pieza_fuera_de_tiempo"])
        tot["fp"] += len(e["falsos_positivos"])
        tot["mat_ok"] += bool(real["matricula"] and r.get("matricula") and
                              _plano(real["matricula"]) == _plano(r["matricula"]))
        tot["videos"] += 1
    n = max(tot["reales"], 1)
    print("\n| Métrica | Valor |\n|---|---|")
    print(f"| Vídeos | {tot['videos']} |")
    print(f"| Daños en fichas / detectados | {tot['reales']} / {tot['detectados']} |")
    print(f"| Pieza exacta (y en su tiempo) | {tot['exactos']}/{tot['reales']} "
          f"({100 * tot['exactos'] / n:.0f} %) |")
    print(f"| Exacta o misma zona | {tot['exactos'] + tot['zona']}/{tot['reales']} "
          f"({100 * (tot['exactos'] + tot['zona']) / n:.0f} %) |")
    print(f"| Daños de seguridad alta/media-alta encontrados | {tot['fuertes_ok']}/{tot['fuertes']} |")
    print(f"| Pieza bien pero fuera de tiempo | {tot['fuera']} |")
    print(f"| Detectados que no están en la ficha | {tot['fp']} |")
    print(f"| Matrícula correcta | {tot['mat_ok']}/{tot['videos']} |")
    print(f"| Modelo · tiempo medio | {modelo or 'defecto'} · "
          f"{tot['segundos'] / max(tot['videos'], 1):.0f} s/vídeo |")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(DIR))
    ap.add_argument("--solo", nargs="*", help="solo estos vídeos (sin extensión)")
    ap.add_argument("--modelo", default=None, help="ej. gemini-3.5-flash-lite (D-014)")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    d = Path(a.dir)
    if not (d / "danos.csv").is_file() and list(d.glob("*.txt")):
        evaluar_fichas(d, a.solo, a.modelo)
        return
    por_video: dict[str, list[dict]] = defaultdict(list)
    for f in csv.DictReader(open(d / "danos.csv", encoding="utf-8")):
        por_video[f["video"]]  # video without damage: row with an empty part
        if (f.get("pieza") or "").strip():
            p, lado = pieza_real(f["pieza"], f.get("lado", ""))
            por_video[f["video"]].append({"pieza": p, "lado": lado,
                                          "tipo": _enum(f.get("tipo"), ("rayon", "golpe",
                                                        "abolladura", "rotura", "llanta_rascada",
                                                        "otro"), "otro"),
                                          "texto": f"{f['pieza']} {f.get('lado', '')}".strip()})

    tot = defaultdict(int)
    for video, reales in por_video.items():
        r = detectar(str(d / video))
        e = emparejar(reales, r["danos"])
        lado_ok = sum(1 for x, y in e["exactos"] + e["zona"] if x["lado"] == y.get("lado"))
        print(f"\n## {video}: {len(reales)} reales, {len(r['danos'])} detectados"
              f"{' · matrícula ' + r['matricula'] if r.get('matricula') else ''}")
        for x, y in e["exactos"]:
            print(f"  ✅ {x['texto']:<28} → {y['pieza']} ({y['tipo']}, t={y['timestamp_s']})")
        for x, y in e["zona"]:
            print(f"  🟡 {x['texto']:<28} → {y['pieza']} (misma zona, t={y['timestamp_s']})")
        for y in e["falsos_positivos"]:
            print(f"  ❌ falso positivo: {y['pieza']} {y['tipo']} t={y['timestamp_s']} "
                  f"conf={y['confianza']} · {y.get('descripcion')}")
        for x in e["no_detectados"]:
            print(f"  ⬜ no detectado: {x['texto']}")
        for av in r["avisos"]:
            print(f"  · {av}")
        tot["reales"] += len(reales)
        tot["detectados"] += len(r["danos"])
        tot["exactos"] += len(e["exactos"])
        tot["zona"] += len(e["zona"])
        tot["fp"] += len(e["falsos_positivos"])
        tot["lado_ok"] += lado_ok

    n = max(tot["reales"], 1)
    print("\n| Métrica | Valor |\n|---|---|")
    print(f"| Vídeos | {len(por_video)} |")
    print(f"| Daños reales / detectados | {tot['reales']} / {tot['detectados']} |")
    print(f"| Pieza exacta | {tot['exactos']}/{tot['reales']} ({100 * tot['exactos'] / n:.0f} %) |")
    print(f"| Pieza exacta o misma zona | {tot['exactos'] + tot['zona']}/{tot['reales']} "
          f"({100 * (tot['exactos'] + tot['zona']) / n:.0f} %) |")
    emp = max(tot["exactos"] + tot["zona"], 1)
    print(f"| Lado correcto (de los emparejados) | {tot['lado_ok']}/{tot['exactos'] + tot['zona']} "
          f"({100 * tot['lado_ok'] / emp:.0f} %) |")
    print(f"| Falsos positivos | {tot['fp']} |")


if __name__ == "__main__":
    main()

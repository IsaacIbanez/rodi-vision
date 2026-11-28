"""Compara detectar() con la lista real de daños.

    python -m nivel5.evaluar                     # data/propio/nivel5/danos.csv
    python -m nivel5.evaluar --dir otra/carpeta

`<dir>/danos.csv` (una fila por daño real; un vídeo sin daños = una fila con pieza vacía):
    video,pieza,lado,tipo,gravedad,notas
    coche1.mp4,puerta trasera,izquierda,rayon,leve,rayón de 10 cm
`pieza` en texto libre ("puerta trasera"); se combina con `lado` para la pieza canónica.
Empareja cada daño detectado con uno real: exacto (misma pieza canónica), por zona (pieza
vecina del mismo lado o mismo lado), o falso positivo.
"""
from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

from nivel5.api import PIEZAS, _enum, _pieza, detectar, LADOS

DIR = Path("data/propio/nivel5")


def pieza_real(pieza: str, lado: str) -> tuple[str, str | None]:
    """Pieza libre + lado -> (pieza canónica, lado canónico)."""
    lado_c = _enum(lado, LADOS)
    p = _pieza(pieza)
    if pieza and lado_c in ("izquierda", "derecha") and not any(
            s in p for s in ("izquierd", "derech")):
        # "puerta trasera" + izquierda -> puerta_trasera_izquierda (o retrovisor_izquierdo).
        for suf in ("a", "o"):
            cand = _pieza(f"{pieza} {lado_c[:-1]}{suf}")
            if lado_c[:-1] in cand:
                p = cand
                break
    elif p != "otro" and lado_c in ("izquierda", "derecha") and PIEZAS.get(p) in (
            "izquierda", "derecha") and PIEZAS[p] != lado_c:
        p = p.replace("izquierd", "#").replace("derech", "izquierd").replace("#", "derech")
    return p, (PIEZAS.get(p) or lado_c)


def _base(p: str) -> str:
    return p.split("_")[0]


def emparejar(reales: list[dict], detectados: list[dict]) -> dict:
    libres = list(reales)
    res = {"exactos": [], "zona": [], "falsos_positivos": [], "no_detectados": []}
    # 1.º exactos, 2.º misma zona (vecinas aleta/puerta del mismo lado, o mismo lado).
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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(DIR))
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    d = Path(a.dir)
    por_video: dict[str, list[dict]] = defaultdict(list)
    for f in csv.DictReader(open(d / "danos.csv", encoding="utf-8")):
        por_video[f["video"]]  # vídeo sin daños: fila con pieza vacía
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

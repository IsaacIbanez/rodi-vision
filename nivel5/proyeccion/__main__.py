"""py -m nivel5.proyeccion <video> [--malla path.glb]   (T-186: damages projected onto the mesh with VGGT poses)"""
import argparse
import json
import sys

from nivel5.proyeccion import build


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="py -m nivel5.proyeccion")
    ap.add_argument("videos", nargs="+")
    ap.add_argument("--malla", help="GLB of the clean car mesh (glTF Y-up, front +X); default = placeholder boxes")
    a = ap.parse_args(argv)
    for v in a.videos:
        doc = build(v, a.malla)
        res = {}
        for d in doc["danos"]:
            res[d["metodo"]] = res.get(d["metodo"], 0) + 1
        print(v, json.dumps({"malla": doc["malla"], "medidas_m": doc["medidas_m"], "danos": res,
                             "en_su_zona": f"{doc['revision']['en_su_zona']}/{doc['revision']['danos']}",
                             "fuera": doc["revision"]["fuera"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

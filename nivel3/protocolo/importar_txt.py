"""Pasa fotos con su .txt (01.jpg + 01.txt) a medidas.csv.

Uso: py -3 nivel3/protocolo/importar_txt.py data/propio/nivel3/didac [--id-prefijo D]
Formato del .txt (flexible): líneas o pares `clave=valor` separados por espacios/;/,
  zona=interior|centro|exterior|toda · interior=6.2 · centro=6.0 · exterior=5.1
  ref=profundimetro|moneda_visual|twi · variante=moneda|libre|testigo|regla|rasante · notas=...
Abreviaturas válidas: int/cen/ext, i/c/e. Coma decimal admitida. Idempotente: no duplica filas.
"""
import argparse
import csv
import re
import sys
from pathlib import Path

CABECERA = ["neumatico_id", "foto", "variante", "zona", "mm_real", "punto_medida", "notas"]
ZONAS = {"interior": "interior", "int": "interior", "i": "interior",
         "centro": "centro", "centre": "centro", "cen": "centro", "c": "centro",
         "exterior": "exterior", "ext": "exterior", "e": "exterior"}
EXT = (".jpg", ".jpeg", ".png", ".heic", ".webp")


def leer_txt(p: Path) -> dict:
    texto = p.read_text(encoding="utf-8", errors="replace")
    d = {}
    m = re.search(r"notas?\s*[=:]\s*(.*)", texto, re.I)
    if m:
        d["notas"] = m.group(1).strip()
        texto = texto[: m.start()]
    for k, v in re.findall(r"([A-Za-zÀ-ú_]+)\s*[=:]\s*([^\s;,]+(?:[.,]\d+)?)", texto):
        d[k.lower()] = v.strip()
    if not any(z in d for z in ZONAS):  # solo números: "6.2 6.0 5.1" = int cen ext
        nums = re.findall(r"\d+(?:[.,]\d+)?", texto)
        if len(nums) == 3:
            d.update(zip(["interior", "centro", "exterior"], nums))
    return d


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta", type=Path)
    ap.add_argument("--csv", type=Path)
    ap.add_argument("--id-prefijo", default="")
    a = ap.parse_args()
    raiz = a.csv.parent if a.csv else Path(__file__).resolve().parents[2] / "data/propio/nivel3"
    csv_path = a.csv or raiz / "medidas.csv"
    existentes = set()
    if csv_path.exists():
        with csv_path.open(encoding="utf-8-sig", newline="") as f:
            existentes = {(r["foto"], r["zona"]) for r in csv.DictReader(f)}
    nuevas = []
    for img in sorted(p for p in a.carpeta.iterdir() if p.suffix.lower() in EXT):
        txt = img.with_suffix(".txt")
        if not txt.exists():
            print(f"AVISO: {img.name} sin .txt")
            continue
        d = leer_txt(txt)
        mm = {ZONAS[k]: v.replace(",", ".") for k, v in d.items() if k in ZONAS}
        zona_foto = ZONAS.get(d.get("zona", "").lower(), "")
        zonas = [zona_foto] if zona_foto else sorted(mm)
        nid = a.id_prefijo + (d.get("id") or d.get("neumatico") or img.stem)
        foto = img.resolve().relative_to(raiz.resolve()).as_posix()
        notas = "; ".join(x for x in [f"ref={d['ref']}" if "ref" in d else "", d.get("notas", "")] if x)
        for z in zonas or [""]:
            if (foto, z) in existentes:
                continue
            nuevas.append({"neumatico_id": nid, "foto": foto, "variante": d.get("variante", "moneda"),
                           "zona": z, "mm_real": mm.get(z, ""), "punto_medida": "", "notas": notas})
    nuevo = not csv_path.exists() or csv_path.stat().st_size == 0
    with csv_path.open("a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CABECERA)
        if nuevo:
            w.writeheader()
        w.writerows(nuevas)
    print(f"{len(nuevas)} filas nuevas en {csv_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

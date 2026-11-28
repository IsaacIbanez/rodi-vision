"""Valida data/propio/nivel3/medidas.csv frente a las fotos en disco.

Uso: python nivel3/protocolo/validar_dataset.py [ruta_dataset]
Comprueba: cabecera, variante/zona válidas, mm_real numérico, que cada fila
tenga su foto y que cada foto esté en alguna fila. Resume la repetibilidad
del profundímetro (diferencia entre medidas repetidas de la misma zona).
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

CABECERA = ["neumatico_id", "foto", "variante", "zona", "mm_real", "punto_medida", "notas"]
VARIANTES = {"moneda", "regla", "rasante", "testigo", "libre"}
ZONAS = {"interior", "centro", "exterior", ""}  # "" = foto sin zona concreta
EXT = {".jpg", ".jpeg", ".png", ".heic"}


def main(raiz: Path) -> int:
    csv_path = raiz / "medidas.csv"
    if not csv_path.exists():
        print(f"ERROR: no existe {csv_path}")
        return 1
    errores, avisos = [], []
    fotos_csv = set()
    medidas = defaultdict(list)  # (neumatico, zona) -> [mm]
    with csv_path.open(encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        if r.fieldnames != CABECERA:
            errores.append(f"cabecera {r.fieldnames} != {CABECERA}")
        filas = list(r)
    for i, fila in enumerate(filas, start=2):
        nid, foto = (fila.get("neumatico_id") or "").strip(), (fila.get("foto") or "").strip()
        var, zona = (fila.get("variante") or "").strip(), (fila.get("zona") or "").strip()
        if not nid:
            errores.append(f"L{i}: neumatico_id vacío")
        if var and var not in VARIANTES:
            errores.append(f"L{i}: variante '{var}' no válida")
        if zona not in ZONAS:
            errores.append(f"L{i}: zona '{zona}' no válida")
        mm = (fila.get("mm_real") or "").strip().replace(",", ".")
        if mm:
            try:
                v = float(mm)
                if not 0 <= v <= 15:
                    avisos.append(f"L{i}: mm_real {v} fuera de rango")
                if zona:
                    medidas[(nid, zona)].append(v)
            except ValueError:
                errores.append(f"L{i}: mm_real '{mm}' no es número")
        if foto:
            p = raiz / foto
            fotos_csv.add(p.resolve())
            if not p.exists():
                errores.append(f"L{i}: falta la foto {foto}")
    fotos_disco = {p.resolve() for p in raiz.rglob("*") if p.suffix.lower() in EXT}
    for p in sorted(fotos_disco - fotos_csv):
        avisos.append(f"foto sin fila en el CSV: {p.relative_to(raiz.resolve())}")

    print(f"Filas: {len(filas)} · fotos en disco: {len(fotos_disco)} · "
          f"neumáticos: {len({f['neumatico_id'] for f in filas})}")
    difs = [max(v) - min(v) for v in medidas.values() if len(v) >= 2]
    if difs:
        print(f"Repetibilidad profundímetro: {len(difs)} zonas repetidas, "
              f"dif. media {sum(difs)/len(difs):.2f} mm, máx {max(difs):.2f} mm")
    for a in avisos:
        print("AVISO:", a)
    for e in errores:
        print("ERROR:", e)
    print("OK" if not errores else f"{len(errores)} error(es)")
    return 1 if errores else 0


if __name__ == "__main__":
    raiz = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / "data/propio/nivel3"
    sys.exit(main(raiz))

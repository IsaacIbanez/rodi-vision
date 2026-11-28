# data/propio/nivel5 — our own 360° videos (HUMANOS T3)

How to record: `nivel5/protocolo/PROTOCOLO_VIDEO.md` (one page + phone checklist in ca/es).

- Videos here: `<car>_entrada.mp4` and `<car>_salida.mp4` (same car; tape on a door before the exit video).
- Truth: `danos.csv` = `video,pieza,lado,tipo,gravedad,notas`, one row per damage per video; part names from the
  closed list in `nivel5/README.md`; write `tape` in `notas` for the tape (only in the `_salida` rows).
- Score: `py -3 nivel5/protocolo/puntuar_propio.py` → found/truth and correct/detections per video, and whether the
  tape comes out as a NEW damage in the entry/exit comparison.
- Upload with `bash scripts/publicar.sh "data: …" data/propio/nivel5` (D-011, files < 50 MB).

# data/propio/nivel5 — our own 360° videos (HUMANOS T3)

How to record: `nivel5/protocolo/PROTOCOLO_VIDEO.md` (one page + phone checklist in ca/es).

- Videos here: `<car>_entrada.mp4` and `<car>_salida.mp4` (same car; tape on a door before the exit video).
- Truth: `danos.csv` = `video,pieza,lado,tipo,gravedad,notas`, one row per damage per video; part names from the
  closed list in `nivel5/README.md`; write `tape` in `notas` for the tape (only in the `_salida` rows).
- Score: `py -3 nivel5/protocolo/puntuar_propio.py` → found/truth and correct/detections per video, and whether the
  tape comes out as a NEW damage in the entry/exit comparison.
- Upload with `bash scripts/publicar.sh "data: …" data/propio/nivel5` (D-011, files < 50 MB).

## xsara (2026-11-29, Isaac) — street car with many real damages
- `xsara_entrada.mp4` (from IMG_7786.MOV, 33.8 s) and `xsara_salida.mp4` (from IMG_7787.MOV, 27.5 s): two 360° walks
  round the SAME car (silver Citroën Xsara, parked in the street, at night under street lamps, phone held upright).
  Transcoded to 1080x1920 H.264 without audio; the 4K originals stay on Isaac's laptop.
- No tape and nothing changed between the two: the entry/exit comparison must report **0 new damages** (anything
  "new" is a false positive of the comparison).
- A stranger's car: fine for our tests in the private repo (D-011); do not show its plate in the pitch or the deck.
- Truth rows in `danos.csv` are written by eye from the frames (T-197).

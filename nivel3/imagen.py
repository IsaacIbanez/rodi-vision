"""Ingesta de fotos de móvil para el N3: que cualquier foto llegue a OpenCV bien orientada.

normalizar(ruta) -> (ruta_utilizable | None, aviso | None)
- Giro EXIF (móvil en vertical): se aplica, porque cv2.imread lo ignora.
- HEIC/HEIF (iPhone): con `pillow-heif` instalado se convierte; sin él, aviso claro.
- Rutas con acentos/espacios: cv2.imread falla en Windows con no-ASCII → copia en caché.
La copia normalizada va a data/cache/n3/<hash>.jpg; si la foto ya vale tal cual, se devuelve igual.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

CACHE = Path(__file__).resolve().parent.parent / "data" / "cache" / "n3"
EXT_OK = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
EXT_HEIC = {".heic", ".heif"}


def _orientacion(ruta: Path) -> int:
    try:
        from PIL import Image
        with Image.open(ruta) as im:
            return int(im.getexif().get(0x0112, 1) or 1)
    except Exception:  # noqa: BLE001
        return 1


def normalizar(ruta) -> tuple[str | None, str | None]:
    ruta = Path(ruta)
    if not ruta.is_file():
        return None, None
    ext = ruta.suffix.lower()
    if ext in EXT_OK and str(ruta).isascii() and _orientacion(ruta) == 1:
        return str(ruta), None
    try:
        from PIL import Image, ImageOps
        if ext in EXT_HEIC:
            try:
                from pillow_heif import register_heif_opener
                register_heif_opener()
            except ImportError:
                return None, "Foto HEIC de iPhone: pon la cámara en 'Más compatible' (JPG) o instala pillow-heif."
        h = hashlib.sha1(ruta.read_bytes()).hexdigest()[:16]
        destino = CACHE / f"{h}.jpg"
        if not destino.is_file():
            CACHE.mkdir(parents=True, exist_ok=True)
            with Image.open(ruta) as im:
                ImageOps.exif_transpose(im).convert("RGB").save(destino, quality=95)
        return str(destino), None
    except Exception:  # noqa: BLE001
        return None, None

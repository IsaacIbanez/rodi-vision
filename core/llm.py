"""Single access point to AI models (D-005, D-007). Local-first (D-032): levels call this only as a
fallback when their local result is missing or low-confidence.

Main provider: Gemini (free tier, `GEMINI_API_KEY`; Flash-Lite by default, D-021). Claude through the API
is optional (`ANTHROPIC_API_KEY`), only as a second reading of images/text.

    from core import llm
    datos = llm.pedir_json("Lee el flanco y devuelve {...}", imagenes=["foto.jpg"])
    texto = llm.pedir_texto("Redacta el informe a partir de: ...")
    danos = llm.pedir_json("Lista los daños ...", video="recorrido.mp4")

- Keys are read from the environment (`.env` via python-dotenv). Never written in code.
- Retries with exponential backoff on 429/5xx (free-tier limits).
- Disk cache (`data/cache/llm/`, ignored by git) keyed by (provider, model, prompt, files): repeating a
  test spends no requests. Disable it with `cache=False` or `RODI_LLM_CACHE=0`.
- D-011 replaced D-006: Rodi's data MAY go to external APIs; `RODI_BLOQUEAR_DATOS_RODI=1` blocks it again.
Public names stay in Spanish until "contract v3" (D-028 phase 2).
"""
from __future__ import annotations

import base64
import hashlib
import json
import mimetypes
import os
import re
import time
from pathlib import Path
from typing import Any, Optional, Sequence

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover
    pass

RAIZ = Path(__file__).resolve().parent.parent
DIR_CACHE = RAIZ / "data" / "cache" / "llm"

# Cheap model by default: on the free tier the Flash models run out of quota with 429 (measured by n12, 17:42).
MODELO_GEMINI = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
# If the default model is overloaded (503/429), these are tried in order.
RESERVA_GEMINI = [m for m in os.getenv("GEMINI_RESERVA", "gemini-3.1-flash-lite,gemini-3.6-flash").split(",") if m]
MODELO_CLAUDE = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")

REINTENTOS = int(os.getenv("RODI_LLM_REINTENTOS", "4"))


class LLMError(RuntimeError):
    """Model call failed (after retries) or the answer is invalid."""


class LLMNoDisponible(LLMError):
    """The API key or the provider library is missing."""


class LLMCuotaAgotada(LLMError):
    """429 for a long-lived quota (per-day free tier): not retried; `salto_s` = seconds to skip that model."""

    def __init__(self, msg: str, salto_s: float = 1800.0):
        super().__init__(msg)
        self.salto_s = salto_s


# ---------------------------------------------------------------- helpers

def disponible(proveedor: str = "gemini") -> bool:
    """True if there is a key for that provider (useful for simulated answers in the backend)."""
    return bool(os.getenv(_var_key(proveedor)))


def _var_key(proveedor: str) -> str:
    return {"gemini": "GEMINI_API_KEY", "claude": "ANTHROPIC_API_KEY"}[proveedor]


def _key(proveedor: str) -> str:
    k = os.getenv(_var_key(proveedor))
    if not k and proveedor == "gemini":
        k = os.getenv("GOOGLE_API_KEY")
    if not k:
        raise LLMNoDisponible(f"Falta {_var_key(proveedor)} en .env")
    return k


def _comprobar_d006(rutas: Sequence[Path]) -> None:
    """D-011 replaces D-006: Rodi's data MAY go to external APIs. The hook stays in case it has to be
    blocked again (RODI_BLOQUEAR_DATOS_RODI=1)."""
    if os.getenv("RODI_BLOQUEAR_DATOS_RODI") != "1":
        return
    dir_rodi = (RAIZ / "data" / "rodi").resolve()
    for r in rutas:
        try:
            r.resolve().relative_to(dir_rodi)
        except ValueError:
            continue
        raise LLMError(f"{r} es un dato de Rodi y RODI_BLOQUEAR_DATOS_RODI=1.")


def _mime(ruta: Path) -> str:
    m, _ = mimetypes.guess_type(ruta.name)
    if m:
        return m
    return {".heic": "image/heic", ".heif": "image/heif", ".webp": "image/webp"}.get(
        ruta.suffix.lower(), "application/octet-stream"
    )


def _huella(proveedor: str, modelo: str, prompt: str, rutas: Sequence[Path], extra: str) -> str:
    h = hashlib.sha256()
    for parte in (proveedor, modelo, prompt, extra):
        h.update(parte.encode("utf-8"))
        h.update(b"\0")
    for r in rutas:
        h.update(hashlib.sha256(r.read_bytes()).digest())
    return h.hexdigest()


def _usar_cache(cache: bool) -> bool:
    return cache and os.getenv("RODI_LLM_CACHE", "1") != "0"


def _leer_cache(huella: str) -> Optional[str]:
    f = DIR_CACHE / f"{huella}.txt"
    return f.read_text(encoding="utf-8") if f.exists() else None


def _guardar_cache(huella: str, texto: str) -> None:
    DIR_CACHE.mkdir(parents=True, exist_ok=True)
    (DIR_CACHE / f"{huella}.txt").write_text(texto, encoding="utf-8")


def _reintentable(e: Exception) -> bool:
    txt = f"{type(e).__name__} {e}".lower()
    codigo = getattr(e, "code", None) or getattr(e, "status_code", None)
    if isinstance(codigo, int) and (codigo == 429 or codigo >= 500):
        return True
    return any(s in txt for s in ("429", "resource_exhausted", "rate", "503", "500",
                                  "unavailable", "overloaded", "timeout", "deadline"))


# Models whose quota is exhausted for a long time (per-day free-tier limit): model -> time.time() until which it
# is skipped. Retrying such a 429 only burns ~30 s of backoff per call (found by n3, T-124).
_AGOTADOS: dict[str, float] = {}
_ESPERA_LARGA_S = 60.0        # a 429 asking to wait longer than this is treated as "quota gone", not "slow down"
_SALTO_DEFECTO_S = 1800.0     # how long to skip a model when the error does not say when the quota comes back
_SALTO_MAX_S = 6 * 3600.0


def _retry_delay_s(txt: str) -> Optional[float]:
    """Seconds the provider asks to wait, from 'retryDelay: 34800s' / 'Please retry in 34.2s' (None if absent)."""
    m = (re.search(r"retry_?delay['\"]?\s*[:=]\s*['\"]?\s*(\d+(?:\.\d+)?)\s*s", txt, re.I)
         or re.search(r"retry in\s+(\d+(?:\.\d+)?)\s*s", txt, re.I))
    return float(m.group(1)) if m else None


def _cuota_larga(e: Exception) -> Optional[float]:
    """If `e` is a 429 for a per-day quota (or one that asks to wait > 1 min), the seconds to skip the model."""
    txt = f"{type(e).__name__} {e}"
    bajo = txt.lower()
    codigo = getattr(e, "code", None) or getattr(e, "status_code", None)
    if codigo != 429 and "429" not in bajo and "resource_exhausted" not in bajo:
        return None
    espera = _retry_delay_s(txt)
    diaria = "perday" in bajo.replace("_", "").replace(" ", "")
    if not diaria and (espera is None or espera <= _ESPERA_LARGA_S):
        return None
    return min(espera if espera and espera > _ESPERA_LARGA_S else _SALTO_DEFECTO_S, _SALTO_MAX_S)


def _agotado(modelo: str) -> bool:
    hasta = _AGOTADOS.get(modelo)
    if hasta is None:
        return False
    if time.time() >= hasta:
        _AGOTADOS.pop(modelo, None)
        return False
    return True


def olvidar_agotados() -> None:
    """Forget which models were marked as out of quota (tests, or after changing the API key)."""
    _AGOTADOS.clear()


def _con_reintentos(fn):
    espera = 2.0
    for intento in range(REINTENTOS + 1):
        try:
            return fn()
        except LLMError:
            raise
        except Exception as e:  # noqa: BLE001 — errors from different SDKs
            salto = _cuota_larga(e)
            if salto is not None:  # daily quota gone: waiting a few seconds cannot help
                raise LLMCuotaAgotada(f"{type(e).__name__}: {e}", salto) from e
            if intento >= REINTENTOS or not _reintentable(e):
                raise LLMError(f"{type(e).__name__}: {e}") from e
            time.sleep(espera)
            espera = min(espera * 2, 60)


def extraer_json(texto: str) -> Any:
    """Extracts the JSON from the model answer (tolerates ```json ... ``` and surrounding text)."""
    t = texto.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", t, re.S)
    if m:
        t = m.group(1).strip()
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        pass
    for abre, cierra in (("{", "}"), ("[", "]")):
        i, j = t.find(abre), t.rfind(cierra)
        if i != -1 and j > i:
            try:
                return json.loads(t[i : j + 1])
            except json.JSONDecodeError:
                continue
    raise LLMError(f"La respuesta no es JSON: {texto[:200]!r}")


# ---------------------------------------------------------------- providers

def _gemini(prompt: str, imagenes: list[Path], video: Optional[Path], modelo: str,
            como_json: bool, temperatura: float) -> str:
    try:
        from google import genai
        from google.genai import types
    except ImportError as e:
        raise LLMNoDisponible("Instala google-genai (requirements.txt)") from e

    cliente = genai.Client(api_key=_key("gemini"))
    partes: list[Any] = []
    for img in imagenes:
        partes.append(types.Part.from_bytes(data=img.read_bytes(), mime_type=_mime(img)))
    archivo = None
    try:
        if video is not None:
            archivo = _con_reintentos(lambda: cliente.files.upload(file=str(video)))
            limite = time.time() + 300
            while getattr(archivo.state, "name", str(archivo.state)) == "PROCESSING":
                if time.time() > limite:
                    raise LLMError("Gemini tarda demasiado en procesar el vídeo")
                time.sleep(3)
                nombre = archivo.name
                # Inside the retry wrapper (T-146): a transient 5xx/429 while polling must be retried and, if it
                # persists, surface as LLMError so pedir_texto can fall back to the reserve model.
                archivo = _con_reintentos(lambda: cliente.files.get(name=nombre))
            if getattr(archivo.state, "name", str(archivo.state)) == "FAILED":
                raise LLMError("Gemini no pudo procesar el vídeo")
            partes.append(archivo)
        partes.append(prompt)

        config = types.GenerateContentConfig(
            temperature=temperatura,
            response_mime_type="application/json" if como_json else None,
        )
        resp = _con_reintentos(
            lambda: cliente.models.generate_content(model=modelo, contents=partes, config=config)
        )
    finally:
        # T-147: do not leave the customer's video (number plate) on the provider's side until its 48 h expiry.
        if archivo is not None:
            try:
                cliente.files.delete(name=archivo.name)
            except Exception:  # noqa: BLE001 — best effort; the file expires on its own anyway
                pass
    texto = getattr(resp, "text", None)
    if not texto:
        raise LLMError("Gemini devolvió una respuesta vacía (¿bloqueada por seguridad?)")
    return texto


def _claude(prompt: str, imagenes: list[Path], video: Optional[Path], modelo: str,
            como_json: bool, temperatura: float) -> str:
    if video is not None:
        raise LLMError("Claude no acepta vídeo: usa Gemini o extrae fotogramas")
    try:
        import anthropic
    except ImportError as e:
        raise LLMNoDisponible("Instala anthropic (requirements.txt)") from e

    cliente = anthropic.Anthropic(api_key=_key("claude"), max_retries=0)
    contenido: list[dict] = []
    for img in imagenes:
        contenido.append({
            "type": "image",
            "source": {"type": "base64", "media_type": _mime(img),
                       "data": base64.b64encode(img.read_bytes()).decode("ascii")},
        })
    texto_prompt = prompt + ("\n\nResponde SOLO con JSON válido, sin texto alrededor." if como_json else "")
    contenido.append({"type": "text", "text": texto_prompt})
    resp = _con_reintentos(lambda: cliente.messages.create(
        model=modelo, max_tokens=4096, temperature=temperatura,
        messages=[{"role": "user", "content": contenido}],
    ))
    return "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")


_PROVEEDORES = {"gemini": (_gemini, lambda: MODELO_GEMINI), "claude": (_claude, lambda: MODELO_CLAUDE)}


# ---------------------------------------------------------------- public API

def pedir_texto(prompt: str, imagenes: Sequence[str | Path] = (), video: str | Path | None = None,
                proveedor: str = "gemini", modelo: str | None = None, temperatura: float = 0.0,
                cache: bool = True, _json: bool = False) -> str:
    """Returns the text of the model answer."""
    if proveedor not in _PROVEEDORES:
        raise ValueError(f"Proveedor desconocido: {proveedor}")
    fn, modelo_def = _PROVEEDORES[proveedor]
    modelo = modelo or modelo_def()
    rutas_img = [Path(p) for p in imagenes]
    ruta_vid = Path(video) if video is not None else None
    todas = rutas_img + ([ruta_vid] if ruta_vid else [])
    for r in todas:
        if not r.is_file():
            raise FileNotFoundError(r)
    _comprobar_d006(todas)

    huella = None
    if _usar_cache(cache):
        huella = _huella(proveedor, modelo, prompt, todas, f"json={_json};t={temperatura}")
        guardado = _leer_cache(huella)
        if guardado is not None:
            return guardado
    candidatos = [modelo]
    if proveedor == "gemini" and modelo == MODELO_GEMINI:
        candidatos += [m for m in RESERVA_GEMINI if m != modelo]
    vivos = [m for m in candidatos if not _agotado(m)]
    if not vivos:  # fail fast: the caller's local fallback (D-032) answers at once instead of after the backoff
        raise LLMCuotaAgotada(f"Quota exhausted for {', '.join(candidatos)} (skipped until it resets)")
    for i, mod in enumerate(vivos):
        try:
            texto = fn(prompt, rutas_img, ruta_vid, mod, _json, temperatura)
            break
        except LLMCuotaAgotada as e:
            _AGOTADOS[mod] = time.time() + e.salto_s  # skip it from now on; try the next model immediately
            if i == len(vivos) - 1:
                raise
        except LLMError as e:
            if i == len(vivos) - 1 or not _reintentable(e):
                raise
    if huella:
        _guardar_cache(huella, texto)
    return texto


def pedir_json(prompt: str, imagenes: Sequence[str | Path] = (), video: str | Path | None = None,
               proveedor: str = "gemini", modelo: str | None = None, temperatura: float = 0.0,
               cache: bool = True) -> Any:
    """Like pedir_texto, but asks for JSON and returns it parsed (dict/list)."""
    texto = pedir_texto(prompt, imagenes, video, proveedor, modelo, temperatura, cache, _json=True)
    return extraer_json(texto)

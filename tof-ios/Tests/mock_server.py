"""A stand-in for the Rodi Vision server, for the simulator round trip in CI (T-209, stdlib only).

    python3 Tests/mock_server.py <port> <received.json>

GET /                      a page that, like the web app's "3D scan" button, navigates to
                           rodidepth://capturar?rueda=DI&subir=<this server>/api/escaneo/<token>&… and then polls
POST /api/escaneo/<token>  the scan RodiDepth uploads (multipart, field `escaneo`): unpacked and checked exactly as
                           the real backend reads it; a summary is written to <received.json>
GET /api/escaneo/<token>   {"estado": "esperando"} until the scan arrives, then the summary

The CI job loads the page in the app's web view (iOS Simulator, mock depth source) and passes only if the scan
arrived with the right shape: this exercises the link interception, the capture gate, the file the Swift code
writes, the upload and the way back to the page, without a phone.
"""
import base64
import json
import sys
import zlib
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

TOKEN = "ci-token-123456"
SCANS = {}
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("received.json")

PAGE = """<!doctype html><html lang="ca"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Mock reception</title>
<style>body{font-family:-apple-system,sans-serif;background:#fbfaf6;color:#1f2023;margin:0;padding:24px}
h1{font-weight:900;font-size:30px}#s{font-size:20px;font-weight:700;padding:18px;border-radius:22px;background:#fff}
.ok{background:#dcf1e3!important;color:#14653a}</style></head><body>
<h1>MOCK RECEPTION</h1><p>Wheel DI. This page stands in for the web app inside the app's web view.</p>
<div id="s">waiting to open the scan…</div>
<script>
const s = document.getElementById('s');
const link = 'rodidepth://capturar?rueda=DI&subir=' + encodeURIComponent(location.origin + '/api/escaneo/__TOKEN__')
  + '&idioma=ca&cuenta=0&vistas=3&pausa=3';
let opened = false;
setTimeout(() => { opened = true; s.textContent = 'scan link opened, polling…'; window.location.href = link; }, 2500);
setInterval(async () => {
  if (!opened) return;
  const r = await (await fetch('/api/escaneo/__TOKEN__')).json();
  if (r.estado !== 'esperando') {
    s.className = 'ok';
    s.textContent = 'SCAN RECEIVED: ' + r.frames + ' frames, ' + r.vistas + ' views, wheel ' + r.posicion
      + (r.problemas.length ? ' — PROBLEMS: ' + r.problemas.join('; ') : ' — file OK');
  }
}, 1000);
</script></body></html>""".replace("__TOKEN__", TOKEN)


def part(body: bytes, boundary: bytes, name: bytes) -> bytes:
    """Content of the multipart field `name` (b'' if it is not there)."""
    for chunk in body.split(b"--" + boundary):
        head, sep, data = chunk.partition(b"\r\n\r\n")
        if sep and b'name="' + name + b'"' in head:
            return data[:-2] if data.endswith(b"\r\n") else data
    return b""


def check(raw: bytes, position: str) -> dict:
    """What the backend needs from a RodiDepth file; `problemas` lists everything that is not as documented."""
    problems = []
    doc = json.loads(zlib.decompress(raw, -15))      # raw DEFLATE, as nivel3.profundidad_xr.load_captures reads it
    caps = doc.get("capturas") or []
    maps = [c.get("mapa") or {} for c in caps]
    views = doc.get("vistas") or []
    config = doc.get("config") or {}
    for i, m in enumerate(maps):
        w, h = m.get("ancho", 0), m.get("alto", 0)
        data = base64.b64decode(m.get("datos_b64") or "")
        if len(data) != w * h * 2 or w < 100 or h < 100:
            problems.append(f"frame {i}: {len(data)} bytes for {w}x{h}")
        if m.get("formato") != "luminance-alpha" or m.get("raw_to_m") != 0.0001:
            problems.append(f"frame {i}: format {m.get('formato')} / {m.get('raw_to_m')}")
    tags = [m.get("vista") for m in maps]
    per_view = {v: tags.count(v) for v in sorted(set(t for t in tags if t is not None))}
    if not maps:
        problems.append("no frames")
    if config.get("modo") == "guiado":
        if len(views) != config.get("vistas") or sorted(per_view) != list(range(len(views))):
            problems.append(f"views {len(views)} of {config.get('vistas')}, tags {per_view}")
        if any(n != config.get("fotogramas") for n in per_view.values()):
            problems.append(f"frames per view {per_view}, expected {config.get('fotogramas')}")
        if any(not {"inclinacion_x", "inclinacion_y", "distancia_mm"} <= set(v) for v in views):
            problems.append("a view without tilt / distance")
    if "rodidepth/" not in (doc.get("dispositivo") or ""):
        problems.append(f"dispositivo {doc.get('dispositivo')!r}")
    if (doc.get("etiqueta") or {}).get("rueda") != position:
        problems.append(f"etiqueta.rueda {(doc.get('etiqueta') or {}).get('rueda')!r} vs posicion {position!r}")
    times = [m.get("t", 0) for m in maps]
    if any(b <= a for a, b in zip(times, times[1:])):
        problems.append("timestamps do not increase")
    return {"estado": "hecho", "frames": len(maps), "vistas": len(views), "por_vista": per_view, "posicion": position,
            "config": config, "dispositivo": doc.get("dispositivo"), "fotos": len(doc.get("fotos") or []),
            "bytes": len(raw), "problemas": problems}


class Handler(BaseHTTPRequestHandler):
    def send(self, code: int, body: bytes, kind: str = "application/json") -> None:
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self.path.startswith("/api/escaneo/"):
            token = self.path.rsplit("/", 1)[-1]
            self.send(200, json.dumps(SCANS.get(token, {"estado": "esperando"})).encode())
        elif self.path == "/" or self.path.startswith("/?"):
            self.send(200, PAGE.encode(), "text/html; charset=utf-8")
        else:
            self.send(404, b"{}")

    def do_POST(self) -> None:  # noqa: N802
        token = self.path.rsplit("/", 1)[-1]
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        kind = self.headers.get("Content-Type") or ""
        try:
            boundary = kind.split("boundary=", 1)[1].strip().encode()
            position = part(body, boundary, b"posicion").decode()
            summary = check(part(body, boundary, b"escaneo"), position)
        except Exception as e:  # noqa: BLE001 — the summary must say why, the CI step prints it
            summary = {"estado": "hecho", "frames": 0, "vistas": 0, "posicion": "?", "problemas": [f"unreadable upload: {e!r}"]}
        summary["token"] = token
        SCANS[token] = summary
        OUT.write_text(json.dumps(summary, indent=1), encoding="utf-8")
        self.send(200, json.dumps({"ok": True, "id": "ci"}).encode())

    def log_message(self, fmt: str, *args) -> None:
        sys.stderr.write("mock_server: " + (fmt % args) + "\n")


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8765), Handler).serve_forever()

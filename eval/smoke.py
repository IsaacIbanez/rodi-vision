"""Demo-server smoke test (T-140): "is the demo server healthy?" in about a minute.

    python -m eval.smoke                                   # http://localhost:8000
    python -m eval.smoke --url https://xxxx.trycloudflare.com
    python -m eval.smoke --no-browser                      # API checks only
    scripts\\smoke.ps1 [-Url …]   ·   bash scripts/smoke.sh [URL]

1. `/api/salud` and `/api/n1`…`/api/n5` with one small REAL input each, every answer validated with
   `core.esquemas.validar` (the contract): N2 one sidewall photo (`motor=local`), N3 one wear-indicator photo AND
   the Face ID scan file, N4 `car1.json` of eval/README.md, N5 a Rodi video of the demo cache bundle (T-128).
2. The full reception in a headless browser (plate → 4 wheels → review → 360° → report + QR) if Node + Edge/Chrome
   exist; otherwise "skipped" (never a FAIL for that).
3. One line per check: OK / WARN / FAIL + seconds + engine; final verdict; exit code 1 only on FAIL.

Zero cold LLM calls: N2 runs `motor=local`, N4 uses templates, N5 uses a video of the cache bundle, which is
imported first when the server is this machine (`python -m nivel5.cache_demo import`, never overwrites). Against
a remote URL the bundle must already be imported on that server: if N5 answers `no_disponible` it is a WARN.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable, Optional
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import httpx  # noqa: E402

from core.esquemas import validar  # noqa: E402

N2_PHOTO = ROOT / "data/propio/nivel2/didac_01.jpg"
N3_PHOTO = ROOT / "data/propio/nivel3/nil/F01.jpg"
N3_SCAN = ROOT / "data/propio/nivel3/tof/R01_DI_td_r1.json.zz"
N5_VIDEO = ROOT / "data/rodi/nivel5/sergi.mp4"          # in the cache bundle (4 damages), 8 MB
CAR1 = {"matricula": "1234ABC", "neumaticos": {
    "DI": {"datos": {"ancho_mm": 205, "perfil_pct": 55, "llanta_pulgadas": 16, "dot": {"semana": 12, "anyo": 2021}},
           "profundidad": {"profundidad_mm": {"interior": 5.7, "centro": 3.4, "exterior": 1.8}}},
    "DD": {"profundidad": {"profundidad_mm": {"interior": 6.1, "centro": 6.0, "exterior": 5.9}}},
    "TI": {"profundidad": {"profundidad_mm": {"interior": 1.4, "centro": 1.5, "exterior": 1.5}}},
    "TD": {"profundidad": {"profundidad_mm": {"interior": 3.5, "centro": 3.6, "exterior": 3.4}}}}}
SMOKE_DIR = ROOT / "data" / "cache" / "smoke"          # outside git: node_modules, screenshots

RESULTS: list[tuple[str, str, float, str]] = []         # (check, OK|WARN|FAIL|SKIP, seconds, detail)


def _line(check: str, status: str, secs: float, detail: str) -> None:
    RESULTS.append((check, status, secs, detail))
    print(f"{status:<4} {check:<22} {secs:6.1f} s  {detail}", flush=True)


def _check(name: str, level: int | None, call: Callable[[], httpx.Response],
           judge: Callable[[dict], tuple[str, str]] | None = None) -> dict | None:
    t0 = time.perf_counter()
    try:
        r = call()
        secs = time.perf_counter() - t0
        if r.status_code != 200:
            _line(name, "FAIL", secs, f"HTTP {r.status_code}: {r.text[:160]}")
            return None
        data = r.json()
    except Exception as e:  # noqa: BLE001 — a smoke test reports, it never crashes
        _line(name, "FAIL", time.perf_counter() - t0, f"{type(e).__name__}: {e}")
        return None
    if level is not None:
        _, problems = validar(level, data)
        if problems:
            _line(name, "FAIL", secs, f"breaks the contract: {problems[:3]}")
            return data
    status, detail = judge(data) if judge else ("OK", "")
    _line(name, status, secs, detail)
    return data


def _files(*pairs: tuple[str, Path]) -> list[tuple[str, tuple[str, bytes, str]]]:
    out = []
    for field, p in pairs:
        ctype = "image/jpeg" if p.suffix.lower() == ".jpg" else "video/mp4" if p.suffix == ".mp4" \
            else "application/octet-stream"
        out.append((field, (p.name, p.read_bytes(), ctype)))
    return out


def _is_local(url: str) -> bool:
    return (urlparse(url).hostname or "") in ("localhost", "127.0.0.1", "0.0.0.0")


def api_checks(url: str) -> None:
    c = httpx.Client(base_url=url.rstrip("/"), timeout=httpx.Timeout(240.0, connect=15.0), follow_redirects=True)

    def j_salud(d: dict) -> tuple[str, str]:
        levels = d.get("niveles", {})
        not_real = [k for k, v in levels.items() if v != "real"]
        txt = f"levels {'all real' if not not_real else 'NOT real: ' + ', '.join(not_real)} · gemini {d.get('gemini')}"
        return ("FAIL" if not_real else "OK"), txt
    _check("salud", None, lambda: c.get("/api/salud"), j_salud)

    def j_n1(d: dict) -> tuple[str, str]:
        ok = d.get("ancho_mm") == 205 and d.get("llanta_pulgadas") == 16
        return ("OK" if ok else "FAIL"), f"205/55 R16 91V → {d.get('ancho_mm')}/{d.get('perfil_pct')} R{d.get('llanta_pulgadas')}"
    _check("n1 code", 1, lambda: c.post("/api/n1", json={"texto": "205/55 R16 91V DOT 1221"}), j_n1)

    def j_n2(d: dict) -> tuple[str, str]:
        size = f"{d.get('ancho_mm')}/{d.get('perfil_pct')} R{d.get('llanta_pulgadas')}"
        return ("OK" if d.get("ancho_mm") else "WARN"), f"{N2_PHOTO.name} → {size} · engine {d.get('motor_usado')}"
    _check("n2 sidewall (local)", 2, lambda: c.post("/api/n2", files=_files(("imagen", N2_PHOTO)),
                                                     data={"motor": "local"}), j_n2)

    def j_n3(d: dict) -> tuple[str, str]:
        mm = d.get("profundidad_mm") or {}
        got = {k: v for k, v in mm.items() if v is not None}
        return ("OK" if got else "WARN"), f"{got or 'no depth'} · method {d.get('metodo_usado')} · conf {d.get('confianza')}"
    _check("n3 wear indicator", 3, lambda: c.post("/api/n3", files=_files(("imagenes[]", N3_PHOTO)),
                                                   data={"posicion": "DI"}), j_n3)
    _check("n3 Face ID scan", 3, lambda: c.post("/api/n3", files=_files(("escaneo", N3_SCAN)),
                                                 data={"posicion": "DI"}), j_n3)

    def j_n4(d: dict) -> tuple[str, str]:
        st = {p: (v or {}).get("estado") for p, v in (d.get("neumaticos") or {}).items()}
        ok = st == {"DI": "cambiar", "DD": "correcto", "TI": "ilegal", "TD": "planificar"}
        return ("OK" if ok else "FAIL"), f"{st} · wording {d.get('redaccion')}"
    _check("n4 report", 4, lambda: c.post("/api/n4", json=CAR1), j_n4)

    def j_n5(d: dict) -> tuple[str, str]:
        a = d.get("analisis")
        n = len(d.get("danos") or [])
        txt = f"{N5_VIDEO.name} → {n} damages · analisis {a}{' (' + d['motivo'] + ')' if d.get('motivo') else ''}" \
              f" · engine {d.get('motor_usado')}"
        if a in (None, "completo"):
            return "OK", txt
        return "WARN", txt + " — cache bundle not imported on that server? (python -m nivel5.cache_demo import)"
    _check("n5 video (cache)", 5, lambda: c.post("/api/n5", files=_files(("video", N5_VIDEO))), j_n5)


# ------------------------------------------------------------------ headless full reception

RECEPTION_JS = r"""
const puppeteer = require('puppeteer-core'); const path = require('path')
const [,, url, browser, repo, out, runArg] = process.argv
const run = parseInt(runArg || '0', 10)   // T-144: rotates the inputs between receptions
const D = (...p) => path.join(repo, ...p)
;(async () => {
  const b = await puppeteer.launch({ executablePath: browser, headless: true })
  const p = await b.newPage(); const errors = []
  await p.emulate({ viewport: { width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true },
    userAgent: 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0 Mobile Safari/537.36' })
  // N2 local only (zero LLM calls), Catalan, N3 guide already seen
  await p.evaluateOnNewDocument(() => { localStorage.setItem('idioma', 'ca'); localStorage.setItem('rodi-guiaN3', '1'); localStorage.setItem('rodi-motorN2', 'local') })
  p.on('pageerror', e => errors.push(e.message))
  p.on('console', m => { if (m.type() === 'error') errors.push('console: ' + m.text().slice(0, 160)) })
  await p.goto(url, { waitUntil: 'networkidle0', timeout: 60000 })
  const btn = (txt) => p.evaluate(t => { const b = [...document.querySelectorAll('button')].find(b => b.innerText.trim() === t); if (b) b.click(); return !!b }, txt)
  const waitText = (s, ms) => p.waitForFunction(s => document.body.innerText.includes(s), { timeout: ms }, s)
  const principal = () => p.evaluate(() => [...document.querySelectorAll('button.rv-boton.principal')].pop().click())
  await p.type('.rv-matricula input', '1234ABC'); await principal()
  const FL = ['didac_01.jpg', 'didac_02.jpg', 'didac_03.jpg', 'didac_04.jpg', 'didac_05.jpg', 'didac_06.jpg', 'didac_07.jpg',
              'didac_08.jpg', 'didac_09.jpg', 'didac_10.jpg', 'didac_11.jpg', 'didac_12.jpg', 'didac_13.jpg', 'didac_14.jpg']
  const TW = ['F01.jpg', 'F02.jpg', 'F03.jpg', 'F05.jpg', 'F06.jpg', 'F07.jpg', 'F08.jpg', 'F10.jpg', 'F11.jpg']
  const VID = ['sergi.mp4', 'angel.mp4', 'bea.mp4', 'elisenda.mp4', 'jordi.mp4']   // all in the N5 cache bundle
  const fl = [0, 1, 2, 3].map(i => FL[(run * 4 + i) % FL.length]), tw = [0, 1, 2, 3].map(i => TW[(run * 4 + i) % TW.length])
  for (const [k, pos] of ['DI', 'DD', 'TI', 'TD'].entries()) {
    await waitText(`${pos} · ${k + 1}/4`, 30000)
    let ins = await p.$$('input[type=file][capture]')
    await ins[0].uploadFile(D('data', 'propio', 'nivel2', fl[k]))
    await p.waitForFunction(() => document.querySelectorAll('input[type=file][capture]').length >= 2, { timeout: 30000 })
    ins = await p.$$('input[type=file][capture]')
    await ins[ins.length - 1].uploadFile(D('data', 'propio', 'nivel3', 'nil', tw[k]))
    // T-151: an unreadable sidewall stops the auto-advance with a retake prompt -> "Continuar sense repetir"
    const next = k < 3 ? `${['DI', 'DD', 'TI', 'TD'][k + 1]} · ${k + 2}/4` : 'Continuar: volta de 360'
    for (let tries = 0; tries < 3; tries++) {
      await p.waitForFunction(n => document.body.innerText.includes(n) ||
        [...document.querySelectorAll('button')].some(b => b.innerText.includes('Continuar sense repetir')), { timeout: 180000 }, next)
      const skipped = await p.evaluate(() => { const b = [...document.querySelectorAll('button')].find(b => b.innerText.includes('Continuar sense repetir')); if (b) b.click(); return !!b })
      if (!skipped) break
      await new Promise(r => setTimeout(r, 300))
    }
  }
  await waitText('Continuar: volta de 360', 180000)
  await p.waitForFunction(() => !document.querySelector('[class*="procesando"]'), { timeout: 180000 }).catch(() => {})
  await principal()
  await p.waitForSelector('input[type=file][accept="video/*"]', { timeout: 30000 })
  await (await p.$('input[type=file][accept="video/*"]')).uploadFile(D('data', 'rodi', 'nivel5', VID[run % VID.length]))
  await p.waitForFunction(() => /Fitxa d/.test(document.body.innerText) || /no disponible/i.test(document.body.innerText), { timeout: 240000 }).catch(() => {})
  // T-162: the 3D tab of the damage sheet (T-157): open it, tap a pin, screenshot, back to the 2D plan
  let vista3d = 'skip: no damage sheet'
  if (/Fitxa d/.test(await p.evaluate(() => document.body.innerText))) {
    if (!(await btn('Vista 3D'))) vista3d = 'nowebgl'
    else {
      try {
        await p.waitForSelector('.rv-ficha3d canvas', { timeout: 30000 })
        await p.evaluate(() => document.querySelector('.rv-ficha3d canvas').scrollIntoView({ block: 'center' }))   // taps off-screen are lost
        await new Promise(r => setTimeout(r, 1500))
        const bb = await (await p.$('.rv-ficha3d canvas')).boundingBox()
        let hit = false
        for (let gy = 0.2; gy <= 0.85 && !hit; gy += 0.025)          // pins are ~20 px: a ~9 px grid
          for (let gx = 0.05; gx <= 0.95 && !hit; gx += 0.025) {
            await p.mouse.click(bb.x + bb.width * gx, bb.y + bb.height * gy)
            hit = !!(await p.$('.rv-ficha3d .rv-aviso'))
          }
        vista3d = hit ? 'ok' : 'nopin'
        await p.evaluate(() => document.querySelectorAll('.rv-barra').forEach(e => { e.style.visibility = 'hidden' }))
        await (await p.$('.rv-ficha3d')).screenshot({ path: path.join(out, `vista3d${run ? '_' + run : ''}.png`) })
        await p.evaluate(() => document.querySelectorAll('.rv-barra').forEach(e => { e.style.visibility = '' }))
        await btn('Pla')
        await p.waitForFunction(() => !document.querySelector('.rv-ficha3d'), { timeout: 10000 })
      } catch (e) { vista3d = 'error: ' + e.message }
    }
  }
  await principal()
  await waitText('Informe al mòbil', 60000)
  const qr = await p.waitForSelector('img[src^="data:image"], canvas', { timeout: 30000 }).then(() => true, () => false)
  await p.screenshot({ path: path.join(out, `smoke_informe${run ? '_' + run : ''}.png`), fullPage: true })
  await b.close()
  console.log(JSON.stringify({ ok: qr && errors.length === 0 && !vista3d.startsWith('error'), qr, errors, vista3d }))
})().catch(e => { console.log(JSON.stringify({ ok: false, error: e.message })); process.exit(1) })
"""

BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser", "/usr/bin/microsoft-edge",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]


def _reception_ready() -> Optional[tuple[str, str, Path]]:
    """(node, browser, script) ready to run, or None after printing why the browser check is skipped."""
    node = shutil.which("node")
    npm = shutil.which("npm") or shutil.which("npm.cmd")
    browser = next((b for b in BROWSERS if Path(b).exists()), None)
    if not (node and npm and browser):
        missing = ", ".join(n for n, v in (("node", node), ("npm", npm), ("Edge/Chrome", browser)) if not v)
        _line("reception (browser)", "SKIP", 0.0, f"skipped: no {missing}")
        return None
    SMOKE_DIR.mkdir(parents=True, exist_ok=True)
    if not (SMOKE_DIR / "node_modules" / "puppeteer-core").exists():
        r = subprocess.run([npm, "i", "--silent", "--no-audit", "--no-fund", "--prefix", str(SMOKE_DIR),
                            "puppeteer-core@23"], capture_output=True, text=True)
        if r.returncode != 0:
            _line("reception (browser)", "SKIP", 0.0, "skipped: cannot install puppeteer-core")
            return None
    script = SMOKE_DIR / "recepcion.cjs"
    script.write_text(RECEPTION_JS, encoding="utf-8")
    return node, browser, script


def _start_reception(url: str, ready: tuple[str, str, Path], run: int = 0) -> subprocess.Popen:
    node, browser, script = ready
    target = url if "?" in url else url.rstrip("/") + "/"   # e.g. http://host/?demo=1 (offline plan B)
    return subprocess.Popen([node, str(script), target, browser, str(ROOT), str(SMOKE_DIR), str(run)],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=SMOKE_DIR)


def _finish_reception(proc: subprocess.Popen) -> dict[str, Any]:
    try:
        out, err = proc.communicate(timeout=900)
    except subprocess.TimeoutExpired:
        proc.kill()
        return {"ok": False, "error": "timeout 900 s"}
    try:
        return json.loads((out.strip().splitlines() or ["{}"])[-1])
    except json.JSONDecodeError:
        return {"ok": False, "error": (err or out)[-200:]}


def reception(url: str) -> None:
    t0 = time.perf_counter()
    ready = _reception_ready()
    if ready is None:
        return
    res = _finish_reception(_start_reception(url, ready))
    secs = time.perf_counter() - t0
    if res.get("ok"):
        _line("reception (browser)", "OK", secs, f"plate → 4 wheels → review → 360° → report + QR · "
                                                 f"screenshot {SMOKE_DIR / 'smoke_informe.png'}")
    else:
        _line("reception (browser)", "FAIL", secs, res.get("error") or f"page errors {res.get('errors')} qr {res.get('qr')}")
    _line_3d(res.get("vista3d"))


def _line_3d(v: Optional[str]) -> None:
    """T-162: result of the 3D damage tab inside the same reception."""
    if v is None:
        return
    if v == "ok":
        _line("3D damage tab", "OK", 0.0, f"Vista 3D → canvas → pin tapped → damage card → back to Pla · "
                                         f"screenshot {SMOKE_DIR / 'vista3d.png'}")
    elif v == "nowebgl":
        _line("3D damage tab", "WARN", 0.0, "no WebGL in this headless browser: the app shows only the 2D plan (by design)")
    elif v == "nopin":
        _line("3D damage tab", "WARN", 0.0, "3D view loaded but no pin was hit (0 damages, or pins outside the tap grid)")
    elif v.startswith("skip"):
        _line("3D damage tab", "SKIP", 0.0, v)
    else:
        _line("3D damage tab", "FAIL", 0.0, v)


# ------------------------------------------------------------------ endurance (T-144)

def _diag(url: str) -> dict:
    try:
        return httpx.get(url.rstrip("/") + "/api/diagnostico", timeout=30).json()
    except Exception:  # noqa: BLE001 — an older server without the endpoint
        return {}


def _diag_row(label: str, secs: float, ok: str, d: dict) -> str:
    m, c, j = d.get("memoria", {}), d.get("carpetas", {}), d.get("trabajos", {})

    def f(k: str) -> str:
        return f"{c.get(k, {}).get('archivos', '?')}/{c.get(k, {}).get('mb', '?')}"
    return (f"| {label} | {ok} | {secs:.0f} s | {m.get('rss_mb', '?')} | {m.get('pico_mb', '?')} | {f('subidas')} | "
            f"{f('frames_n5')} | {f('imagenes_n3')} | {f('n3_normalizadas')} | "
            f"{j.get('total', '?')}/{j.get('pendientes', '?')} | {d.get('hilos', '?')} |")


def endurance(url: str, n_seq: int, n_par: int, settle_s: int = 30) -> int:
    """N receptions back to back, then M at once; server memory, folders and jobs after each (/api/diagnostico)."""
    ready = _reception_ready()
    if ready is None:
        return 1
    head = ("| run | ok | time | RSS MB | peak MB | uploads files/MB | N5 frames files/MB | N3 pictures files/MB | "
            "N3 normalised files/MB | jobs total/pending | threads |\n|---|---|---|---|---|---|---|---|---|---|---|")
    rows = [_diag_row("before", 0, "-", _diag(url))]
    print(rows[-1], flush=True)
    fails = 0
    for i in range(n_seq):
        t0 = time.perf_counter()
        res = _finish_reception(_start_reception(url, ready, i))
        fails += not res.get("ok")
        status = "OK" if res.get("ok") else f"FAIL {res.get('error') or res.get('errors')}"
        rows.append(_diag_row(f"seq {i + 1}", time.perf_counter() - t0, status, _diag(url)))
        print(rows[-1], flush=True)
    if n_par:
        t0 = time.perf_counter()
        procs = [_start_reception(url, ready, n_seq + k) for k in range(n_par)]
        results = [_finish_reception(pr) for pr in procs]
        fails += sum(not r.get("ok") for r in results)
        ok = " ".join("OK" if r.get("ok") else f"FAIL {r.get('error') or r.get('errors')}" for r in results)
        rows.append(_diag_row(f"{n_par} in parallel", time.perf_counter() - t0, ok, _diag(url)))
        print(rows[-1], flush=True)
    time.sleep(settle_s)
    rows.append(_diag_row(f"settled (+{settle_s} s)", 0, "-", _diag(url)))
    print("\n" + head + "\n" + "\n".join(rows))
    print(f"\nENDURANCE: {'FAIL' if fails else 'OK'} · {n_seq} sequential + {n_par} parallel receptions, {fails} failed")
    return 1 if fails else 0


def import_cache_bundle() -> None:
    t0 = time.perf_counter()
    try:
        r = subprocess.run([sys.executable, "-m", "nivel5.cache_demo", "import"], cwd=ROOT, capture_output=True,
                           text=True, timeout=300)
        last = (r.stdout.strip().splitlines() or [""])[-1][:120]
        _line("n5 cache bundle", "OK" if r.returncode == 0 else "WARN", time.perf_counter() - t0, last or "imported")
    except Exception as e:  # noqa: BLE001
        _line("n5 cache bundle", "WARN", time.perf_counter() - t0, f"{type(e).__name__}: {e}")


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):  # Windows cp1252 consoles (T-106)
        if hasattr(s, "reconfigure"):
            try:
                s.reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass
    ap = argparse.ArgumentParser(prog="python -m eval.smoke", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", default="http://localhost:8000")
    ap.add_argument("--no-browser", action="store_true", help="API checks only")
    ap.add_argument("--endurance", type=int, default=0, metavar="N",
                    help="T-144: N full receptions back to back (+ --parallel M); server RAM/folders/jobs after each")
    ap.add_argument("--parallel", type=int, default=2, metavar="M", help="receptions at once after --endurance")
    ap.add_argument("--solo-recepcion", action="store_true",
                    help="only the browser reception (+3D tab); e.g. --url http://localhost:8061/?demo=1 on a static app")
    args = ap.parse_args(argv)
    if args.solo_recepcion:
        print(f"Rodi Vision smoke test (reception only) → {args.url}")
        reception(args.url)
        fails = [r for r in RESULTS if r[1] == "FAIL"]
        print(f"\nVERDICT: {'FAIL' if fails else 'WARN' if any(r[1] == 'WARN' for r in RESULTS) else 'OK'}")
        return 1 if fails else 0
    if args.endurance:
        if _is_local(args.url):
            import_cache_bundle()
        return endurance(args.url, args.endurance, args.parallel)
    print(f"Rodi Vision smoke test → {args.url}")
    t0 = time.perf_counter()
    if _is_local(args.url):
        import_cache_bundle()
    api_checks(args.url)
    if args.no_browser:
        _line("reception (browser)", "SKIP", 0.0, "skipped: --no-browser")
    else:
        reception(args.url)
    fails = [r for r in RESULTS if r[1] == "FAIL"]
    warns = [r for r in RESULTS if r[1] == "WARN"]
    verdict = "FAIL" if fails else "WARN" if warns else "OK"
    print(f"\nVERDICT: {verdict} · {len(RESULTS) - len(fails) - len(warns)} ok, {len(warns)} warn, {len(fails)} fail "
          f"· {time.perf_counter() - t0:.0f} s")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())

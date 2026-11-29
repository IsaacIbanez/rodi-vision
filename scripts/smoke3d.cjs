// T-178: headless smoke of the app's 3D tab (Level 5) on a throttled phone profile.
//
//   node scripts/smoke3d.cjs            (needs: npm i puppeteer-core in data/cache/smoke, Edge or Chrome installed)
//
// Writes a temporary harness (app/prueba3d.html + app/src/prueba3d.tsx) that mounts <Ficha3D> with the damage list of
// each car in app/public/reconstruccion/indice.json, starts `vite` on port 5199, and for jordi/sergi/elisenda and each
// view (Model net, Reconstrucció real, Model genèric) reports: console errors, load time to "loaded", bytes fetched,
// number of pins. Then it checks the fallback (malla.glb answered 404 → generic body, no crash). Screenshots go to
// data/cache/smoke/smoke3d_*.png. The harness files are deleted at the end.
const fs = require('fs'), path = require('path'), { spawn } = require('child_process')
const ROOT = path.resolve(__dirname, '..'), APP = path.join(ROOT, 'app'), OUT = path.join(ROOT, 'data/cache/smoke')
const puppeteer = require(path.join(OUT, 'node_modules/puppeteer-core'))
const EDGE = process.env.EDGE || ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Google/Chrome/Application/chrome.exe', '/usr/bin/google-chrome'].find(f => fs.existsSync(f))
const PORT = 5199, URL = `http://localhost:${PORT}/prueba3d.html`

const HTML = '<!doctype html><html><body style="margin:0;width:390px"><div id="r"></div><script type="module" src="/src/prueba3d.tsx"></script></body></html>\n'
const TSX = `import { createRoot } from 'react-dom/client'
import Ficha3D from './ficha3d'
const v = new URLSearchParams(location.search).get('v') ?? 'jordi'
fetch('/reconstruccion/indice.json').then(r => r.json()).then(async (l: { clave: string; firma: string[]; proyeccion?: string; matricula?: string }[]) => {
  const e = l.find(x => x.clave === v)!
  // real severity / description from n3's projection when present (pin colours as in the report)
  const proy = e.proyeccion ? await fetch('/reconstruccion/' + e.proyeccion).then(r => r.json()).catch(() => null) : null
  const info = (pieza: string, t: number) => proy?.danos?.find((d: { pieza: string; t: number }) => d.pieza === pieza && Math.round(d.t) === t)
  const danos = e.firma.map((f, i) => { const [pieza, s] = f.split('@'); const d = info(pieza, +s)
    return { id: i + 1, pieza, timestamp_s: +s, gravedad: d?.gravedad ?? 'media', descripcion: d?.descripcion ?? pieza } })
  // T-193: a car with no damage is matched by its plate (as the app passes the plate read from the video)
  createRoot(document.getElementById('r')!).render(<Ficha3D danos={danos as never} matricula={danos.length ? undefined : e.matricula} />)
})
`
const harness = [[path.join(APP, 'prueba3d.html'), HTML], [path.join(APP, 'src/prueba3d.tsx'), TSX]]
const sleep = ms => new Promise(r => setTimeout(r, ms))

async function vista(browser, video, boton, bloquear) {
  const p = await browser.newPage(); await p.setViewport({ width: 390, height: 360, deviceScaleFactor: 2 })
  const cdp = await p.target().createCDPSession()
  await cdp.send('Network.enable')
  await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: 1.6e6 / 8 * 10, uploadThroughput: 750e3 / 8 })   // ~16 Mbit/s 4G
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 })
  const errores = [], bytes = {}
  p.on('pageerror', e => errores.push(String(e)))
  p.on('console', m => { if (m.type() === 'error' && !/ReadPixels|favicon|404/.test(m.text())) errores.push(m.text()) })
  if (bloquear) { await p.setRequestInterception(true); p.on('request', r => (r.url().includes(bloquear) ? r.respond({ status: 404, body: '' }) : r.continue())) }
  cdp.on('Network.loadingFinished', e => { bytes[e.requestId] = e.encodedDataLength })
  const t0 = Date.now()
  await p.goto(`${URL}?v=${video}`, { waitUntil: 'networkidle0', timeout: 120000 })
  if (boton) {
    for (const h of await p.$$('button')) if ((await h.evaluate(x => x.textContent)) === boton) await h.click()
    await p.waitForNetworkIdle({ idleTime: 800, timeout: 120000 })
  }
  await p.waitForFunction(() => !/Carregant|Cargando/.test(document.body.innerText), { timeout: 120000 })
  const ms = Date.now() - t0
  await sleep(800)
  const texto = await p.$eval('.rv-ayuda', e => e.textContent)
  const nombre = `smoke3d_${video}_${(boton || 'inicio').replace(/\W+/g, '_')}${bloquear ? '_fallback' : ''}`
  await p.screenshot({ path: path.join(OUT, nombre + '.png') })
  await p.close()
  const kb = Math.round(Object.values(bytes).reduce((a, b) => a + b, 0) / 1024)
  return { video, vista: boton || 'inicio', fallback: !!bloquear, ms, kb, errores: errores.length, nota: texto.split('·')[1]?.trim().slice(0, 50), primerError: errores[0] }
}

;(async () => {
  for (const [f, c] of harness) fs.writeFileSync(f, c)
  const vite = spawn(process.platform === 'win32' ? 'npx.cmd' : 'npx', ['vite', '--port', String(PORT), '--strictPort'], { cwd: APP, shell: true })
  let fallos = 0
  try {
    for (let i = 0; i < 60; i++) { try { if ((await fetch(URL)).ok) break } catch { } await sleep(500) }
    const browser = await puppeteer.launch({ executablePath: EDGE, headless: true, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] })
    const filas = []
    for (const v of ['jordi', 'sergi', 'elisenda']) {
      filas.push(await vista(browser, v, null))                 // default view = similar car, dotted (T-183)
      filas.push(await vista(browser, v, 'Reconstrucció real'))
      filas.push(await vista(browser, v, 'Model genèric'))
    }
    for (const v of ['bea', 'angel']) filas.push(await vista(browser, v, null))   // no damage → clean car by plate (T-193)
    filas.push(await vista(browser, 'sergi', null, 'malla.glb'))  // missing asset → generic body
    await browser.close()
    console.table(filas)
    fallos = filas.filter(f => f.errores && !f.fallback).length
    const fb = filas.find(f => f.fallback)
    if (!/genèric/.test(fb.nota || '')) { console.log('FALLBACK FAILED:', fb.nota); fallos++ }
  } finally {
    for (const [f] of harness) fs.rmSync(f, { force: true })
    if (process.platform === 'win32') spawn('taskkill', ['/PID', String(vite.pid), '/T', '/F']); else vite.kill()
  }
  console.log(fallos ? `SMOKE3D: ${fallos} problem(s)` : 'SMOKE3D: OK')
  process.exitCode = fallos ? 1 : 0
})().catch(e => { console.error(e); for (const [f] of harness) fs.rmSync(f, { force: true }); process.exit(1) })

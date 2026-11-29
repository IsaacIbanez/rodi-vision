# tof-ios — raw TrueDepth capture on an iPhone (role `tof`, D-034)

The scanning phone (Galaxy S25 Ultra) has **no depth camera**; an iPhone with Face ID has one: the front **TrueDepth**
camera (structured light, 640×480, made for 25-50 cm). This one-screen app records N raw depth frames (filtering
**off**) + the camera calibration, exactly like `tof-android` does for Android ToF cameras.

## Build without a Mac
`.github/workflows/tof-ios.yml` builds an **unsigned** `RodiDepth.ipa` on a GitHub macOS runner whenever `tof-ios/`
changes (or by hand: `gh workflow run tof-ios`). Download it with `gh run download -n RodiDepth-ipa`.

## Install from Windows (free Apple ID, valid 7 days)
1. Install **iTunes** (Apple's web installer, not the Store one) and **Sideloadly** on the laptop.
2. Plug the iPhone by USB, "Trust this computer". Drag `RodiDepth.ipa` into Sideloadly, type the Apple ID, Start.
3. On the iPhone: Settings → General → VPN & Device Management → trust the developer; Settings → Privacy & Security →
   **Developer Mode** → on (reboots).

## One build = one install candidate (D-048)
Only a few installs are left, so nothing is tried on the phone. A build may be installed only when BOTH jobs of
`.github/workflows/tof-ios.yml` are green:
- `build`: the unsigned IPA (artifact `RodiDepth-ipa`);
- `checks`: (1) `Tests/main.swift`, a command-line program that runs the link parser and the capture gate — the
  same `Config.swift` / `Gating.swift` the app compiles — on synthetic frames and on the recorded scans of
  `data/propio/nivel3/tof/` (`Tests/fixtures.py` turns them into raw frames); (2) the app in the iOS Simulator with
  a recorded depth frame as its camera (`-mock <state>`), one screenshot per screen (artifact `RodiDepth-screens`,
  copies in `docs/img/rodidepth_*.png`), and the in-app round trip against a stand-in server (below).

## The integrated app (D-050, T-209): reception flow + scan in one app
Since version 4 the app is a shell (`Sources/Shell.swift`): the Rodi Vision reception — the web app, served by the
demo server — runs inside it in a web view, and its **"Escaneig 3D"** button opens the native guided scan in the
same app. The `rodidepth://capturar` link the page navigates to is intercepted, the scan is shown over the page,
uploads to the drop box of the link, says "Enviat" and closes by itself: the same page is there, still polling for
the answer. No Safari, no app switching. The ✕ at the top right leaves the scan at any moment.
- **Server address** (the tunnel changes on every restart, so it is never compiled in): asked on the first start;
  **shake the phone** to change it; shown again by itself, with the reason, when the page cannot be opened; or
  open `rodidepth://servidor?url=https%3A%2F%2F<host>` from anywhere. A bare `abc.trycloudflare.com` gets `https`,
  a LAN address or a port (`192.168.1.20:8000`) gets `http`.
- **Fallback:** `rodidepth://capturar…` links opened from Safari still work exactly as before (the scan ends on the
  "Enviat — toca ◀ Safari" screen). **Manual capture** is a button of the server panel.
- The camera session of the scan only runs while the scan is on screen, so the page can use the camera (photos,
  the 360 video recorder) the rest of the time; the page is not asked for the camera permission a second time.
- Checked in CI without a phone: `Tests/mock_server.py` stands in for the server; the simulator app loads its
  page in the web view, the page opens the scan link, the scan runs on the mock depth source, and the job passes
  only if the server received a well-formed file (18 frames, 3 views, tags, config) and the page got it back
  (`docs/img/rodidepth_8_inapp_scan_ca.png`, `rodidepth_9_back_in_reception_ca.png`). NOT checked: the real web
  app inside the web view on a real phone (camera inputs, the video recorder).

## Tuning without reinstalling: everything comes from the link
`rodidepth://capturar?rueda=DI&subir=<server>/api/escaneo/<token>[&name=value…]` — the compiled values are only
defaults (`Sources/Config.swift`); the web app adds the overrides (`app/src/api.ts`: `RODIDEPTH_AJUSTES`, or
`localStorage.rodidepth = "vistas=4&paso=2.5"` on one phone). Values are clamped; junk keeps the default.

| name | default | meaning |
|---|---|---|
| `modo` | `guiado` | `guiado` (multi-view) or `simple` (one burst) |
| `idioma` | phone | `ca`, `es`, `en` |
| `min`, `max` | 165, 230 | distance window, mm |
| `valido` | 45 | minimum share of the depth map with depth, % |
| `paso` | 3 | a view is new when the tread is tilted this many degrees away from every view taken |
| `abanico` | 12 | views further than this from the first one are not taken |
| `frontal` | 20 | maximum tilt of the tread against the phone, degrees |
| `quieto` | 1.5 | steadiness limit (1 = 0.4° or 1.5 mm of change per frame; recorded good scans stay under 1.3, the one that moved is at 3.7-5) |
| `vistas` | 5 | views of a guided scan |
| `fotogramas` | 6 | depth frames per view (the server uses 4) |
| `rafaga` | 60 | frames of a single burst |
| `cuenta` | 3 | seconds between the link (or the tap) and the start |
| `espera` | 10 | seconds without a good view before a guided scan falls back to a single burst |
| `pausa` | 6 | seconds without a new view before a guided scan ends |
| `total` | 30 | longest guided scan, seconds |
| `foto` | 1 | also save one colour frame per view |
| `volver` | — | URL opened by a "back to the reception" button on the "sent" screen (none: the "◀ Safari" hint; iOS gives an app no way to return to the app that opened it) |

## Use (the screen faces AWAY from you: the camera is on the screen side)
Opened from the web app (the **"Escaneig 3D"** button of each wheel) the app starts by itself, in the web app's
look and language:
1. Hold the phone with the screen towards the tread, **17-23 cm** away, roughly frontal. A short tick every half
   second = not well placed (too close / too far / not facing the tread / moving).
2. **Beep + tap of the haptic engine = one view taken** (6 frames, 0.25 s) and one more segment filled on screen.
   **Tilt the phone a little or slide it 2 cm round the tyre** and hold it for a moment: the next beep comes when
   the view is steady and at least 3° different from the ones already taken.
3. It ends by itself — longer sound + vibration — at **5 views**, or 6 s after the last view if no new one comes.
   If the phone was never well placed for 10 s it falls back to a plain single burst.
4. The scan is POSTed (field `escaneo`, plus `posicion`); the screen says **"Enviat"**: go back to Safari (◀ top
   left), the result is already there — the web app polls `GET /api/escaneo/<token>`. "No s'ha pogut enviar" keeps
   the file and offers to send it again or to share it.

Opened by hand (no link) it is the manual capture tool: file label, note, **Guiat | Una ràfega**, **Escanejar**,
**Compartir l'últim fitxer** → `<label>_td_<time>.json.zz` → `data/propio/nivel3/tof/`. Tapping the figures line
(`176 mm · 90 % · 25 fps`) shows the technical log.

Why several views: the speckle of ONE view does not average out over its frames (one groove varies ±0.3 mm from
one placement of the phone to the next). `nivel3.profundidad_xr.medir_truedepth` measures each view on its own,
matches the grooves across views and averages the views that agree; the answer carries `vistas` and
`vistas_dispersion_mm`.

## File format
Raw-DEFLATE-compressed JSON (`.json.zz`), same shape as the other capture tools; read by
`nivel3.profundidad_xr.load_captures`:
`mapa = {t, ancho: 640, alto: 480, raw_to_m: 0.0001, formato: "luminance-alpha" (uint16 LE, 0.1 mm units, 0 = no
depth), rafaga: true, datos_b64}`; `camara = {intrinsics: [fx, fy, cx, cy, 0], pre_correction_array: [0, 0, W, H],
pixel_size_mm, accuracy, quality, filtered, native_type, device}`.
Since `rodidepth/3` (optional extras, ignored by older readers): `config` (the link values used for this capture),
`vistas[k].gravedad` (gravity in device axes when the view started), `fotos = [{vista, jpeg_b64}]` (one colour
frame per view, sensor orientation, 640x480), `camara.machine` (hardware id, e.g. `iPhone14,7`). Depth is still
raw: filtering off, the largest Float32 depth format, no cropping — everything else is improvable on the server.

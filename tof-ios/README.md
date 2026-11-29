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

## Use (the screen faces AWAY from you: the camera is on the screen side)
1. Hold or rest the phone with the screen towards the tread, centred on it, **17-23 cm** away (the tyre captures
   that measured well were taken at 172-210 mm; TrueDepth still returns 80-90 % valid depth there). The live line
   turns green and says `distance OK` when it is right.
2. Type label + note, tap **CAPTURE**. After 3 s the app **waits until the tread is at 17-23 cm** — a short tick
   every half second means "not yet: too close, too far or not on the tread" — then beeps, records 60 frames (2 s),
   beeps and vibrates. If the distance is never right it starts anyway after 6 s (T-182).
3. **Share last file** → send `<label>_td_<time>.json.zz` to the laptop → `data/propio/nivel3/tof/`.

## Opened from the Rodi Vision web app (no file sharing needed)
In the web app (N3 / each wheel of the reception) the **"Escaneig 3D (Face ID)"** button opens this app with
`rodidepth://capturar?rueda=DI&subir=<server>/api/escaneo/<token>`. The app fills the wheel, starts the capture
after the usual 3 s countdown, POSTs the `.json.zz` to that address (field `escaneo`, plus `posicion`) and shows
**"Enviat ✓"**; go back to Safari (◀ top left) and the result is already on screen — the web app polls
`GET /api/escaneo/<token>`. Needs the IPA built after this change (URL scheme `rodidepth` in `project.yml`); with an
older IPA the button does nothing and the small "o tria un fitxer d'escaneig" link is the fallback.

## File format
Raw-DEFLATE-compressed JSON (`.json.zz`), same shape as the other capture tools; read by
`nivel3.profundidad_xr.load_captures`:
`mapa = {t, ancho: 640, alto: 480, raw_to_m: 0.0001, formato: "luminance-alpha" (uint16 LE, 0.1 mm units, 0 = no
depth), rafaga: true, datos_b64}`; `camara = {intrinsics: [fx, fy, cx, cy, 0], pre_correction_array: [0, 0, W, H],
pixel_size_mm, accuracy, quality, filtered, native_type, device}`.

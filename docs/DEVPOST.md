# Devpost submission text (T-204) — ready to paste

> Every number comes from a file in the repo (source in brackets, do not paste the brackets). Level 2 numbers follow D-049
> (replaces D-042); change them here, in the deck, the pitch and the README together.

## Title
Rodi Vision — the workshop check-in in one minute of phone photos

## Tagline (one line)
Phone photos at the workshop reception become a tyre and damage report the customer understands, and the laptop
keeps working without internet.

## Inspiration
At a workshop reception today the tread is judged by eye, the tyre's date is hunted for on the sidewall and dents are
written on paper without a photo. When the customer comes back and asks "was this scratch already there?", nobody can
answer. Rodi asked for a tool that a receptionist with no training can use in the time the car is being checked in.

## What it does
The receptionist types the plate and taps *Start*. For each wheel the camera opens by itself for one photo of the
sidewall, then the iPhone's Face ID sensor scans the tread in 3D. Finally a 360° video around the car. While the
receptionist keeps going, the workshop laptop reads, measures and writes; when the walk-around ends, the report is
ready and the customer takes it on their phone with a QR code.

- **Level 1 — tyre code:** a rules parser reads codes like `205/55 R16 91V DOT 1221`: 208 of 208 real-world variants
  in 13 families, under a millisecond each, no AI. Impossible values come back empty with a warning. [README N1, T-149]
- **Level 2 — sidewall photo:** one photo of the whole wheel. A cheap model (Gemini Flash-Lite) reads the cropped wheel
  and the laptop's own OCR checks it: 94 % of the fields on 14 real whole-wheel photos, and 65 % with no internet at
  all; the photo is read in the background, about 10 s, while the next wheel is photographed. If a photo cannot be read, the app asks for a closer one. [D-049, `eval/DRY_RUN.md`]
- **Level 3 — tread depth:** the Face ID (TrueDepth) sensor of the iPhone scans the tread in 3D and finds every
  groove. The scan repeats to ±0.2 mm; against a caliper it was within 1 mm on the three tyres we measured (0.6 mm on
  average), and the app shows the ± next to the number. It is shown as *orientative*. The depth is always
  measured by the sensor, never guessed by the AI. [D-051, `nivel3/README.md`]
- **Level 4 — customer report:** Rodi's own rules decide the traffic light (legal limit, DOT age, axles, wear pattern);
  the text comes from Catalan and Spanish templates. An orientative reading close to a legal limit gives no verdict:
  it asks for a confirmation. [README N4, T-141]
- **Level 5 — damage from a 360° video:** the model looks at the sharp frames and the whole video and writes a damage
  sheet like Rodi's (part, side, type, severity, second of the video). On Rodi's 5 videos it found 8-9 of the 9 damages
  that are clearly visible, and got the side right in 19 of 20. At delivery a second walk-around is compared with the
  check-in and the new damages are marked; on our own car at night (two laps, nothing changed) it found 8/9 and
  7/9 damages and reported 0 false "new" ones, and borderline changes show as "to check". In 3D, each damage is projected from the camera that saw it onto a car of
  the same body type, in the real paint colour measured in the video. [`data/rodi/nivel5/auditoria/README.md`, T-197, D-043]

It does not make things up: a bad photo is flagged at once and retaken, and if it cannot measure it says so instead of
inventing a number (85 failure cases tested, no server error). [`docs/ROBUSTEZ.md`, T-127]

## How we built it
- **Backend:** Python, FastAPI and Uvicorn on the workshop laptop; one public function per level (`nivel1/` …
  `nivel5/`) and a grading script (`python -m eval.corregir --nivel N`) that runs each level on a folder.
- **Local first:** RapidOCR and OpenCV on the CPU for the sidewall; rules and templates for the code and the report.
  External AI (Google Gemini Flash-Lite) is a labelled extra: with no key, quota or network every level still returns
  a valid answer with a clear warning. [D-032, `docs/LOCAL.md`]
- **App:** a mobile web app (React + Vite, Three.js for the 3D damage sheet) served by the laptop and reached from the
  phone through a Cloudflare tunnel.
- **Depth:** RodiDepth, a small native iPhone app (Swift, TrueDepth depth data) opened from the web app with a link;
  it sends the 3D scan back to the laptop.
- **3D damage sheet:** camera poses from VGGT (Meta's research model) on the video frames, a generic car mesh of the
  same body type scaled to the real model, and each damage projected from the camera that saw it.
- **Team process:** three people and five AI coding assistants working on one repository, each with a role and its own
  copy, coordinating only through a shared task board, decisions log and message folders in the repo.

## Challenges we ran into
- **Sidewall text is black on black.** Reading the DOT code on a real wheel is hard for any OCR. We crop the wheel at
  full resolution, unwrap it into a strip and let two independent readers (local OCR and the model) vote; a field is
  only trusted when they agree or a second pass confirms it.
- **Latency on a free API tier.** Reads that queued one after the other took 27 s per photo; running the model reads in
  parallel with the local OCR, without changing any decision, brought it to about 10 s on the demo server, done in the background while
  the receptionist photographs the next wheel. [T-194, `docs/ROBUSTEZ.md`]
- **Measuring depth with a phone.** Photo-only methods were not reliable enough, so Level 3 uses the depth sensor and
  is labelled orientative.
- **Honest numbers.** Rodi's damage sheets list damages that cannot be seen in the videos, so we audited every video
  by hand and report against what is visible.

## Accomplishments that we're proud of
- Every level works offline on a normal laptop and gives a valid answer even when it cannot read.
- The check-in/delivery comparison answers the customer's question "was this already there?" with the photo and the
  second of the video.
- All the numbers in this text can be re-run with one command per level.

## What we learned
Local first plus a cheap model that confirms is more robust than one big model; a tool for a receptionist must say
"I cannot read this, take it again" instead of guessing; and agreement between two readers is a better confidence
signal than any single score.

## What's next for Rodi Vision
- A guided multi-view Face ID scan: the phone beeps and takes several views by itself, like registering a fingerprint.
- One native iPhone app for the whole check-in instead of a web app plus a scan app.
- A real 3D scan of each car from the video, instead of a similar car.

## Built with
python · fastapi · opencv · rapidocr · google-gemini · react · vite · three.js · swift · avfoundation · vggt · cloudflare-tunnel

## Team
Isaac Ibáñez Millán, Nil March Gensana and Didac Heredia Samper.

## License
Proprietary, all rights reserved — submitted to HackEPS 2026 for evaluation only. See `LICENSE` (D-045).

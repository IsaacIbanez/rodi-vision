# Level 3 — rehearsal and demo script (D-013, D-029/D-030/D-031)

> Owner: `n3data`. Rodi judges Level 3 **live with their tyres**: that it works, that we explain it well,
> originality and UX for the **mechanic at reception**. Method: **ToF depth scan** (main) and the
> **wear-indicator photo** (fallback). No coins (D-030). Say "ToF depth sensor", not "LiDAR" (D-031).
> See `docs/DEMO.md` (general script) and `PROTOCOLO.md` (how each capture is done).

## A. Rehearsal (≈ 20 min, with the ToF phone — before 01:00 or from 07:00, D-029)
1. Pick **3 tyres** with different wear: new (~7-8 mm), medium (~4 mm) and **worn (~2 mm, near 1.6 = red)**.
2. Per tyre: **ToF scan** in the app (PROTOCOLO § 1a), then the **wear-indicator photo** (§ 1b).
3. Write down per tyre: app mm (interior / centre / exterior), traffic light, TWI result, **seconds per
   tyre**, and any failure (no depth session, noisy map, reflections, stand lights).
4. Repeat the worst tyre changing **one thing** (distance, angle, light) to know what to tell the mechanic.
5. Save everything as in PROTOCOLO § 2 and tell `n3` (calibration) and `app` (texts).

**Go criterion for the demo:** on the 3 tyres, correct traffic light and ≤ 1 mm error per groove (vs gauge
or TWI), in < 45 s per tyre. If ToF fails: the demo shows the TWI photo method on the worn tyre.

## B. Level 3 in the demo (≈ 60 s)
1. **Problem** (10 s): "The mechanic eyeballs the tread or doesn't measure it; the customer never sees it."
2. **Live** (30 s): on the worn tyre, "Escanear con el sensor ToF" → phone a hand span above the tread,
   still → interior · centre · exterior in mm + traffic light, in seconds.
3. **How** (10 s): "The phone's ToF depth sensor gives a 3D map of the tread; we read the three grooves
   on the laptop, no internet. If the phone has no ToF, one side photo of the wear indicator (1.6 mm)
   gives the depth by proportion."
4. **Credibility** (10 s): show the TWI on the same tyre ("the rubber is almost flush with the indicator =
   ~1.6 mm") and our measured error ("mean error X mm on N real tyres", from the tonight dataset).

## C. Likely questions
- *Is it LiDAR?* → ToF depth sensor; Rodi values it the same (D-031). Works in the browser, no app install.
- *And phones without ToF?* → wear-indicator photo; it is local and needs no accessory.
- *Bad photo / no depth?* → quality checks: "repeat" with the reason, never a made-up number.
- *Uneven wear?* → three grooves: interior ≠ exterior = alignment; centre ≠ edges = pressure.
- *Does it replace the gauge?* → no: quick diagnosis at reception; the mechanic confirms in the workshop.

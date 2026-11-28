# Level 5 demo cache bundle (T-128)

Cached Gemini answers (`llm/*.txt`, 79) + the sampled frames they were computed on (`frames/<video id>/*.jpg`) for
Rodi's 5 videos, exported from Nil's machine with **no new LLM calls**. With it, `/api/n5` answers these videos in
~10 s with **no key and no quota**, with the same damages as the audit (angel 0, bea 0, elisenda 8, jordi 16, sergi 4).

On the demo laptop (fresh clone, after `pip install -r requirements.txt`):

    py -3 -m nivel5.cache_demo import    # copies into data/cache/ (never overwrites)
    py -3 -m nivel5.cache_demo check     # "ALL OK" or "STALE" per video (dry run, no model calls)

`manifest.json`: commit of `nivel5/api.py` / `core/llm.py` at export, model, OpenCV version, and per video the
fingerprints and frame hashes. If `nivel5/api.py` changes its prompt, batches or sampling after the export,
`check` reports STALE → re-export on a machine with the answers (`py -3 -m nivel5.cache_demo export`).
Frames are in the bundle because their JPEG bytes are part of each fingerprint (another OpenCV build may encode
them differently). Only the reflection check uses per-damage frames that are re-extracted on every run: on a
different OpenCV build those checks may miss and the damage is then kept (never an error).

"""TTS QA: energy envelope (50 ms bins, 0-9 scale) of the first 0.6 s and the last 1.2 s of every paragraph. A voiced
burst after a silent gap at the very end (or start) of a paragraph = a stray sound (TTS sometimes appends one when
next_text is passed). The aligner does not report it and whisper QA does not catch it: read these lines.

    $PY tools/audio_edges.py [project_dir]      (default $VKIT_PROJECT)
Healthy end: digits fall to 0 and stay there (…7543100000000). Suspicious: …754310000000003640 (a burst after silence).
"""
import glob, json, os, sys, wave

import numpy as np

P = sys.argv[1] if len(sys.argv) > 1 else os.environ["VKIT_PROJECT"]
for f in sorted(glob.glob(P + "/audio/timings/*.json")):
    T = json.load(open(f)); w = wave.open(f"{P}/audio/scenes/{T['scene']}.wav"); sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float)
    env = lambda a, b: "".join(str(min(9, int(np.sqrt(np.mean(x[int(t * sr):int((t + .05) * sr)] ** 2)) / 350)))
                               for t in np.arange(a, b, .05))
    for p in T["paragraphs"]:
        print(f"{T['scene']:9s} {p['start']:6.2f} start {env(p['start'], p['start'] + .6)} end {env(p['end'] - 1.2, p['end'])}  …{p['text'][-22:]}")

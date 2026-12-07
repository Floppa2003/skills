"""Compare whisper transcripts (audio/qa/<scene>.json, from tools/transcribe.py) with the narration: print word-level
mismatches per paragraph. Catches mispronounced acronyms, skipped/garbled words, wrong stress on terms.

    python tools/qa.py [scene_id ...]          (no args = every scene that has a transcript)
Three lists per scene: real mismatches (read these), "numbers, check by ear" (whisper writes spoken numbers as digits:
listen that the number is said right), "invented in pauses" (whisper words where the TTS alignment has silence; ignored).
Whisper also drops / invents short words at paragraph edges: don't trust the ratio blindly.
Before re-voicing, check the TTS alignment (word durations in audio/timings/<scene>.json) of the suspicious span.
Fix = add a spoken spelling to config.toml [tts] say, or rephrase; then rerun tts.py (only changed paragraphs re-voice).
"""
import difflib, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tts import QA, TIMINGS, scenes, spoken


def norm(s):
    return re.sub(r"[^\w\s]", " ", s.lower().replace("ё", "е").replace("-", " ")).split()


for sid, paras in scenes().items():
    if sys.argv[1:] and sid not in sys.argv[1:] or not (QA / f"{sid}.json").exists():
        continue
    T, W = json.load(open(TIMINGS / f"{sid}.json")), [w for s in json.load(open(QA / f"{sid}.json"))["segments"] for w in s["words"]]
    talk = [(w["start"] - 0.1, w["end"] + 0.1) for w in T["words"]]                # TTS speech
    mid = lambda w: (w["start"] + w["end"]) / 2
    pause = [w for w in W if not any(a < w["end"] and w["start"] < b for a, b in talk)]   # no overlap with any TTS word
    W = [w for w in W if w not in pause]
    print(f"--- {sid}")
    for (text, _), p in zip(paras, T["paragraphs"]):
        ref = norm(spoken(text)[0])
        hyp = norm(" ".join(w["word"] for w in W if p["start"] - 0.3 <= mid(w) <= p["end"] + 0.1))
        sm = difflib.SequenceMatcher(None, ref, hyp, autojunk=False)
        bad = [(" ".join(ref[i1:i2]), " ".join(hyp[j1:j2])) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal"]
        num = [(a, b) for a, b in bad if re.search(r"\d", b)]                    # spoken number written as digits
        bad = [x for x in bad if x not in num]
        if bad:
            print(f"  [{p['start']:7.1f}] ratio {sm.ratio():.2f}: " + " | ".join(f"«{a}» -> «{b}»" for a, b in bad))
        if num:
            print(f"  [{p['start']:7.1f}] numbers, check by ear: " + " | ".join(f"«{a}» -> «{b}»" for a, b in num))
    if pause:
        print("  invented in pauses (ignored above): " + " | ".join(f"{w['start']:.1f} s «{w['word']}»" for w in pause))

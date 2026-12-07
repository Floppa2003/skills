"""Narration -> TTS audio + timings for Manim sync. Backends ([tts] backend in config.toml, or --backend; prompts/tts.md):
    elevenlabs   official ElevenLabs API, character timestamps from /with-timestamps. Production.
    openrouter   ElevenLabs models via OpenRouter /api/v1/audio/speech: 21 premade voices, no timestamps (aligned here).
    free         piper (local, no key, mediocre voice): tests and the repo example. Needs $TTS_PY (see prompts/tts.md).
openrouter / free audio is aligned by tools/tts_align.py (CTC forced alignment of the known text, ~0.04 s median).

script/narration.md format:
    ## [scene_id] Title            <- scene header (Title becomes the chapter name in the MP4)
    paragraph text with [[mark]] markers and optional [[pause:0.8]] (seconds of silence after the paragraph)
    <blank line> separates paragraphs
    lines starting with '>' or '<!--' are comments (visual directions, data paths; not spoken)

For every paragraph: TTS, cached by hash of text + backend voice / settings in ONE cache shared by all projects and build
dirs ($OAV_TTS_CACHE, else $OAV_HEAVY/tts_cache; vkit/config.py): a rerun or a new build dir is free, editing one
paragraph re-voices only it. Paragraphs found in an old per-project audio/cache are copied into it. For every scene: paragraphs concatenated with pauses ->
    audio/scenes/<scene>.wav
    audio/timings/<scene>.json = {"duration", "marks": {name: t}, "paragraphs": [{"start","end","text"}],
                                  "words": [{"w","start","end"}]}
Scenes get `lead` s of silence before the first word (chapter card) unless listed in no_lead, and `tail` s after.
Freshly voiced paragraphs are checked for a stray sound at their edges (a short burst after silence): a WARNING names
the paragraph and its cache hash; re-voice it with --redo <hash> (optionally --no-context).

    python tools/tts.py [scene_id ...] [--backend B] [--dry | --estimate] [--no-context] [--redo HASH ...]
    --dry         characters (total, not yet cached), cost per backend, and the FILM LENGTH with the production voice
                  ([tts] rate = its measured chars/s, table in prompts/tts.md) and the free voice (measured if voiced)
    --estimate    no API calls: timings from the backend's chars/s ([tts] rate, [tts.free] rate), silent WAV
    --no-context  elevenlabs: do not send previous_text / next_text (context is not hashed: affects fresh paragraphs only)
    --redo HASH   ignore the cache for these paragraph hashes (from a WARNING line) and voice them again
"""
import argparse, base64, hashlib, json, os, re, shutil, subprocess, sys, urllib.error, urllib.request, wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from vkit.config import AUDIO, CACHE, CFG, FFMPEG, LANG, NARRATION, QA, REPO, SCENE_AUDIO, TIMINGS, elevenlabs_key, openrouter_key

C = CFG["tts"]
VOICE, MODEL = C.get("voice"), C.get("model")                    # ElevenLabs settings live at the top of [tts]
SETTINGS = {k: C.get(k) for k in ("stability", "similarity_boost", "style", "use_speaker_boost", "speed")}
PAUSE, LEAD, TAIL = C["pause"], C["lead"], C["tail"]
RATE = dict(elevenlabs=C["rate"], openrouter=C.get("openrouter", {}).get("rate", C["rate"]), free=C.get("free", {}).get("rate", 16.0))
NOT_HASHED = ("usd_per_1k", "rate")                               # backend settings that do not change the audio
SR = 44100
MARK = re.compile(r"\[\[([^\]]+)\]\]")
SAY = [tuple(x) for x in C.get("say", [])]
TOOLS = Path(__file__).resolve().parent
HEAVY_CACHE = Path(os.environ.get("OAV_HEAVY", REPO / "heavy")) / "cache"     # piper voices, MMS_FA model
OLD_CACHE = AUDIO / "cache"                                       # per-project cache of older builds: read as a fallback
USD_1K = dict(elevenlabs=C.get("usd_per_1k", 0.08), openrouter=C.get("openrouter", {}).get("usd_per_1k", 0.08), free=0.0)


def scenes():
    """{scene_id: [(paragraph_text_with_marks, pause_after)]} in file order."""
    out, cur = {}, None
    for block in re.split(r"\n\s*\n", NARRATION.read_text()):
        lines = [l for l in block.strip().splitlines() if l.strip() and not l.lstrip().startswith((">", "<!--"))]
        if not lines:
            continue
        m = re.match(r"##\s*\[([\w\-]+)\]", lines[0])
        if m:
            cur = out.setdefault(m.group(1), [])
            lines = lines[1:]
        if lines and cur is not None:
            text = " ".join(l.strip() for l in lines)
            p = re.search(r"\[\[pause:([\d.]+)\]\]", text)
            cur.append((re.sub(r"\[\[pause:[\d.]+\]\]", "", text).strip(), float(p.group(1)) if p else PAUSE))
    return out


def say(s):
    for pat, rep in SAY:
        s = re.sub(pat, rep, s)
    return s


def spoken(text):
    """Strip marks, apply SAY; return (tts_text, {mark: char_index_in_tts_text})."""
    parts, marks, s = MARK.split(text.strip()), {}, ""
    for i, part in enumerate(parts):
        if i % 2:
            marks[part] = len(s)
            continue
        s += re.sub(r"\s+", " ", say(part))
    return s, marks


def key(backend, text):
    """Cache hash. elevenlabs keeps the original formula (existing caches stay valid); context is never hashed."""
    cfg = [VOICE, MODEL, SETTINGS] if backend == "elevenlabs" else [backend, {k: v for k, v in C[backend].items() if k not in NOT_HASHED}]
    h = hashlib.sha1(json.dumps([text, *cfg]).encode()).hexdigest()[:16]
    for f in OLD_CACHE.glob(f"{h}.*"):                            # adopt a paragraph from an old per-project cache (copy)
        if not (CACHE / f.name).exists():
            CACHE.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, CACHE / f.name)
    return h


def runtime():
    """$TTS_PY: the venv with piper-tts + torch/torchaudio (free backend and the aligner)."""
    py = os.environ.get("TTS_PY")
    if not py or not Path(py).exists():
        sys.exit("tts.py: this backend needs $TTS_PY (venv with piper-tts, torch, torchaudio; see prompts/tts.md) - not set or missing")
    return py


def elevenlabs(text, prev_text, next_text, audio, js):
    body = dict(text=text, model_id=MODEL, language_code=LANG, voice_settings=SETTINGS, previous_text=prev_text,
                next_text=next_text)
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}/with-timestamps?output_format=mp3_44100_128",
                                 data=json.dumps(body).encode(), headers={"xi-api-key": elevenlabs_key(), "Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=600))
    audio.write_bytes(base64.b64decode(r["audio_base64"]))
    js.write_text(json.dumps(r["alignment"], ensure_ascii=False))


def openrouter(text, audio):
    """POST /api/v1/audio/speech (OpenAI-compatible); raw mp3 back, no timestamps. UNTESTED with a live key."""
    o = C["openrouter"]
    body = dict(model=o["model"], input=text, voice=o["voice"], response_format="mp3")
    if o.get("options"):                                          # forwarded to ElevenLabs; unknown keys silently dropped
        body["provider"] = dict(options=dict(elevenlabs=o["options"]))
    req = urllib.request.Request("https://openrouter.ai/api/v1/audio/speech", data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {openrouter_key()}", "Content-Type": "application/json"})
    try:
        r = urllib.request.urlopen(req, timeout=600)
    except urllib.error.HTTPError as e:
        sys.exit(f"openrouter HTTP {e.code}: {e.read().decode()[:400]}")
    assert r.headers["Content-Type"].startswith("audio/mpeg"), f"openrouter returned {r.headers['Content-Type']}, expected mp3"
    audio.write_bytes(r.read())


def piper(text, audio):
    f, py = C["free"], runtime()
    d = Path(os.environ.get("PIPER_VOICES", HEAVY_CACHE / "piper"))
    if not (d / f"{f['voice']}.onnx").exists():
        d.mkdir(parents=True, exist_ok=True)
        subprocess.run([py, "-m", "piper.download_voices", "--download-dir", str(d), f["voice"]], check=True)
    noise = [x for k, o in (("noise_w", "--noise-w-scale"), ("noise", "--noise-scale")) if k in f for x in (o, str(f[k]))]
    subprocess.run([py, "-m", "piper", "-m", str(d / f"{f['voice']}.onnx"), "-f", str(audio), "--length-scale",
                    str(f.get("length_scale", 1.0)), "--sentence-silence", str(f.get("sentence_silence", 0.2)), *noise],
                   input=text.encode(), check=True, capture_output=True)


def align(jobs):
    """Character timestamps for audio without them: tools/tts_align.py in $TTS_PY, one model load for all jobs."""
    if not jobs:
        return
    env = dict(os.environ, TORCH_HOME=os.environ.get("TORCH_HOME", str(HEAVY_CACHE / "torch")))
    f = CACHE / f"align_jobs_{os.getpid()}.json"                  # the cache is shared: one jobs file per process
    f.write_text(json.dumps(jobs, ensure_ascii=False))
    subprocess.run([runtime(), str(TOOLS / "tts_align.py"), str(f)], check=True, env=env)
    f.unlink()


def decode(audio):
    return subprocess.run([FFMPEG, "-v", "error", "-i", str(audio), "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                          capture_output=True, check=True).stdout


def stray(pcm):
    """Edges of a paragraph with a short voiced burst (<= 0.3 s) separated by >= 0.15 s of silence from the speech
    (50 ms bins, the tools/audio_edges.py scale). Tuned on a real ElevenLabs case: one hit in 20 paragraphs, no false ones."""
    x = np.frombuffer(pcm, np.int16)[: len(pcm) // 2 // 2205 * 2205].reshape(-1, 2205).astype(float)
    s = "".join(str(min(9, int(v))) for v in np.sqrt((x ** 2).mean(1)) / 350)
    r = [m.span() for m in re.finditer(r"[1-9]+", s)]
    return [side for side, (a, b), gap in (("start", r[0], r[1][0] - r[0][1] if len(r) > 1 else 0),
                                           ("end", r[-1], r[-1][0] - r[-2][1] if len(r) > 1 else 0)) if b - a <= 6 and gap >= 3]


def audio_path(backend, h):
    return CACHE / f"{h}.{'wav' if backend == 'free' else 'mp3'}"


def voice(backend, sel, context, redo):
    """Voice every paragraph of the selected scenes that is not cached, align them (one model load), check edges."""
    fresh, jobs = [], []
    for sid, paras in sel.items():
        texts = [spoken(t)[0] for t, _ in paras]
        for i, tt in enumerate(texts):
            h = key(backend, tt)
            audio, js = audio_path(backend, h), CACHE / f"{h}.json"
            prev, nxt = (texts[i - 1] if i else "", texts[i + 1] if i + 1 < len(texts) else "") if context else ("", "")
            if h in redo or not (js if backend == "elevenlabs" else audio).exists():   # paid audio kept if alignment fails
                if backend == "elevenlabs":                                # the .json, written last, marks it done
                    elevenlabs(tt, prev, nxt, audio, js)
                else:                                                      # shared cache: write, then rename
                    tmp = audio.with_name(f"{h}.{os.getpid()}{audio.suffix}")
                    (openrouter if backend == "openrouter" else piper)(tt, tmp)
                    tmp.rename(audio)
                fresh.append((sid, i, h, tt))
                print(f"  TTS {backend} {len(tt)} chars -> {h}", flush=True)
            if backend != "elevenlabs" and (h in redo or not js.exists()):
                jobs.append(dict(audio=str(audio), text=tt, out=str(js)))
    align(jobs)
    for sid, i, h, tt in fresh:
        for side in stray(decode(audio_path(backend, h))):
            print(f"  WARNING stray sound at the {side} of {sid} paragraph {i + 1} ({h}): «{tt[:50]}…»; listen, then "
                  f"re-voice: tts.py {sid} --redo {h}" + (" [--no-context]" if backend == "elevenlabs" and context else ""), flush=True)


def words_from(al, offset):
    ch, st, en = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    out, w, ws = [], "", None
    for c, a, b in zip(ch, st, en):
        if c.isspace():
            if w:
                out.append(dict(w=w, start=round(ws + offset, 3), end=round(pe + offset, 3)))
            w, ws = "", None
        else:
            w, ws, pe = w + c, a if ws is None else ws, b
    if w:
        out.append(dict(w=w, start=round(ws + offset, 3), end=round(pe + offset, 3)))
    return out


def seconds(wav_file):
    with wave.open(str(wav_file)) as w:
        return w.getnframes() / w.getframerate()


def estimate(tt, rate):
    st = [i / rate for i in range(len(tt))]
    return dict(characters=list(tt), character_start_times_seconds=st, character_end_times_seconds=[x + 1 / rate for x in st])


def build(scene_id, paras, a):
    texts = [spoken(t) for t, _ in paras]
    lead = 0.0 if scene_id in C.get("no_lead", []) else LEAD
    if a.dry:                         # film length = lead + speech + pauses + tail; speech from measured chars/s per voice
        n = sum(len(t) for t, _ in texts)
        new = sum(len(t) for t, _ in texts if not (CACHE / f"{key(a.backend, t)}.json").exists())
        rest = lead + sum(p for _, p in paras) + TAIL
        wavs = [CACHE / f"{key('free', t)}.wav" for t, _ in texts]
        measured = all(f.exists() for f in wavs)
        free = rest + (sum(seconds(f) for f in wavs) if measured else n / RATE["free"])
        prod = rest + n / RATE["elevenlabs"]
        print(f"{scene_id}: {len(paras)} paragraphs, {n} chars ({new} not cached for {a.backend}); production voice "
              f"~{prod:.0f} s, free voice {'measured ' if measured else '~'}{free:.0f} s")
        return np.array([n, new, prod, free, measured])
    for d in (SCENE_AUDIO, TIMINGS, CACHE):
        d.mkdir(parents=True, exist_ok=True)
    t = lead
    pcm, marks, plist, words = b"\x00\x00" * int(t * SR), {}, [], []
    for (text, pause), (tt, mk) in zip(paras, texts):
        if a.estimate:
            al, pa = estimate(tt, RATE[a.backend]), b"\x00\x00" * int(len(tt) / RATE[a.backend] * SR)
        else:
            h = key(a.backend, tt)
            al, pa = json.loads((CACHE / f"{h}.json").read_text()), decode(audio_path(a.backend, h))
        dur = len(pa) / 2 / SR
        st = al["character_start_times_seconds"]
        for k, ci in mk.items():
            marks[k] = round(t + (st[ci] if ci < len(st) else dur), 3)
        plist.append(dict(start=round(t, 3), end=round(t + dur, 3), text=MARK.sub("", text)))
        words += words_from(al, t)
        pcm += pa + b"\x00\x00" * int(pause * SR)
        t += dur + pause
    pcm += b"\x00\x00" * int(TAIL * SR)
    t += TAIL
    subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    str(SCENE_AUDIO / f"{scene_id}.wav")], input=pcm, check=True)
    json.dump(dict(scene=scene_id, duration=round(t, 3), estimated=a.estimate, marks=marks, paragraphs=plist,
                   words=words), open(TIMINGS / f"{scene_id}.json", "w"), ensure_ascii=False, indent=1)
    print(f"{scene_id}: {t:.1f} s, {len(marks)} marks" + (" (estimated, silent wav)" if a.estimate else ""))
    return t


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="narration -> audio/scenes/*.wav + audio/timings/*.json")
    p.add_argument("scenes", nargs="*")
    p.add_argument("--backend", default=C.get("backend", "elevenlabs"), choices=["elevenlabs", "openrouter", "free"])
    p.add_argument("--dry", action="store_true")
    p.add_argument("--estimate", action="store_true")
    p.add_argument("--no-context", dest="context", action="store_false", default=C.get("context", True))
    p.add_argument("--redo", nargs="+", default=[])
    a = p.parse_args()
    sel = {k: v for k, v in scenes().items() if not a.scenes or k in a.scenes}
    if not (a.dry or a.estimate):
        CACHE.mkdir(parents=True, exist_ok=True)
        voice(a.backend, sel, a.context, a.redo)
    total = sum(build(k, v, a) for k, v in sel.items())
    if a.dry:
        print(f"FILM LENGTH: production voice ~{total[2] / 60:.1f} min ({total[2]:.0f} s at {RATE['elevenlabs']} chars/s, "
              f"[tts] rate), free voice {'measured ' if total[4] == len(sel) else '~'}{total[3] / 60:.1f} min. Agree it with the user; "
              "re-agree beyond ~30 %.")
        print(f"TOTAL {total[0]:.0f} chars; all of it: " + ", ".join(f"{b} ~${total[0] / 1000 * c:.2f}" for b, c in USD_1K.items())
              + f"; not cached for {a.backend}: {total[1]:.0f} chars ~${total[1] / 1000 * USD_1K[a.backend]:.2f}"
              + " (usd_per_1k from config.toml; ElevenLabs subscriptions bill credits, check your plan)")
    else:
        print("TOTAL", round(total, 1), "s")

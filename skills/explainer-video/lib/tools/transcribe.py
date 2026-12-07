"""Speech -> JSON (segments + word timestamps) with faster-whisper on CPU (int8). Used for TTS QA (tools/qa.py).

    $WHISPER_PY tools/transcribe.py audio/scenes/*.wav --out-dir audio/qa [--language ru]    (one model load for all)
    $WHISPER_PY tools/transcribe.py audio/scenes/s1.wav --out audio/qa/s1.json               (one file)
All audio is decoded first, so a TTS rerun that rewrites a WAV mid-run does not corrupt the transcript.
VAD filter on and no conditioning on the previous text: fewer sentences invented in pauses.
large-v3, 16 threads: ~0.3-0.5x real time on an idle box. On a loaded machine fewer threads are faster per core;
never run several transcribe.py processes in parallel (each loads 3 GB): pass all files to one. Models: $HF_HOME.
"""
import argparse, json, os, time
from pathlib import Path

from faster_whisper import WhisperModel, decode_audio

p = argparse.ArgumentParser()
p.add_argument("audio", nargs="+")
p.add_argument("--out", help="output JSON for a single input [default: <audio>.json]")
p.add_argument("--out-dir", help="one <stem>.json per input")
p.add_argument("--model", default="large-v3", help="large-v3 | medium | large-v3-turbo | local CTranslate2 dir")
p.add_argument("--language", default="en")
p.add_argument("--threads", type=int, default=min(16, os.cpu_count() // 2))
p.add_argument("--beam-size", type=int, default=5)
p.add_argument("--prompt", help="initial prompt with domain terms / spelling hints")
a = p.parse_args()

t0 = time.time()
pcm = {f: decode_audio(f, sampling_rate=16000) for f in a.audio}
model = WhisperModel(a.model, device="cpu", compute_type="int8", cpu_threads=a.threads)
for f, x in pcm.items():
    segments, info = model.transcribe(x, language=a.language, beam_size=a.beam_size, word_timestamps=True,
                                      initial_prompt=a.prompt, vad_filter=True, condition_on_previous_text=False)
    segs = [dict(id=s.id, start=round(s.start, 3), end=round(s.end, 3), text=s.text.strip(),
                 words=[dict(start=round(w.start, 3), end=round(w.end, 3), word=w.word.strip(), prob=round(w.probability, 3))
                        for w in s.words])
            for s in segments]                                   # generator: decoding happens here
    out = Path(a.out_dir) / f"{Path(f).stem}.json" if a.out_dir else Path(a.out) if a.out else Path(f).with_suffix(".json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(dict(audio=str(Path(f).resolve()), model=a.model, language=info.language,
                                   duration=round(info.duration, 3), text=" ".join(s["text"] for s in segs), segments=segs),
                              ensure_ascii=False, indent=1))
    print(f"{out}: {len(segs)} segments, {info.duration:.1f} s audio, {time.time() - t0:.0f} s so far", flush=True)

"""Forced alignment for TTS backends that return no character timestamps (openrouter, free): CTC forced alignment of
the KNOWN paragraph text to its audio with the multilingual MMS_FA wav2vec2 model (torchaudio, CPU, 1.2 GB, downloaded
once to $TORCH_HOME) -> ElevenLabs-style alignment JSON {characters, character_start_times_seconds,
character_end_times_seconds}, so tools/tts.py treats every backend alike. Runs in the TTS venv ($TTS_PY).

    $TTS_PY tools/tts_align.py jobs.json        jobs.json = [{"audio": "x.mp3", "text": "spoken text", "out": "x.json"}]
MMS_FA knows the Latin alphabet only: Cyrillic is transliterated (RU table below); a word without letters (digits,
dashes) gets the time between its neighbours. Letters inside a word are spread linearly over the word, a space takes
the start of the next word, so a [[mark]] in front of a word lands on its start.
Accuracy vs ElevenLabs character timestamps (Russian, 20 paragraphs, 58 marks): |error| median 0.036 s, p90 0.08 s,
max 0.12 s; ~7 s CPU for 4 min of audio. faster-whisper word timestamps were tried first: median 0.05 s, p90 0.45 s
even after snapping to energy onsets (it puts pauses into word starts, hallucinates on short clips): not usable.
"""
import json, os, re, subprocess, sys

import numpy as np
import torch, torchaudio
from torchaudio.pipelines import MMS_FA

RU = dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюяіїєґ",
              "a b v g d e e zh z i y k l m n o p r s t u f kh ts ch sh shch - y - e yu ya i yi ye g".split()))
FFMPEG = os.environ.get("FFMPEG", "ffmpeg")


def roman(word):
    return re.sub(r"[^a-z']", "", "".join(RU.get(c, c) for c in word.lower()))


def load(audio):
    pcm = subprocess.run([FFMPEG, "-v", "error", "-i", audio, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    return torch.from_numpy(np.frombuffer(pcm, np.int16).astype(np.float32) / 32768)[None]


def align(model, labels, audio, text):
    wav = load(audio)
    words = [(m.start(), m.end(), roman(m.group())) for m in re.finditer(r"\S+", text)]
    spoken = [w for w in words if w[2]]
    with torch.inference_mode():
        em, _ = model(wav)
    tokens = torch.tensor([[labels[c] for *_, r in spoken for c in r]], dtype=torch.int32)
    path, score = torchaudio.functional.forced_align(em, tokens, blank=0)
    spans = torchaudio.functional.merge_tokens(path[0], score[0].exp())
    sec = wav.shape[1] / em.shape[1] / 16000                 # seconds per emission frame
    st, en, k = np.full(len(text), np.nan), np.full(len(text), np.nan), 0
    for a, b, r in spoken:
        t0, t1 = spans[k].start * sec, spans[k + len(r) - 1].end * sec
        k += len(r)
        e = np.linspace(t0, t1, b - a + 1)
        st[a:b], en[a:b] = e[:-1], e[1:]
    for a, b, r in words:                                   # words without letters: at the end of the previous word
        if not r:
            st[a:b] = en[a:b] = np.nanmax(en[:a]) if np.isfinite(en[:a]).any() else 0.0
    for i in range(len(text) - 1, -1, -1):                  # spaces: the start of the next word
        if np.isnan(st[i]):
            st[i] = en[i] = st[i + 1] if i + 1 < len(text) else np.nanmax(en)
    r3 = lambda x: [round(float(v), 3) for v in x]
    return dict(characters=list(text), character_start_times_seconds=r3(st), character_end_times_seconds=r3(en),
                aligner="mms_fa")


if __name__ == "__main__":
    torch.set_num_threads(min(8, os.cpu_count()))
    model, labels = MMS_FA.get_model(with_star=False).eval(), MMS_FA.get_dict(star=None)
    for j in json.load(open(sys.argv[1])):
        json.dump(align(model, labels, j["audio"], j["text"]), open(j["out"], "w"), ensure_ascii=False)
        print(f"  aligned {len(j['text'])} chars -> {os.path.basename(j['out'])}", flush=True)

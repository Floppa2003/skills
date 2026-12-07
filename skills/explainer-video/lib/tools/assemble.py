"""Final assembly: per-chapter renders + narration WAVs (+ music beds) -> one MP4 with chapters and soft subtitles.

    python tools/assemble.py [--video-dir DIR] [--out PATH] [--no-music] [--only scene_id ...]
    DIR/<scene_id>.mp4 for every scene in narration order (default renders/final; same codec params -> stream copy).
Voice: each WAV padded/trimmed to its video's exact frame duration (no drift between chapters), then concatenated.
Music: one bed per chapter (config [music.chapters]; file from audio/music, else REPO/assets/music), crossfaded at chapter boundaries, ducked under speech using the
       TTS word timings (quiet under the voice, rising in chapter-card lead-ins and long pauses).
Loudness: two-pass loudnorm of the final mix to -16 LUFS (web/YouTube-friendly), true peak -1.5 dB.
Subtitles: cues from the WRITTEN paragraph text (not the TTS spelling from [tts] say), timed by the TTS alignment;
       also written next to the MP4 as .srt. Chapters: one per scene, titled from the narration headers.
"""
import argparse, json, re, subprocess, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tts import CFG, FFMPEG, LANG, MARK, NARRATION, SCENE_AUDIO, SR, TIMINGS, say, scenes
from vkit.config import FFPROBE, OUTPUTS, RENDERS, TMP, music_bed

LINE, CUE = 42, 84                       # max chars per subtitle line / per cue (two lines)
M = CFG.get("music", {})
DUCK, OPEN, XF = M.get("duck", 0.07), M.get("open", 0.18), M.get("xfade", 3.0)
LANG3 = {"ru": "rus", "en": "eng"}.get(LANG, LANG)


def frames(mp4):
    out = subprocess.run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                          "stream=nb_read_packets,r_frame_rate", "-of", "json", str(mp4)], capture_output=True, text=True).stdout
    s = json.loads(out)["streams"][0]
    num, den = map(int, s["r_frame_rate"].split("/"))
    return int(s["nb_read_packets"]) * den / num


def pcm(path, af=None):
    cmd = [FFMPEG, "-v", "error", "-i", str(path)] + (["-af", af] if af else []) + ["-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32)


def chunks(text):
    """Written paragraph -> subtitle-sized pieces (sentences, long ones split at commas/dashes, then by words)."""
    out = []
    for sent in re.split(r"(?<=[.!?…])\s+", text):
        parts = [sent]
        while any(len(p) > CUE for p in parts):
            i = next(i for i, p in enumerate(parts) if len(p) > CUE)
            p = parts[i]
            cuts = [m.end() for m in re.finditer(r"[,:;]\s|\s[—–]\s", p)] or [m.start() for m in re.finditer(r"\s", p)]
            c = min(cuts, key=lambda k: abs(k - len(p) / 2))
            parts[i:i + 1] = [p[:c].strip(), p[c:].strip()]
        out += [p for p in parts if p]
    merged = out[:1]
    for p in out[1:]:                                                   # glue tiny pieces ("Why?") to a neighbour
        if (len(merged[-1]) < 12 or len(p) < 12) and len(merged[-1]) + len(p) < CUE:
            merged[-1] += " " + p
        else:
            merged.append(p)
    return merged


def two_lines(s):
    if len(s) <= LINE:
        return s
    c = min((m.start() for m in re.finditer(" ", s)), key=lambda k: abs(k - len(s) / 2))
    return s[:c] + "\n" + s[c + 1:]


def cues(sid, paras, offset):
    """Subtitle cues: written chunks mapped onto TTS words by counting the words of their spoken form."""
    words, k, out = json.load(open(TIMINGS / f"{sid}.json"))["words"], 0, []
    for text, _ in paras:
        for c in chunks(re.sub(r"\s+", " ", MARK.sub("", text)).strip()):
            n = len(say(c).split())
            out.append([offset + words[k]["start"], offset + words[k + n - 1]["end"] + 0.25, two_lines(c)])
            k += n
    for a, b in zip(out, out[1:]):
        a[1] = min(a[1], b[0] - 0.04)
    return out


def ts(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def bed(track, n, seed):
    """n samples of a track, looped with crossfades, starting at a chapter-dependent offset, faded in/out."""
    x, f = track, int(XF * SR)
    start = (seed * 37 * SR) % (len(x) - f)
    out = np.empty(0, np.float32)
    seg = x[start:]
    while len(out) < n:
        if len(out):
            ramp = np.linspace(0, 1, f, dtype=np.float32)
            out[-f:] = out[-f:] * (1 - ramp) + seg[:f] * ramp
            seg = seg[f:]
        out = np.concatenate([out, seg])
        seg = x
    out = out[:n].copy()
    ramp = np.linspace(0, 1, f, dtype=np.float32)
    out[:f] *= ramp
    out[-f:] *= ramp[::-1]
    return out


def gain(n, speech):
    """Per-sample music gain: DUCK under speech, OPEN in pauses > ~0.85 s, smoothed ramps."""
    m = np.zeros(n, bool)
    for a, b in speech:
        m[max(0, int((a - 0.25) * SR)):int((b + 0.6) * SR)] = True       # bridges gaps < ~0.85 s between words
    g = np.where(m, DUCK, OPEN).astype(np.float32)
    k = int(0.5 * SR)                                                     # 0.5 s moving average = soft ramps
    c = np.cumsum(np.concatenate([np.full(k, g[0]), g, np.full(k, g[-1])]), dtype=np.float64)
    return ((c[2 * k:2 * k + n] - c[:n]) / (2 * k)).astype(np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video-dir", default=str(RENDERS / "final"))
    ap.add_argument("--out", default=str(OUTPUTS / "video.mp4"))
    ap.add_argument("--no-music", action="store_true")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    out, tmp = Path(a.out), TMP / "assembly"
    tmp.mkdir(parents=True, exist_ok=True); out.parent.mkdir(parents=True, exist_ok=True)

    S = {k: v for k, v in scenes().items() if not a.only or k in a.only}
    titles = {m.group(1): m.group(2).strip() for m in re.finditer(r"^## \[([\w\-]+)\]\s*(.*)$", NARRATION.read_text(), re.M)}
    chap = M.get("chapters", {})
    tracks = {} if a.no_music else {k: pcm(music_bed(k), "loudnorm=I=-16:TP=-2:LRA=7") for k in set(chap[s] for s in S)}
    spans, subs, chapters, speech, t = [], [], [], [], 0.0
    for sid, paras in S.items():
        dur = frames(Path(a.video_dir) / f"{sid}.mp4")
        spans.append((sid, t, dur))
        subs += cues(sid, paras, t)
        speech += [(t + w["start"], t + w["end"]) for w in json.load(open(TIMINGS / f"{sid}.json"))["words"]]
        chapters.append((t, t + dur, titles[sid]))
        t += dur
    n = round(t * SR)
    voice = np.zeros(n, np.float32)
    for sid, t0, dur in spans:
        v = pcm(SCENE_AUDIO / f"{sid}.wav")
        i0, i1 = round(t0 * SR), round((t0 + dur) * SR)
        voice[i0:i0 + min(len(v), i1 - i0)] = v[:i1 - i0]
        print(f"{sid}: video {dur:.3f} s, audio {len(v) / SR:.3f} s, starts at {t0:.2f} s")
    mix = voice
    if tracks:
        music = np.zeros(n, np.float32)
        for i, (sid, t0, dur) in enumerate(spans):
            a0, a1 = max(0, round((t0 - XF / 2) * SR)), min(n, round((t0 + dur + XF / 2) * SR))
            music[a0:a1] += bed(tracks[chap[sid]], a1 - a0, i)
        mix = voice + music * gain(n, speech)
    (tmp / "mix.f32").write_bytes(mix.astype(np.float32).tobytes())

    (tmp / "list.txt").write_text("".join(f"file '{Path(a.video_dir).resolve() / f'{s}.mp4'}'\n" for s in S))
    srt = out.with_suffix(".srt")
    srt.write_text("\n".join(f"{i}\n{ts(s)} --> {ts(e)}\n{txt}\n" for i, (s, e, txt) in enumerate(subs, 1)))
    (tmp / "meta.txt").write_text(f";FFMETADATA1\ntitle={CFG['title']}\n" + "".join(
        f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={round(s * 1000)}\nEND={round(e * 1000)}\ntitle={c}\n" for s, e, c in chapters))

    raw = ["-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", str(tmp / "mix.f32")]
    meas = subprocess.run([FFMPEG, "-hide_banner", "-nostats"] + raw + ["-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    Lm = json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])
    norm = (f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={Lm['input_i']}:measured_TP={Lm['input_tp']}:measured_LRA={Lm['input_lra']}"
            f":measured_thresh={Lm['input_thresh']}:offset={Lm['target_offset']}:linear=true,aresample={SR}")
    norm = "anull" if Lm["input_i"] == "-inf" else norm                   # silent mix (tts.py --estimate, no music)
    subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt")] + raw +
                   ["-i", str(srt), "-i", str(tmp / "meta.txt"), "-map", "0:v", "-map", "1:a", "-map", "2:s", "-map_metadata", "3",
                    "-map_chapters", "3", "-af", norm, "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-c:s", "mov_text",
                    "-metadata:s:s:0", f"language={LANG3}", "-metadata:s:a:0", f"language={LANG3}", "-movflags", "+faststart", str(out)],
                   check=True)
    print(f"{out}  ({t / 60:.1f} min, {len(subs)} subtitle cues, music={'on' if tracks else 'off'})\n{srt}")


if __name__ == "__main__":
    main()

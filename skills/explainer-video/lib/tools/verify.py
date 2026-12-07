"""Final checks of an assembled MP4: streams, duration, chapters, loudness, black frames, spot frames.

    python tools/verify.py outputs/video.mp4 [--frames 8]
    -> prints a report; spot frames in renders/qa/final/spot_*.png (look at them)
"""
import argparse, json, re, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from vkit.config import FFMPEG, FFPROBE, RENDERS

ap = argparse.ArgumentParser()
ap.add_argument("video"); ap.add_argument("--frames", type=int, default=8)
a = ap.parse_args()

info = json.loads(subprocess.run([FFPROBE, "-v", "error", "-show_streams", "-show_format", "-show_chapters", "-of", "json",
                                  a.video], capture_output=True, text=True).stdout)
dur = float(info["format"]["duration"])
print(f"duration {dur / 60:.2f} min, size {int(info['format']['size']) / 2**20:.0f} MiB")
for s in info["streams"]:
    print(f"  {s['codec_type']:9s} {s['codec_name']:8s} {s.get('width', '')}x{s.get('height', '')} "
          f"{s.get('r_frame_rate', '')} {s.get('tags', {}).get('language', '')} dur {float(s.get('duration', 0)):.2f}")
print(f"chapters: {len(info['chapters'])}")
for c in info["chapters"]:
    print(f"  {float(c['start_time']):8.2f}  {c['tags']['title']}")
err = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-i", a.video, "-map", "0:a", "-af", "ebur128", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
print("loudness:", " ".join(re.findall(r"I:\s+(-?[\d.]+ LUFS)", err)[-1:]), "| LRA", re.findall(r"LRA:\s+([\d.]+ LU)", err)[-1])
err = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-i", a.video, "-vf", "blackdetect=d=1.5:pix_th=0.05", "-an",
                      "-f", "null", "-"], capture_output=True, text=True).stderr
print("black segments >= 1.5 s:", re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", err) or "none")
out = RENDERS / "qa" / "final"
out.mkdir(parents=True, exist_ok=True)
for i in range(a.frames):
    t = dur * (i + 0.5) / a.frames
    subprocess.run([FFMPEG, "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", a.video, "-frames:v", "1", "-vf", "scale=960:-1",
                    str(out / f"spot_{i:02d}_{t:07.1f}s.png")], check=True)
print("spot frames:", out)

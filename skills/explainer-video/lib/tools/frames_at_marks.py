"""QA frames of a rendered scene at its narration marks: native-size PNGs + a labelled contact sheet; transition strips.

    python tools/frames_at_marks.py <scene_id> [video.mp4] [--offset 1.0] [--cols 4] [--settled] [--strip [OFFSETS]]
    (video default: the newest of media/<scene_id>/**.mp4 and renders/master/<scene_id>.mp4, so it works in a build
    snapshot too; tools/oav <project> frames <scene_id> ... does the env)
  default    one frame at mark + offset -> renders/qa/<id>/<t>_<mark>.png (native size: open these, not only the
             sheet) + contact.png (640-px tiles)
  --settled  one frame at next mark - 0.1 s (the step has finished) -> settled/<t>_<mark>.png + settled/contact.png
  --strip    frames at mark + each offset (default -0.2,0.1,0.4,0.7,1.0,1.3), one row per mark, for transitions and
             one-frame pops -> strips/<t>_<mark>.png (480-px tiles) + strips/sheet.png (all marks, 320-px tiles)
Also prints the video duration vs the audio duration (they must match within a frame or two).
"""
import argparse, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from vkit.config import FFMPEG, FFPROBE, FONTS, MEDIA, RENDERS, TIMINGS

ap = argparse.ArgumentParser()
ap.add_argument("scene"); ap.add_argument("video", nargs="?")
ap.add_argument("--offset", type=float, default=1.0); ap.add_argument("--cols", type=int, default=4)
ap.add_argument("--settled", action="store_true")
ap.add_argument("--strip", nargs="?", const="-0.2,0.1,0.4,0.7,1.0,1.3", help="comma-separated offsets from each mark")
a = ap.parse_args()
video = a.video or str(max([*(MEDIA / a.scene).glob("videos/**/*.mp4"), *(RENDERS / "master").glob(f"{a.scene}.mp4")],
                           key=os.path.getmtime))           # the newest QA render or master render of the scene

T = json.load(open(TIMINGS / f"{a.scene}.json"))
dur = float(subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                           capture_output=True, text=True).stdout)
print(f"{video}\nvideo {dur:.2f} s, audio {T['duration']:.2f} s, diff {dur - T['duration']:+.2f} s")
marks = sorted(T["marks"].items(), key=lambda x: x[1])
FONT = ImageFont.truetype(str(FONTS / "JetBrainsMono-Regular.ttf"), 18)


def grab(t, png):
    subprocess.run([FFMPEG, "-v", "error", "-y", "-ss", f"{min(max(t, 0), dur - 0.05):.3f}", "-i", video, "-frames:v", "1",
                    str(png)], check=True)
    return png


def sheet(tiles, cols, tw, path):
    """tiles = [(label, png)] -> labelled grid with tiles tw px wide."""
    ims = [Image.open(p) for _, p in tiles]
    th = round(ims[0].height * tw / ims[0].width)
    rows = (len(tiles) + cols - 1) // cols
    out = Image.new("RGB", (cols * tw, rows * (th + 28)), "black")
    draw = ImageDraw.Draw(out)
    for i, ((label, _), im) in enumerate(zip(tiles, ims)):
        x, y = (i % cols) * tw, (i // cols) * (th + 28)
        out.paste(im.resize((tw, th), Image.LANCZOS), (x, y + 28))
        draw.text((x + 6, y + 4), label, fill="yellow", font=FONT)
    out.save(path)
    return path


def run(jobs):
    """jobs = [(label, t, png)] -> frames extracted in parallel."""
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda j: grab(j[1], j[2]), jobs))
    return [(f"{t:6.2f}s  {label}", png) for label, t, png in jobs]


out = RENDERS / "qa" / a.scene
if a.strip:
    offs = [float(x) for x in a.strip.split(",")]
    (out / "strips").mkdir(parents=True, exist_ok=True)
    rows = []
    for name, t in marks:
        row = run([(f"{name} {o:+.1f}", t + o, out / "strips" / f"{t:07.2f}_{name}_{o:+.1f}.png") for o in offs])
        rows += row
        print(sheet(row, len(offs), 480, out / "strips" / f"{t:07.2f}_{name}.png"))
    print(sheet(rows, len(offs), 320, out / "strips" / "sheet.png"))
elif a.settled:
    (out / "settled").mkdir(parents=True, exist_ok=True)
    ends = [t for _, t in marks[1:]] + [T["duration"] - 1.0]
    tiles = run([(name, e - 0.1, out / "settled" / f"{e - 0.1:07.2f}_{name}.png") for (name, _), e in zip(marks, ends)])
    print(sheet(tiles, a.cols, 640, out / "settled" / "contact.png"))
else:
    out.mkdir(parents=True, exist_ok=True)
    shots = [("start", 1.0)] + [(k, v + a.offset) for k, v in marks] + [("end", T["duration"] - 1.5)]
    tiles = run([(name, t, out / f"{t:07.2f}_{name}.png") for name, t in shots])
    print(sheet(tiles, a.cols, 640, out / "contact.png"))

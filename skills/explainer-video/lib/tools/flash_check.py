"""Pop detector for a rendered scene: objects that POP onto the screen in one frame (mean brightness jumps in a single
frame while the frames before and after barely change). A legit FadeIn / growth spreads the change over many frames.
Typical cause: FadeOut of a component group that still holds members never shown -> they flash at full opacity.

    $PY tools/flash_check.py video.mp4 [fps=30]          (QA transitions at >= 30 fps: 15 fps hides one-frame pops)
"""
import os, subprocess, sys

import numpy as np

fps = int(sys.argv[2]) if len(sys.argv) > 2 else 30
raw = subprocess.run([os.environ.get("FFMPEG", "ffmpeg"), "-v", "error", "-i", sys.argv[1], "-vf",
                      f"fps={fps},scale=320:180,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
f = np.frombuffer(raw, np.uint8).reshape(-1, 180, 320).astype(float)
d = np.abs(np.diff(f, axis=0)).mean(axis=(1, 2))          # mean absolute change per frame
for i in range(1, len(d) - 1):
    if d[i] > 0.6 and d[i] > 4 * max(d[i - 1], d[i + 1]):
        print(f'{sys.argv[1].split("/")[-1]}: pop at {(i + 1) / fps:.2f} s (change {d[i]:.2f}, neighbours {d[i - 1]:.2f} / {d[i + 1]:.2f})')

"""Patch manim's encoder so the x264 CRF comes from $MANIM_CRF (default stays 23). Manim hard-codes crf=23, which
smears thin lines and small text on dark backgrounds; the master render uses MANIM_CRF=14. Idempotent.

    <manim-env>/bin/python tools/patch_manim_crf.py
"""
import manim.scene.scene_file_writer as w

p = w.__file__
s = open(p).read()
old = '"crf": "23",'
new = '"crf": __import__("os").environ.get("MANIM_CRF", "23"),  # patched: MANIM_CRF for the final master'
if new not in s:
    assert s.count(old) == 1, "unexpected manim version: find av_options in scene_file_writer.py and patch by hand"
    open(p, "w").write(s.replace(old, new))
print("patched", p)

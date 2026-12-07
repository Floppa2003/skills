"""Sync Manim animations to the narration timings produced by tools/tts.py.

class Ch03Scoring(SyncScene):
    SCENE_ID = "ch03_scoring"
    def construct(self):
        self.chapter(3, "Scoring", "how one number hides ten")   # card in the lead-in (>= 3 s), its title -> heading
        # self.chapter(3, "Scoring", card=False): the title fades in as the heading (lead 0.7 s)
        self.play_at("table_in", FadeIn(table))      # starts exactly when the narrator reaches [[table_in]]
        self.play_at("formula", self.headline("How the score is computed"))   # swaps the ONE heading line in place
        ...
        self.end()                                    # fade everything out during the audio tail

One heading line per screen: the chapter title and the slide headings share one slot at the top centre (heading()),
self.headline(text) swaps it, self.headline(None) hides it. No corner tag.

VKIT_LAYOUT=1 (layout QA): at every named mark and at end() the scene prints `[layout] <scene> <mark> @t: ...`
for a text outside the safe area (SAFE from the frame edge), two overlapping texts, any visible line / curve /
dashed stroke passing through a text's box (texts: Text / MarkupText / MathTex at opacity > 0.5; halo / plate copies
in the background colour and strokes under 0.15 opacity are ignored; a line drawn under a plate / card (fill opacity >= 0.85,
any colour, drawn order incl. z_index) that covers the text is hidden, a halo does not excuse a crossing), and any
visible shape or text that sticks to the heading: its top closer than HEAD_GAP (0.6) under the heading's bottom
within the heading's width (+ HEAD_GAP on each side). Each finding is printed once per scene.

Marks are absolute times (s) from the scene audio start. play_at/wait_until never go back in time:
if the previous animation overran a mark, the next one starts immediately and "[sync] ... late" is printed.
SyncScene is a MovingCameraScene: self.camera.frame can be animated (restore it before the chapter ends).
"""
import json
import os

import numpy as np
from manim import (DOWN, FadeIn, FadeOut, Group, MarkupText, MovingCameraScene, SingleStringMathTex, Text, VGroup,
                   VMobject, Wait, color_to_rgb)

from vkit.config import TIMINGS
from vkit.style import C, HEAD_GAP, Retitle, chapter_card, clear_screen, heading

LAYOUT = os.environ.get("VKIT_LAYOUT") == "1"
SAFE = 0.25                      # [layout]: a text closer than this to the frame edge is reported


class SyncScene(MovingCameraScene):
    SCENE_ID = None

    def setup(self):
        self.T = json.load(open(TIMINGS / f"{self.SCENE_ID}.json"))
        self.head = None                         # the heading line on screen (chapter title or slide heading)

    def t(self, mark):
        return mark if isinstance(mark, (int, float)) else self.T["marks"][mark]

    @property
    def now(self):
        return self.renderer.time

    def wait_until(self, mark, offset=0.0):
        if LAYOUT and isinstance(mark, str):
            layout_check(self, mark)
        dt = self.t(mark) + offset - self.now
        if dt > 1 / 120:
            self.wait(dt)
        elif dt < -0.25:
            print(f"[sync] {self.SCENE_ID}: late for {mark!r} by {-dt:.2f} s")

    def play_at(self, mark, *anims, offset=0.0, **kw):
        """NB: kw are evaluated BEFORE the wait, so never pass run_time=self.until(...) here (see until)."""
        self.wait_until(mark, offset)
        self.play(*anims, **kw)

    def until(self, mark, offset=0.0):
        """Seconds left until a mark: run_time that makes an animation end exactly at the mark.
        self.wait_until("a"); self.play(anim, run_time=self.until("b"))     # correct
        self.play_at("a", anim, run_time=self.until("b"))                   # WRONG: computed before waiting for "a"
        """
        return max(1 / 60, self.t(mark) + offset - self.now)

    def word(self, w, after=0.0):
        """Start time of the first spoken word beginning with w at/after a mark or time, for sub-mark beats:
        self.play_at(self.word("sixteen", after="result"), Indicate(n16)). Match the TTS spelling (config say)."""
        t0, w = self.t(after), w.lower()
        return next(x["start"] for x in self.T["words"] if x["start"] >= t0 - 0.01 and x["w"].lower().startswith(w))

    def chapter(self, n, title, subtitle=None, card=True):
        """Chapter start: the title becomes the screen's one heading line (top centre, see heading()) and stays
        until self.headline() swaps it. card=True: a full-screen card in the silent lead-in; its title flies into
        the heading slot, landing as the narrator starts. The card needs lead >= 3.0 s (intro 2.2 s + outro 0.8 s,
        which ends at the first word); a shorter lead squeezes the intro (warning under 1.6 s). card=False: the title
        fades in at the top during the lead (0.7 s is enough). Returns the heading (also self.head)."""
        self.head, t0 = heading(title), self.T["paragraphs"][0]["start"]
        if not card:
            self.play(FadeIn(self.head, shift=0.1 * DOWN), run_time=min(0.5, max(0.3, t0 - self.now)))
            return self.head
        cd = chapter_card(n, title, subtitle)
        intro = cd.intro()
        full, avail = intro.get_run_time(), t0 - 0.8 - self.now
        if t0 < 1.6:
            print(f"[sync] {self.SCENE_ID}: lead {t0:.1f} s is too short for a chapter card (needs 3.0 s): "
                  f"chapter(..., card=False) or a longer lead")
        self.play(intro, run_time=max(0.4, min(full, avail)))
        self.play_at(t0 - 0.8, cd.outro(self.head), run_time=0.8)
        return self.head

    def headline(self, text=None):
        """Animation that sets the one heading line: a slide heading replaces the chapter title (or the previous
        heading) in the same slot by a crossfade; None hides it (a full-screen moment, a camera move), a later
        headline(text) brings one back. Build it right before playing (play_at is fine):
        self.play_at("sr", self.headline("Moving clocks run slower"), run_time=0.8)"""
        on = self.head is not None and self.head in self.mobjects
        if text is None:
            return FadeOut(self.head) if on else Wait(0.01)
        if on:
            return Retitle(self.head, heading(text))
        self.head = heading(text)
        return FadeIn(self.head, shift=0.1 * DOWN)

    def end(self, run_time=0.8):
        """Fade out everything during the silent audio tail and stop exactly at the end of the audio."""
        self.wait_until(self.T["duration"] - run_time)
        if LAYOUT:
            layout_check(self, "end")
        self.play(clear_screen(self, run_time))
        self.finish()

    def finish(self):
        self.wait_until(self.T["duration"])


# ------------------------------------------------------------------------------------------ layout QA (VKIT_LAYOUT=1)
_BG = color_to_rgb(C.bg)
_BEZ = np.array([[(1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3] for t in np.linspace(0, 1, 5)])


def _bg(rgb):
    return np.abs(np.asarray(rgb)[:3] - _BG).max() < 0.03


def _name(m):
    s = getattr(m, "original_text", None) or getattr(m, "tex_string", None) or type(m).__name__
    s = " ".join(s.split())
    return s if len(s) <= 32 else s[:30] + "..."


def _hits(segs, box):
    """Which segments (N, 2, 2) pass through box (x0, y0, x1, y1): Liang-Barsky clipping, vectorised."""
    a, d = segs[:, 0], segs[:, 1] - segs[:, 0]
    t0, t1 = np.zeros(len(a)), np.ones(len(a))
    for p, q in ((-d[:, 0], a[:, 0] - box[0]), (d[:, 0], box[2] - a[:, 0]),
                 (-d[:, 1], a[:, 1] - box[1]), (d[:, 1], box[3] - a[:, 1])):
        with np.errstate(divide="ignore", invalid="ignore"):
            r = q / p
        t0 = np.where(p < 0, np.maximum(t0, r), t0)
        t1 = np.where(p > 0, np.minimum(t1, r), t1)
        t1 = np.where((p == 0) & (q < 0), -1.0, t1)
    return t0 <= t1


def layout_check(scene, where):
    """Print [layout] lines for the screen as it is now (see the module docstring); works on any Scene:
    layout_check(self, "end") in a demo's construct."""
    fam = []                                             # (mobject, path) in draw order

    def walk(m, path):
        if m is getattr(scene.camera, "frame", None):
            return
        fam.append((m, path))
        if not isinstance(m, (Text, MarkupText, SingleStringMathTex)):
            for sm in m.submobjects:
                walk(sm, path + ([type(m).__name__] if type(m) not in (VGroup, Group, VMobject) else []))

    for m in scene.mobjects:
        walk(m, [])
    last = {id(m): i for i, (m, _) in enumerate(fam)}     # a mobject in two groups is drawn once, at its last place
    fam = sorted((x for i, x in enumerate(fam) if last[id(x[0])] == i), key=lambda x: x[0].z_index)   # as the camera
    texts, lines, plates, shapes = [], [], [], []        # texts, lines, plates: with their draw-order index

    def box(m):
        return (*m.get_corner([-1, -1, 0])[:2], *m.get_corner([1, 1, 0])[:2])

    for i, (m, path) in enumerate(fam):
        if isinstance(m, (Text, MarkupText, SingleStringMathTex)):
            pts = m.family_members_with_points()
            if pts and not _bg(pts[0].get_fill_color().to_rgb()) and max(f.get_fill_opacity() for f in pts) > 0.5:
                texts.append((i, m, box(m)))
        elif isinstance(m, VMobject) and len(m.points) >= 4:
            nm = "/".join(path[-2:] + [type(m).__name__])
            if m.get_fill_opacity() >= 0.85:                 # an opaque plate / card: a line under it shows at <= 15 %
                plates.append((i, box(m)))
            stroke = m.get_stroke_width() > 0.3 and m.get_stroke_opacity() > 0.15 and not _bg(m.get_stroke_color().to_rgb())
            if stroke:
                p = m.points[: len(m.points) // 4 * 4].reshape(-1, 4, 3)[:, :, :2]
                q = np.einsum("tk,nkd->ntd", _BEZ, p)                          # 5 points per cubic -> 4 chords
                lines.append((i, nm, np.stack([q[:, :-1], q[:, 1:]], 2).reshape(-1, 2, 2)))
            if stroke or m.get_fill_opacity() > 0.15 and not _bg(m.get_fill_color().to_rgb()):
                shapes.append((m, nm, box(m)))               # visible shapes, for the heading clearance
    fr = getattr(scene.camera, "frame", None)                  # plain Scenes (catalogue demos) have no frame
    (cx, cy), hw, hh = (fr.get_center()[:2], fr.width / 2, fr.height / 2) if fr is not None else \
        ((0, 0), scene.camera.frame_width / 2, scene.camera.frame_height / 2)
    out = []
    for i, (ti, t, b) in enumerate(texts):
        gap = min(b[0] - (cx - hw), (cx + hw) - b[2], b[1] - (cy - hh), (cy + hh) - b[3])
        if gap < SAFE:
            out.append(f"text {_name(t)!r} {'outside the frame' if gap < 0 else f'{gap:.2f} from the frame edge'}")
        w, h = b[2] - b[0], b[3] - b[1]
        for _, t2, b2 in texts[i + 1:]:
            if min(b[2], b2[2]) - max(b[0], b2[0]) > 0.05 * min(w, b2[2] - b2[0]) and \
                    min(b[3], b2[3]) - max(b[1], b2[1]) > 0.05 * min(h, b2[3] - b2[1]):
                out.append(f"text {_name(t)!r} overlaps text {_name(t2)!r}")
        inner = (b[0] + 0.1 * w, b[1] + 0.1 * h, b[2] - 0.1 * w, b[3] - 0.1 * h)
        cover = [pi for pi, pb in plates if pi < ti and pb[0] <= inner[0] and pb[1] <= inner[1]
                 and pb[2] >= inner[2] and pb[3] >= inner[3]]         # plates under the text, over the whole box
        for li, nm, segs in lines:
            if any(pi > li for pi in cover):                         # drawn under the text's plate: hidden
                continue
            k = np.flatnonzero(_hits(segs, inner))
            if len(k):
                x, y = segs[k[0]].mean(0)
                out.append(f"text {_name(t)!r} crossed by {nm} near ({x:.1f}, {y:.1f})")
    for _, h, hb in texts:                                       # heading clearance: nothing sticks under it
        if not getattr(h, "is_heading", False):
            continue
        worst = {}
        for m, nm, b in shapes + [(t, _name(t), b) for _, t, b in texts if not getattr(t, "is_heading", False)]:
            if b[2] > hb[0] - HEAD_GAP and b[0] < hb[2] + HEAD_GAP and b[3] > hb[1] - HEAD_GAP and b[1] < hb[3]:
                worst[nm] = min(worst.get(nm, 9), hb[1] - b[3])
        for nm, g in worst.items():
            out.append(f"{nm!r} sticks to the heading {_name(h)!r} near (gap {g:.2f} < {HEAD_GAP})")
    seen, sid = scene.__dict__.setdefault("_layout_seen", set()), getattr(scene, "SCENE_ID", type(scene).__name__)
    for o in out:
        key = o.split(" near (")[0]
        if key not in seen:
            seen.add(key)
            print(f"[layout] {sid} {where} @{scene.renderer.time:.1f}: {o}")

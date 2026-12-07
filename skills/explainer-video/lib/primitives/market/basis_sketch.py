"""Schematic (not data) pair of price lines of two dependent instruments (e.g. one commodity future on two exchanges)
with a gap (basis) that closes later, by one leg, the other, or both.

    from primitives.market.basis_sketch import BasisSketch
    s = BasisSketch(("exchange A", "exchange B"), closes="both")           # or closes=0 / 1: which leg moves
    self.play(s.history(0)); self.play(s.history(1))       # solid lines up to `split` + their labels
    self.play(s.gap("basis"))                              # double arrow between the lines at the split
    self.play(s.forecast("converges"))                     # dashed continuations: the gap closes
    self.play(s.trade(1, "buy", up=True), s.trade(0, "sell", up=False))

The two lines share one smooth random walk (seed=) and differ by a constant gap until `split` (0..1 of the width);
after it the gap closes over the rest of the width. closes = "both" (each leg closes half), 0 (leg 0 moves to leg 1)
or 1 (leg 1 moves). s.at(u, i) = scene point of leg i at u in 0..1 (for your own overlays).
Parts: .lines[i] (history), .future[i] (dashed), .labels[i] / .note (in .texts once shown), .over (gap arrow, notes, trade marks).
Colours: colors=(C.orange, C.sky) by default (two venues; blue / orange is colour-blind safe). A small "schematic"
note in the corner is on by default (note=None to drop): this is a sketch, not data.

Source: an explainer film's schematic (2026-11-11), generalised for the catalogue.
"""
from vkit.diagrams import *


class BasisSketch(VGroup):
    def __init__(self, names=("", ""), colors=(C.orange, C.sky), closes="both", split=0.55, gap=0.34, width=12.0,
                 height=4.6, y=-0.9, seed=4, note="schematic"):
        super().__init__()
        rng = np.random.default_rng(seed)
        u = np.linspace(0, 1, 160)
        walk = np.cumsum(np.convolve(rng.normal(size=len(u) + 20), np.ones(21) / 21, mode="valid")) * 0.035
        walk -= walk[int(split * len(u))]
        close = np.clip((u - split) / (0.97 - split), 0, 1) ** 1.3
        up = {"both": 0.5, 0: 1.0, 1: 0.0}[closes]                # share of the gap closed by leg 0 (the upper one)
        ys = [walk + gap / 2 - gap * up * close, walk - gap / 2 + gap * (1 - up) * close]
        self.u, self.split, self.colors = u, split, colors
        self.pts = [np.stack([(u - 0.5) * width, v * height + y, 0 * u], axis=1) for v in ys]
        h, f = u <= split, u >= split
        self.lines = VGroup(*[VMobject().set_points_as_corners(p[h]).set_stroke(c, 5) for p, c in zip(self.pts, colors)])
        self.future = VGroup(*[DashedVMobject(VMobject().set_points_as_corners(p[f]), num_dashes=22, dashed_ratio=0.55)
                               .set_stroke(c, 4) for p, c in zip(self.pts, colors)])
        lab = lambda i, d, b: T(names[i], FS.label, colors[i]).next_to(self.at(0, i), d, buff=b) \
            .align_to(self.lines[0], LEFT) if names[i] else VGroup()           # no name: no label
        self.labels = VGroup(lab(0, UP, 0.3), lab(1, DOWN, 1.0))
        self.note = T(note, FS.tiny, C.dim).to_corner(DR, buff=0.6) if note else VGroup()
        self.over = VGroup()
        self.texts = VGroup()                                     # labels / note join it when shown
        self.add(self.lines, self.future, self.texts, self.over)
        for m in (*self.lines, *self.future):
            m.set_stroke(opacity=0)                               # hidden until drawn

    def at(self, u, i):
        return self.pts[i][int(round(u * (len(self.u) - 1)))]

    def _draw(self, m, run_time):
        m.set_stroke(opacity=1)
        return Create(m, run_time=run_time)

    def history(self, i, run_time=1.8):
        anims = [self._draw(self.lines[i], run_time), into(self.texts, FadeIn(self.labels[i]))]
        if i == 0 and len(self.note):
            anims.append(into(self.texts, FadeIn(self.note)))
        return step(self, *anims)

    def gap(self, label="", u=None, run_time=0.8):
        """Double arrow between the lines at u (default: the split), label left of it."""
        u = self.split if u is None else u
        ar = DoubleArrow(self.at(u, 0), self.at(u, 1), buff=0.06, color=C.text, stroke_width=4, tip_length=0.18,
                         max_tip_length_to_length_ratio=0.5)
        lab = T(label, FS.body).next_to(ar, LEFT, buff=0.25)
        return step(self, into(self.over, AnimationGroup(GrowFromCenter(ar), FadeIn(lab)), ar, lab), run_time=run_time)

    def forecast(self, note=None, run_time=2.2):
        """The dashed continuations (the gap closes); optional note under the lower future line."""
        anims = [self._draw(m, run_time) for m in self.future]
        if note:
            n = T(note, FS.label, C.dim).next_to(self.at(0.78, 1), DOWN, buff=0.9)
            anims.append(into(self.over, FadeIn(n, run_time=run_time)))
        return step(self, *anims)

    def trade(self, i, label="", up=True, u=None, color=C.text):
        """Triangle on leg i at u (default: the split): up=True = buy (points up, below the line), else sell."""
        u = self.split if u is None else u
        tri = Triangle(color=color, fill_opacity=1).scale(0.16).rotate(0 if up else PI)
        tri.move_to(self.at(u, i) + (0.28 * DOWN if up else 0.28 * UP))
        lab = T(label, FS.label, color).next_to(tri, DOWN if up else UP, buff=0.12)
        return step(self, into(self.over, AnimationGroup(FadeIn(tri, shift=0.15 * (UP if up else DOWN)), FadeIn(lab)),
                               tri, lab))

    def clear(self):
        return out(self.over, *self.over)

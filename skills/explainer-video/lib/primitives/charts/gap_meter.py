"""Gap meter: how much of the gap between two references a variant closes (0 % = baseline, 100 % = target).

    from primitives.charts.gap_meter import GapMeter
    gm = GapMeter(("small model", "large model"), gap_label="gap = 100%")
    self.play(gm.intro())                                   # track, 0 % / 100 % references, "gap" bracket
    self.play(gm.to(0.5, "distilled", C.blue))      # needle + fill move, big readout counts to "50%"
    self.play(gm.mark())                                    # persistent tick + flag "label · 55%" in a free lane below
    self.play(gm.to(-0.3, "pruned x16", C.grey))           # below zero: worse than the baseline

Values are FRACTIONS (0.5 = 50 %), shown with vkit pct(). The track spans lo..hi (default -40 % .. 130 %); the
readout follows the needle and is clamped to the frame. Space: readout + label reach ~center.y + 1.75; flags stack
downwards to ~center.y - 3 (~6 fit when center.y ~ 0.2). Parts: .track, .zone (0..100 %), .refs, .ends, .fill,
.needle / .read (after the first to()), .over. The readout is redrawn every frame of to(): never animate it yourself.

Source: transformers film, common/gapmeter.py GapMeter (2026-11-09); adapted 2026-11-11.
"""
from primitives.story.fades import crossfade_text
from vkit.charts import Num
from vkit.diagrams import *


class GapMeter(VGroup):
    TRACK_H = 0.34

    def __init__(self, ends=("baseline", "target"), lo=-0.4, hi=1.3, width=11.0, center=ORIGIN, gap_label=None):
        super().__init__()
        self.lo, self.hi = lo, hi
        cx, y = center[0], center[1]
        x = lambda v: cx - width / 2 + (v - lo) / (hi - lo) * width
        self.p0, self.p1 = VectorizedPoint([x(0), y, 0]), VectorizedPoint([x(1), y, 0])   # 0 % and 100 % (move with us)
        h = self.TRACK_H
        self.track = RoundedRectangle(width=width, height=h, corner_radius=0.08, stroke_color=C.faint, stroke_width=2,
                                      fill_color=C.panel, fill_opacity=1).move_to([cx, y, 0])
        self.zone = Rectangle(width=x(1) - x(0), height=h - 0.04, stroke_width=0, fill_color=C.grid,
                              fill_opacity=1).move_to([(x(0) + x(1)) / 2, y, 0])
        self.refs = VGroup(*[Line([x(v), y - h / 2 - 0.16, 0], [x(v), y + h / 2 + 0.16, 0], color=C.dim, stroke_width=3)
                             for v in (0, 1)])
        self.minor = VGroup(*[Line([x(v), y - h / 2, 0], [x(v), y - h / 2 + 0.1, 0], color=C.faint, stroke_width=2)
                              for v in (0.25, 0.5, 0.75)])
        self.ends = VGroup(*[T(s, FS.label, C.dim).next_to(r, DOWN, buff=0.12) for s, r in zip(ends, self.refs)])
        top = y + h / 2 + 0.3
        self.gap = VGroup()
        if gap_label:
            self.gap.add(Line([x(0), top, 0], [x(1), top, 0]), Line([x(0), top, 0], [x(0), top - 0.12, 0]),
                         Line([x(1), top, 0], [x(1), top - 0.12, 0])).set_stroke(C.dim, 2)
            self.gap.add(T(gap_label, FS.label, C.dim).next_to(self.gap, UP, buff=0.12))
        self.fill = Rectangle(width=0.001, height=h - 0.06, stroke_width=0, fill_color=C.text,
                              fill_opacity=0).move_to([x(0), y, 0])
        self.over = VGroup()
        self.v, self.lab_s, self.col, self.on = 0.0, None, C.text, False
        self.boxes = [self._box(m, 0.05) for m in self.ends]
        self.add(self.p0, self.p1, self.track, self.zone, self.fill, self.minor, self.refs, self.ends, self.over)

    # ------------------------------------------------------------------------------------------- geometry
    def x(self, v):
        a, b = self.p0.get_x(), self.p1.get_x()
        return a + np.clip(v, self.lo, self.hi) * (b - a)

    @property
    def y(self):
        return self.p0.get_y()

    @staticmethod
    def _box(m, pad=0.12):
        return (m.get_left()[0] - pad, m.get_bottom()[1] - pad, m.get_right()[0] + pad, m.get_top()[1] + pad)

    def _fill_rect(self, v, color):
        a, b = sorted((self.x(0), self.x(v)))
        return Rectangle(width=max(b - a, 0.001), height=self.TRACK_H - 0.06, stroke_width=0, fill_color=color,
                         fill_opacity=0.8).move_to([(a + b) / 2, self.y, 0])

    def _readout_x(self, x, w):
        return np.clip(x, -FW / 2 + 0.55 + w / 2, FW / 2 - 0.55 - w / 2)

    # ---------------------------------------------------------------------------------------------- steps
    def intro(self, run_time=1.4):
        parts = [FadeIn(VGroup(self.track, self.zone)), Create(self.minor), Create(self.refs), FadeIn(self.ends)]
        if len(self.gap):
            parts.append(into(self.over, FadeIn(self.gap, shift=0.1 * DOWN), self.gap))
        return step(self, *parts, lag_ratio=0.2, run_time=run_time)

    def to(self, value, label=None, color=None, run_time=1.4):
        """Needle (and the fill from 0 %) move to `value` (fraction), the readout counts, the variant label
        cross-fades. color: variant colour (fill, readout, label); default keeps the current one."""
        color = color or self.col
        v0, c0, self.v, self.col = self.v, self.col, value, color
        y, h = self.y, self.TRACK_H
        anims = [Transform(self.fill, self._fill_rect(value, color))]
        first = not self.on
        if first:
            self.on = True
            self.needle = Line([0, y - h / 2 - 0.1, 0], [0, y + h / 2 + 0.42, 0], color=C.text, stroke_width=4)
            self.needle.set_x(self.x(v0))
            self.read = Num(pct(v0), FS.title, color, edge=ORIGIN, weight=BOLD)
            self.read.place([self.x(v0), y + h / 2 + 0.62, 0])
            self.label_t = VGroup()
            anims.append(out(self.over, *[m for m in self.over if m is self.gap], run_time=0.25))
        rd, nd = self.read, self.needle

        def upd(m, a):                      # the readout re-renders every frame: no other animation may touch it
            v = v0 + (value - v0) * a
            nd.set_x(self.x(v))
            rd.set(pct(v))
            rd.place([self._readout_x(self.x(v), rd.text.width), rd.pin.get_y(), 0])
            rd.text.set_color(interpolate_color(ManimColor(c0), ManimColor(color), a))
            if first:                      # appear once the gap bracket has faded
                rd.text.set_opacity(np.clip(5 * a - 1.25, 0, 1))
                nd.set_stroke(opacity=np.clip(5 * a - 1.25, 0, 1))
        mover = UpdateFromAlphaFunc(VGroup(nd, rd), upd)
        anims.append(into(self.over, mover, nd, rd) if first else mover)
        if label != self.lab_s:
            self.lab_s = label
            new = T(label, FS.label, color) if label else VGroup()
            if label:
                w = max(new.width, T(pct(value), FS.title, weight=BOLD).width)
                new.next_to([self._readout_x(self.x(value), w), rd.pin.get_y(), 0], UP, buff=0.62)
                new.set_x(self._readout_x(self.x(value), new.width))
            old, self.label_t = self.label_t, new
            anims.append(crossfade_text(old, new, parent=self.over, run_time=run_time))
        return step(self, *anims, run_time=run_time)

    def mark(self, value=None, label=None, color=None, run_time=0.8):
        """Persistent tick on the track + a flag "label · NN %" (triangle first) in the first free lane below; the flag's triangle
        sits exactly under the tick (defaults: where the needle is now, with its label and colour)."""
        value = self.v if value is None else value
        label = self.lab_s if label is None else label
        color = color or self.col
        x, y, h = self.x(value), self.y, self.TRACK_H
        tick = Line([x, y - h / 2 - 0.06, 0], [x, y + h / 2 + 0.06, 0], color=color, stroke_width=5)
        tri = Triangle().set_stroke(width=0).set_fill(color, 1).stretch_to_fit_width(0.17).stretch_to_fit_height(0.14)
        tx = T(f"{label} · {pct(value)}" if label else pct(value), FS.small, color)
        right = x + 0.12 + tx.width < FW / 2 - 0.55
        for lane in range(10):
            yl = y - h / 2 - 0.62 - lane * 0.42
            tri.move_to([x, yl, 0])
            tx.next_to(tri, RIGHT if right else LEFT, buff=0.08).set_y(yl)
            b = self._box(VGroup(tri, tx), 0.03)
            if not any(self._hit(b, o) for o in self.boxes):
                break
        self.boxes.append(b)
        g = VGroup(tick, tri, tx)
        return step(self, into(self.over, AnimationGroup(Create(tick), FadeIn(VGroup(tri, tx), shift=0.15 * DOWN),
                                                         lag_ratio=0.3), g), run_time=run_time)

    @staticmethod
    def _hit(a, b):
        return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]

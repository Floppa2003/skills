"""Half-circle dial gauge in a card: needle and coloured arc follow a value, big readout under it (e.g. an option delta).

    from primitives.charts.dial import Dial
    d = Dial(-1, 0, -0.15, title="put delta", sub="per 1 point of the index", fmt=lambda v: fmt(v, 3))
    self.play(FadeIn(d))
    self.play(d.set(-0.20), run_time=1.5)            # needle, arc and readout move together

lo is at the left end of the arc, hi at the right end; the coloured arc runs from `zero` to the value (default: 0
if it is in [lo, hi], else lo; so a delta in [-1, 0] fills from 0 at the right, a 0..100 meter from the left). Parts: .value (ValueTracker: drive it yourself too), .box (card), .title, .sub,
.readout (Num), .needle, .fill. End labels: lo_label / hi_label (default fmt of lo / hi). color= arc + needle + card
(default C.gold); card=False drops the frame. Size: w, h (card) and r (arc radius); centre with center=.

Source: options film, scenes/ch03_hedge.py Gauge (2026-10); generalised for the catalogue 2026-11-11.
"""
from primitives.diagrams.cards import rounded_frame
from vkit.charts import Num
from vkit.diagrams import *


class Dial(VGroup):
    def __init__(self, lo, hi, value, title="", sub="", fmt=fmt, color=C.gold, lo_label=None, hi_label=None,
                 zero=None, center=ORIGIN, w=3.8, h=3.6, r=1.05, n_ticks=5, card=True):
        super().__init__()
        c = np.array(center, float)
        o = c.copy()
        self.value = ValueTracker(value)
        to_a = lambda v: PI * (hi - v) / (hi - lo)
        ang = lambda: to_a(self.value.get_value())
        a0 = to_a((0 if lo <= 0 <= hi else lo) if zero is None else zero)
        dirv = lambda a: np.array([np.cos(a), np.sin(a), 0.0])
        self.box = rounded_frame(w, h, color, fill=0.06).move_to(c) if card else VGroup()
        self.title = T(title, FS.label, C.dim).move_to(c + (h / 2 - 0.3) * UP)
        track = Arc(radius=r, start_angle=0, angle=PI, arc_center=o).set_stroke(C.faint, 8)
        ticks = VGroup(*[Line(o + (r - 0.15) * dirv(a), o + (r + 0.15) * dirv(a)).set_stroke(C.dim, 2.5)
                         for a in np.linspace(0, PI, n_ticks)])
        ends = VGroup(T(fmt(hi) if hi_label is None else hi_label, FS.small, C.dim).next_to(o + (r + 0.15) * RIGHT, RIGHT, 0.1),
                      T(fmt(lo) if lo_label is None else lo_label, FS.small, C.dim).next_to(o + (r + 0.15) * LEFT, LEFT, 0.1))
        self.fill = always_redraw(lambda: Arc(radius=r, start_angle=a0, angle=ang() - a0 or 1e-3, arc_center=o)
                                  .set_stroke(color, 8))
        self.needle = always_redraw(lambda: Line(o, o + 0.88 * r * dirv(ang())).set_stroke(color, 5))
        pivot = Dot(o, radius=0.09, color=color)
        self.readout = Num(fmt(value), FS.title, C.text, ORIGIN)
        self.readout.place(o + 0.95 * DOWN)                     # baseline point
        self.readout.add_updater(lambda m: m.set(fmt(self.value.get_value())))
        self.sub = T(sub, FS.small, C.dim).move_to(c + (h / 2 - 0.32) * DOWN)
        self.add(self.box, self.title, track, ticks, ends, self.fill, self.needle, pivot, self.readout, self.sub)

    def set(self, v, run_time=1.0):
        return self.value.animate(run_time=run_time).set_value(v)

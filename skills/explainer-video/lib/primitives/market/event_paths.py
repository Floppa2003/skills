"""Event study chart: mean price paths of several instruments around an event (t = 0, e.g. a large trade on one
venue), drawn piece by piece, with a move-size arrow, travel-time arrows ("the move reaches exchange B after 30 ms")
and a marked point.

    from primitives.market.event_paths import EventPaths
    ep = EventPaths(tau, {"exchange A": (a, C.orange), "exchange B": (b, C.sky)},
                    x_range=(-50, 150), y_range=(-4.2, 1.0), x_ticks=[(-50, "−50 ms"), (0, "trade on A"), (150, "+150 ms")],
                    y_ticks=[-3, -2, -1, 0], y_label="mean mid, bps")
    self.play(ep.intro())
    self.play(ep.draw("exchange A", -50, 0), ep.draw("exchange B", -50, 0), run_time=2, rate_func=linear)
    self.play(ep.draw("exchange A", 0, 30))
    self.play(ep.move(-10, 0.3, -2.7, "−3.0 bps", C.orange, guide=20))         # vertical double arrow + label
    self.play(ep.latency(1, 31, -3.3, "A → B: 30 ms", C.orange, note="fibre"))
    self.play(ep.latency(1, 23, -3.8, "light in vacuum: 22 ms", C.purple, dashed=True))
    self.play(ep.mark(31, 0.1, "B catches up"))

Data: tau (x, e.g. ms from the event) and one y array per series (e.g. mean mid in bps from a baseline, averaged
over all events); draw(name, a, b) reveals the part a <= tau <= b, so a story can show one instrument move first and
the other catch up later. All coordinates of the overlays are DATA coordinates (ep.c2p(x, y) for your own).
Parts: .plot (vkit Plot), .event (dashed vertical at event_x; name it with an x tick), .legend, .curves (drawn
pieces), .over (overlays); show_legend=False for one series. More overlays: note(text, x, y), level(x0, x1, y, label), gap_area(name, a, b, y).
Colours: one per series, given with its data; what they mean is the project's choice: duplicate it by labels and
dash (dashed = a hidden / theoretical path), never by red vs green.

Source: an explainer film's event-study chart (2026-11-11), generalised for the catalogue.
"""
from vkit.charts import *
from vkit.diagrams import *


class EventPaths(VGroup):
    def __init__(self, tau, series, x_range, y_range, x_ticks=(), y_ticks=None, y_label=None, y_fmt=None,
                 event_x=0.0, legend_at=None, show_legend=True, width=10.6, height=4.4, line_width=5):
        super().__init__()
        self.tau, self.lw = np.asarray(tau, float), line_width
        self.series = {k: (np.asarray(y, float), c) for k, (y, c) in series.items()}
        self.plot = Plot(x_range, y_range, width=width, height=height, x_ticks=x_ticks, y_ticks=y_ticks,
                         y_label=y_label, y_fmt=y_fmt)
        self.plot.move_to([0, (CONTENT_TOP + CONTENT_BOTTOM) / 2 - 0.2, 0])
        y0, y1 = y_range
        self.event = VGroup(DashedLine(self.c2p(event_x, y0), self.c2p(event_x, y1), dash_length=0.1)
                            .set_stroke(C.text, 2))
        self.legend = legend([(k, c) for k, (_, c) in self.series.items()], direction=DOWN, line=True) if show_legend \
            else VGroup()                                # show_legend=False: one series named by the axis label
        self.legend.move_to(self.c2p(*legend_at) if legend_at else self.plot.axes.get_corner(DR) + [-1.6, 1.3, 0])
        self.curves, self.over = VGroup(), VGroup()
        self.add(self.plot, self.event, self.legend, self.curves, self.over)

    def c2p(self, x, y):
        return self.plot.c2p(x, y)

    def intro(self, run_time=1.0):
        return step(self, FadeIn(self.plot), FadeIn(self.event), FadeIn(self.legend), run_time=run_time)

    def piece(self, name, a, b):
        """Polyline of series `name` between x = a and x = b (a mobject; draw() animates it)."""
        y, c = self.series[name]
        m = (self.tau >= a) & (self.tau <= b)
        return VMobject().set_points_as_corners(self.c2p(self.tau[m], y[m])).set_stroke(c, self.lw)

    def draw(self, name, a, b, run_time=1.5, rate_func=smooth):
        p = self.piece(name, a, b)
        return step(self, into(self.curves, Create(p, rate_func=rate_func)), run_time=run_time)

    def move(self, x, y0, y1, label, color=C.text, guide=None, side=LEFT):
        """Vertical double arrow at x from y0 to y1 with a label on `side`; guide=x2: dashed level line at y1 to x2."""
        ar = DoubleArrow(self.c2p(x, y0), self.c2p(x, y1), buff=0, color=color, stroke_width=4, tip_length=0.2,
                         max_tip_length_to_length_ratio=0.2)
        lab = T(label, FS.body, color).next_to(ar, side, buff=0.2)
        parts = [GrowFromCenter(ar), FadeIn(lab)]
        mobs = [ar, lab]
        if guide is not None:
            g = DashedLine(self.c2p(x, y1), self.c2p(guide, y1), dash_length=0.08).set_stroke(color, 2)
            parts.append(Create(g)), mobs.append(g)
        return step(self, into(self.over, AnimationGroup(*parts), *mobs))

    def latency(self, x0, x1, y, label, color=C.text, dashed=False, note=None):
        """Horizontal arrow x0 -> x1 at height y (e.g. a move leaves one venue, arrives at another): label on the left
        (on the right if it would cross the y axis), optional note on the right; dashed=True for other / hidden
        participants."""
        a, b = self.c2p(x0, y), self.c2p(x1, y)
        if dashed:
            tip = Triangle().set_stroke(width=0).set_fill(color, 1).scale(0.09).rotate(-PI / 2)
            ar = VGroup(DashedLine(a, b - [0.08, 0, 0], dash_length=0.1).set_stroke(color, 4), tip.move_to(b))
            grow = Succession(Create(ar[0]), FadeIn(ar[1], run_time=0.15))
        else:
            ar = arrow(a, b, color, 4, buff=0)
            grow = GrowArrow(ar)
        lab = T(label, FS.label, color).next_to(ar, LEFT, buff=0.2)
        if lab.get_left()[0] < self.plot.axes.get_left()[0] + 0.15:     # would cross the y axis: right of the arrow
            lab.next_to(ar, RIGHT, buff=0.2)
        mobs, anims = [ar, lab], [grow, FadeIn(lab)]
        if note:
            n = T(note, FS.label, color).next_to(VGroup(ar, lab), RIGHT, buff=0.2)
            mobs.append(n), anims.append(FadeIn(n, shift=0.1 * RIGHT))
        return step(self, into(self.over, AnimationGroup(*anims), *mobs))

    def mark(self, x, y, label=None, color=C.text, flash=C.yellow, label_at=None):
        """Dot at (x, y) with a flash and an optional label (at label_at = data point, default above right)."""
        d = Dot(self.c2p(x, y), radius=0.11, color=color)
        mobs, anims = [d], [FadeIn(d, scale=2.5), Flash(d, color=flash, flash_radius=0.4)]
        if label:
            lab = T(label, FS.label, color)
            lab.move_to(self.c2p(*label_at)) if label_at else lab.next_to(d, UR, buff=0.15)
            mobs.append(lab), anims.append(FadeIn(lab))
        return step(self, into(self.over, AnimationGroup(*anims), *mobs))

    def note(self, text, x, y, color=C.text):
        t = T(text, FS.label, color).move_to(self.c2p(x, y))
        return step(self, into(self.over, FadeIn(t)))

    def level(self, x0, x1, y, label=None, color=C.text):
        """Dashed horizontal reference (e.g. 'price at the event') from x0 to x1 at y, label above its end."""
        ln = DashedLine(self.c2p(x0, y), self.c2p(x1, y), dash_length=0.12).set_stroke(color, 2.5)
        mobs, anims = [ln], [Create(ln)]
        if label:
            lab = T(label, FS.label, color).next_to(self.c2p(x1, y), UL, buff=0.12)
            mobs.append(lab), anims.append(FadeIn(lab))
        return step(self, into(self.over, AnimationGroup(*anims), *mobs))

    def gap_area(self, name, a, b, y, color=None, opacity=0.22):
        """Shaded area between series `name` and the level y for a <= x <= b (e.g. the drift after the event)."""
        s, c = self.series[name]
        m = (self.tau >= a) & (self.tau <= b)
        poly = Polygon(*self.c2p(self.tau[m], s[m]), self.c2p(b, y), self.c2p(a, y), stroke_width=0,
                       fill_color=color or c, fill_opacity=opacity)
        return step(self, into(self.over, FadeIn(poly)))

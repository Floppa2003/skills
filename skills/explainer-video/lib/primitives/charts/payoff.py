"""Option payoff diagram: result at expiry vs the underlying price, strikes, premium line, tinted gain / loss areas.

    from primitives.charts.payoff import Payoff, option_payoff
    x = np.linspace(500, 1900, 300)
    p = Payoff(x, option_payoff(x, [(+1, "put", 1000)], premium=30), strike=1000, premium=30,
               x_range=(500, 1900), y_range=(-100, 450), x_label="price at expiry", y_label="result, points")
    self.play(p.intro()); self.play(p.draw()); self.play(p.tint())

option_payoff(x, legs, premium=0): legs = [(qty, "call" | "put", strike), ...] (qty < 0 = sold), minus the premium paid.
Parts: .plot (vkit Plot), .line (hidden until draw(); for a static chart: p.line.set_stroke(opacity=1)), .strike
(dashed verticals, one per strike), .prem (dashed horizontal at -premium), .areas (gain / loss fills, hidden until
tint()). p.c2p(x, y) for annotations. Colours: color= (line + strikes, default C.gold), colors= (gain, loss) fills,
default (C.gain, C.loss) = sky / orange (colour-blind safe; the sign is also given by the position above / below 0).

Source: options film, common/v3.py Payoff (2026-10); adapted for the catalogue 2026-11-11.
"""
from vkit.charts import *
from vkit.diagrams import *


def option_payoff(x, legs, premium=0.0):
    x = np.asarray(x, float)
    y = sum(q * np.maximum(x - k if kind == "call" else k - x, 0) for q, kind, k in legs)
    return y - premium


class Payoff(VGroup):
    def __init__(self, x, y, strike=None, x_range=(0, 1), y_range=(0, 1), x_ticks=(), y_ticks=None, x_label=None,
                 y_label=None, premium=None, width=10.0, height=4.2, color=C.gold, colors=(C.gain, C.loss), y_fmt=None):
        super().__init__()
        self.plot = Plot(x_range, y_range, width=width, height=height, x_ticks=x_ticks, y_ticks=y_ticks,
                         x_label=x_label, y_label=y_label, y_fmt=y_fmt)
        self.plot.move_to([0, (CONTENT_TOP + CONTENT_BOTTOM) / 2 - 0.3, 0])
        x, y = np.asarray(x, float), np.asarray(y, float)
        self.x, self.y = x, y
        self.line = VMobject().set_points_as_corners(self.c2p(x, y)).set_stroke(color, 5, opacity=0)
        self.strike = VGroup(*[DashedLine(self.c2p(k, y_range[0]), self.c2p(k, y_range[1]), dash_length=0.12)
                               .set_stroke(color, 2, 0.8) for k in np.atleast_1d([] if strike is None else strike)])
        self.prem = VGroup(*[DashedLine(self.c2p(x_range[0], -premium), self.c2p(x_range[1], -premium),
                                        dash_length=0.1).set_stroke(C.dim, 2, 0.7) for _ in [premium] if premium])
        self.areas = VGroup()
        for sgn, col in zip((1, -1), colors):
            yy = np.where(sgn * y > 0, y, 0.0)
            if np.any(yy != 0):
                pts = np.r_[self.c2p(x, np.zeros_like(x)), self.c2p(x[::-1], yy[::-1])]
                self.areas.add(Polygon(*pts, stroke_width=0, fill_color=col, fill_opacity=0))
        self.add(self.plot, self.areas, self.prem, self.strike, self.line)

    def c2p(self, x, y):
        return self.plot.c2p(x, y)

    def intro(self):
        return step(self, self.plot.intro(), *[Create(m) for m in (*self.strike, *self.prem)])

    def draw(self, run_time=1.6):
        self.line.set_stroke(opacity=1)          # hidden until drawn; Create starts from an empty path
        return step(self, Create(self.line, run_time=run_time))

    def tint(self, opacity=0.22):
        return step(self, *[a.animate.set_fill(opacity=opacity) for a in self.areas])

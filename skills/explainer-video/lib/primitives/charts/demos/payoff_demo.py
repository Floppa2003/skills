"""Demo: a bought put (strike, premium, tinted areas), then a butterfly with three strikes."""
from primitives.charts.payoff import Payoff, option_payoff
from vkit.charts import *

PREVIEW = [4.6, 99]


class PayoffDemo(Scene):
    def construct(self):
        x = np.linspace(500, 1900, 401)
        ticks = [(v, fmt(v)) for v in (600, 1000, 1400, 1800)]
        p = Payoff(x, option_payoff(x, [(1, "put", 1000)], premium=30), strike=1000, premium=30,
                   x_range=(500, 1900), y_range=(-100, 450), x_ticks=ticks, y_ticks=[0, 200, 400],
                   x_label="underlying at expiry", y_label="buyer's result, points")
        h = heading("Put, strike 1,000")
        self.play(FadeIn(h), p.intro())
        self.play(p.draw())
        self.play(p.tint())
        self.wait(0.6)
        k = [900, 1100, 1300]
        b = Payoff(x, option_payoff(x, [(1, "call", k[0]), (-2, "call", k[1]), (1, "call", k[2])]), strike=k,
                   x_range=(500, 1900), y_range=(-50, 250), x_ticks=[(v, fmt(v)) for v in k], y_ticks=[0, 100, 200],
                   x_label="underlying at expiry", y_label="payout, points").shift(0.15 * DOWN)   # HEAD_GAP under the heading
        self.play(FadeOut(p), Transform(h, heading("Butterfly: +1 / −2 / +1 calls")))
        self.play(b.intro())
        self.play(b.draw(), run_time=1.2)
        self.play(b.tint())
        self.wait(0.5)

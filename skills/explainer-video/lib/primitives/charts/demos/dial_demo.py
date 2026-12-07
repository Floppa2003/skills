"""Demo: a put delta dial moves as the price falls and comes back; a second dial without a card."""
from primitives.charts.dial import Dial
from vkit.diagrams import *

PREVIEW = [99]


class DialDemo(Scene):
    def construct(self):
        f3 = lambda v: fmt(v, 3)
        d = Dial(-1, 0, -0.15, title="put delta", sub="per 1 point of the index", fmt=f3, lo_label="−1", hi_label="0",
                 center=[-2.6, 0, 0])
        e = Dial(0, 100, 35, title="fill rate, %", fmt=lambda v: fmt(v), color=C.sky, center=[2.6, 0, 0])
        self.play(FadeIn(d), FadeIn(e))
        self.play(d.set(-0.20, run_time=1.2), e.set(80, run_time=1.2))
        self.play(d.set(-0.17, run_time=0.8))
        self.wait(0.5)

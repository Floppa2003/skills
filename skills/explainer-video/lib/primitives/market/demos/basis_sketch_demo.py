"""Demo: one commodity future on two exchanges, the basis between them; it converges; a convergence trade buys the
cheap leg and sells the dear one."""
from primitives.market.basis_sketch import BasisSketch
from vkit.diagrams import *

PREVIEW = [3.8, 99]


class BasisSketchDemo(Scene):
    def construct(self):
        s = BasisSketch(("exchange A", "exchange B"))
        self.play(s.history(0), run_time=1.4)
        self.play(s.history(1), run_time=1.4)
        self.play(s.gap("basis"))
        self.wait(0.3)
        h = heading("The basis converges")
        self.play(FadeIn(h), s.clear(), run_time=0.4)
        self.play(s.forecast("converges"), run_time=1.6)
        self.play(s.trade(1, "buy", up=True), s.trade(0, "sell", up=False), run_time=0.7)
        self.wait(0.6)

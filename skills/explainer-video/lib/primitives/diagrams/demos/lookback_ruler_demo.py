"""Demo: how far back two models look on a log time axis; one look-back grows; then the honest linear scale."""
from primitives.diagrams.lookback_ruler import LookbackRuler
from vkit.diagrams import *

PREVIEW = [6.5, 99]


class LookbackRulerDemo(Scene):
    def construct(self):
        tr = LookbackRuler(t_max=1800, log=True)
        self.play(tr.intro())
        self.play(tr.bracket(0, 2, "sequence model ≈ 2 s", C.sky))
        self.play(tr.bracket(0, 1200, "rolling features: up to 20 min", C.orange, lane=1))
        self.play(tr.grow(0, 30, "512 events ≈ 30 s"))
        self.play(tr.cells([0.5, 0.5, 1, 1, 2, 2, 4, 4, 8, 8, 16, 16, 32, 32], C.purple, "summary blocks", lane=2))
        self.wait(0.5)
        self.play(tr.rescale(log=False))
        self.wait(0.5)

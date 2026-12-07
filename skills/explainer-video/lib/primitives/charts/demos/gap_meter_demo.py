"""Demo: variants move the needle between a short-context baseline and a long-context target; marks stay."""
from primitives.charts.gap_meter import GapMeter
from vkit.diagrams import *

PREVIEW = [2.9, 99]


class GapMeterDemo(Scene):
    def construct(self):
        gm = GapMeter(("small model", "large model"), gap_label="gap = 100%", center=UP * 0.6)
        self.play(gm.intro())
        self.play(gm.to(0.5, "distilled", C.blue))
        self.play(gm.mark())
        self.play(gm.to(0.6, "distilled + tuned", C.text))
        self.play(gm.mark())
        self.play(gm.to(-0.3, "pruned x16", C.grey))
        self.play(gm.mark())
        self.play(gm.to(1.1, "+ more data", C.yellow))
        self.play(gm.mark())
        self.wait(0.5)

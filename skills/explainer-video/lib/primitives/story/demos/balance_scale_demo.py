"""Demo: the scale tips to one side, then the other, levels, and both pans rise together."""
from primitives.story.balance_scale import BalanceScale
from vkit.style import *

PREVIEW = [2.4, 99]


class BalanceScaleDemo(Scene):
    def construct(self):
        s = BalanceScale("cheaper", "quality", "coins", "target", left_color=C.sky, right_color=C.orange).shift(0.6 * DOWN)
        self.play(s.intro())
        self.play(s.tip(-14))
        self.play(s.tip(10))
        self.play(s.tip(0))
        self.play(s.lift(0.8))
        self.wait(0.5)

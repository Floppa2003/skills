"""Demo: two radio telescopes, a far quasar, a plane wavefront that reaches one of them first; the extra path c·τ and
the geometry c·τ = B·cos θ."""
from primitives.physics.wavefront_baseline import WavefrontBaseline
from primitives.core.look import *

PREVIEW = [3.0, 99]


class WavefrontBaselineDemo(Scene):
    def construct(self):
        wb = WavefrontBaseline(x1=-3.6, x2=3.2, y=-2.0, angle=125)
        self.play(wb.intro("telescope 1", "telescope 2"))
        self.play(wb.source("quasar"))
        self.play(wb.wave(run_time=3.0))
        self.play(wb.extra("c·τ"))
        self.play(wb.triangle("B"))
        self.play(FadeIn(formula_box(r"c\,\tau = B\cos\theta").to_corner(UR, buff=0.6)))
        self.wait(0.6)

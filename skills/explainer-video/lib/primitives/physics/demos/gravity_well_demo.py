"""Demo: the Earth's gravity well, a clock on the ground deep in it and a clock on a GPS orbit higher up; the higher
clock runs faster."""
from primitives.physics.gravity_well import GravityWell
from primitives.core.look import *

PREVIEW = [99]


class GravityWellDemo(Scene):
    def construct(self):
        gw = GravityWell(x_range=(1, 5), ticks=[(1, "surface"), (4.16, "GPS orbit")],
                         x_label="distance from the Earth's centre", y_label="gravitational potential")
        self.play(FadeIn(heading("Deeper in the field, time runs slower")), gw.intro())
        self.play(gw.clock("g", 1.0, "ground", C.sky, side=LEFT), gw.clock("s", 4.16, "satellite", C.orange))
        self.play(gw.gap("g", "s", "potential\ndifference"))
        self.play(gw.tick({"g": 1.0, "s": 1.25}, run_time=2.5))
        self.wait(0.4)

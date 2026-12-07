"""Demo: two badges appear, one changes its value and collects notes."""
from primitives._template.value_badge import ValueBadge
from vkit.charts import *

PREVIEW = [1.2, 99]           # seconds of demo time; past the end = the last frame


class ValueBadgeDemo(Scene):
    def construct(self):
        a = ValueBadge("fill rate", pct(0.42), color=C.sky).shift(2.5 * LEFT + UP)
        b = ValueBadge("latency", dur(1.5e-3, 1), color=C.orange).shift(2.5 * RIGHT + UP)
        self.play(a.intro(), b.intro())
        self.play(a.change(pct(0.57)))
        self.play(a.note("after the fix"))
        self.play(a.note("same day", C.dim))
        self.play(b.change(dur(0.4e-3, 1)))
        self.wait(0.5)

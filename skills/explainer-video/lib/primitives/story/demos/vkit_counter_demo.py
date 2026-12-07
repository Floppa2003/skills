"""Big number that counts up to its value (prefix / suffix on the same baseline), e.g. a hero number on its word.

    from vkit.charts import counter
    c = counter(87.3, fmt=lambda v: fmt(v, 1) + L["pct"], size=120); self.play(c.count(run_time=2))
    c = counter(218516, suffix="tests per day"); self.play(c.count()); self.play(c.count(250000))

Source: vkit/charts.py (Counter, counter), from the order-matching film kit.
"""
from vkit.charts import *


class VkitCounterDemo(Scene):
    def construct(self):
        a = counter(87.3, fmt=lambda v: fmt(v, 1) + L["pct"], size=120).shift(UP)
        b = counter(218516, suffix="tests per day", size=FS.title, color=C.sky).shift(1.6 * DOWN)
        self.play(a.count(run_time=2))
        self.play(b.count(run_time=1.5))
        self.wait(0.5)

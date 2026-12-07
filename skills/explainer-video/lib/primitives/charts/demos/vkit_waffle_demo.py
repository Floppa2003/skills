"""10x10 waffle grid coloured by category with a legend of shares (alternative to a stacked bar).

    from vkit.charts import waffle
    w = waffle([58.5, 22.1, 9.4, 10], ["compute", "network", "disk", "other"], [C.blue, C.orange, C.sand, C.grey])
    self.play(w.intro()); self.play(w.fill(0)); self.play(w.fill_all())

Source: vkit/charts.py (Waffle, waffle), from the order-matching film kit.
"""
from vkit.charts import *


class VkitWaffleDemo(Scene):
    def construct(self):
        w = waffle([58.5, 22.1, 9.4, 10], ["compute", "network", "disk", "other"], [C.blue, C.orange, C.sand, C.grey])
        self.play(w.intro())
        self.play(w.fill(0))
        self.play(w.fill_all(run_time=2))
        self.wait(0.5)

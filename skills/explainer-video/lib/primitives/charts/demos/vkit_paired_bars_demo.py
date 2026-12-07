"""Two series of bars side by side per category (e.g. share of runs vs share of cost), grown one series at a time.

    from vkit.charts import paired_bars
    pb = paired_bars([0.6, 0.3, 0.1], [0.1, 0.3, 0.6], ["small", "medium", "large"], ("runs", "cost"), fmt=pct)
    self.play(pb.grow(0)); self.play(pb.grow(1))

Source: vkit/charts.py (paired_bars), from the order-matching film kit.
"""
from vkit.charts import *


class VkitPairedBarsDemo(Scene):
    def construct(self):
        pb = paired_bars([0.62, 0.27, 0.11], [0.08, 0.31, 0.61], ["small", "medium", "large"], ("runs", "cost"),
                         fmt=pct)
        self.play(pb.grow(0))
        self.play(pb.grow(1))
        self.wait(0.5)

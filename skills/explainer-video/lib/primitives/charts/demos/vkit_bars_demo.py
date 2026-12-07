"""Bar chart (vertical or horizontal, one or several series) that grows, morphs to new values and highlights a bar.

    from vkit.charts import bars, paired_bars
    b = bars([0.94, 0.71, 0.38], ["< 1 min", "1-10 min", "> 1 h"], fmt=pct, colors=C.sky, caption="pass rate")
    self.play(b.grow()); self.play(b.morph([0.1, 0.3, 0.6], caption="share of compute")); self.play(b.highlight(2))
    pb = paired_bars(a, b, labels, ("runs", "cost"), fmt=pct); self.play(pb.grow(0)); self.play(pb.grow(1))

Source: vkit/charts.py (Bars, bars, paired_bars), from the order-matching film kit.
"""
from vkit.charts import *

PREVIEW = [2.5, 99]


class VkitBarsDemo(Scene):
    def construct(self):
        b = bars([0.94, 0.71, 0.38, 0.12], ["< 1 min", "1–10 min", "10–60 min", "> 1 h"], fmt=pct, colors=C.sky,
                 caption="pass rate")
        self.play(b.grow())
        self.wait(0.8)
        self.play(b.morph([0.03, 0.12, 0.30, 0.55], caption="share of compute"))
        self.play(b.highlight(3, color=C.orange))
        self.wait(0.5)

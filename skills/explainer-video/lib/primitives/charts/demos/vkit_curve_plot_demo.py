"""Profile over labelled points that morphs between snapshots (ghost of the old one) with a change panel below.

    from vkit.charts import curve_plot
    cp = curve_plot([1, 2, 3, 4], [before, after], ["1B", "7B", "70B", "400B"], change=True, caption="v1")
    self.play(cp.draw()); self.play(cp.morph(1, caption="v2", ghost=True))

Source: vkit/charts.py (CurvePlot, curve_plot), from the order-matching film kit.
"""
from vkit.charts import *

PREVIEW = [2.0, 99]


class VkitCurvePlotDemo(Scene):
    def construct(self):
        cp = curve_plot([1, 2, 3, 4, 5], [[0.31, 0.42, 0.55, 0.61, 0.64], [0.35, 0.51, 0.68, 0.79, 0.83]],
                        ["1B", "7B", "70B", "400B", "1T"], change=True, caption="before", y_fmt=pct, chg_scale=100,
                        y_label="pass rate")
        self.play(cp.draw())
        self.play(cp.morph(1, caption="after", ghost=True), run_time=2)
        self.wait(0.5)

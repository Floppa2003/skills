"""Multi-series line chart (lin / log x, optional confidence bands), end labels de-overlapped, draw and focus steps.

    from vkit.charts import line_chart
    lc = line_chart({"small": (x, y1), "large": (x, y2, lo, hi)}, log_x=True, x_ticks=[(v, str(v)) for v in x],
                    y_fmt=pct, colors=[C.sky, C.orange], x_label="attempts per task")
    self.play(lc.intro()); self.play(lc.draw("small")); self.play(lc.draw("large")); self.play(lc.focus("large"))

Source: vkit/charts.py (LineChart, line_chart, Plot), from the order-matching film kit.
"""
from vkit.charts import *

PREVIEW = [3.0, 99]


class VkitLineChartDemo(Scene):
    def construct(self):
        x = np.array([1, 2, 4, 8, 16, 32, 64])
        y1 = np.array([0.52, 0.64, 0.74, 0.82, 0.87, 0.89, 0.90])
        y2 = np.array([0.40, 0.47, 0.55, 0.61, 0.66, 0.69, 0.71])
        lc = line_chart({"model A": (x, y1), "model B": (x, y2, y2 - 0.05, y2 + 0.05)}, log_x=True,
                        x_ticks=[(v, str(v)) for v in x], y_range=(0.3, 1.0), y_ticks=[0.4, 0.6, 0.8, 1.0], y_fmt=pct,
                        x_label="attempts per task", colors=[C.sky, C.orange])
        self.play(lc.intro())
        self.play(lc.draw("model A"))
        self.play(lc.draw("model B"))
        self.play(lc.focus("model B"))
        self.wait(0.5)

"""Pre-binned histogram on a log (or lin) x axis with a shaded region and a quantile marker.

    from vkit.charts import histogram
    h = histogram(edges, counts, x_ticks=[(1, dur(1e-6)), (1e3, dur(1e-3)), (1e6, dur(1))], color=C.blue)
    self.play(h.grow()); self.play(h.marker(h.quantile(0.5), "median")); self.play(h.region(1, 100, C.yellow, "fast"))

Source: vkit/charts.py (Histogram, histogram), from the order-matching film kit.
"""
from vkit.charts import *

PREVIEW = [2.0, 99]


class VkitHistogramDemo(Scene):
    def construct(self):
        x = np.random.default_rng(1).lognormal(np.log(2e3), 1.3, 20000)       # latencies, µs
        edges = np.logspace(0, 6, 37)
        counts, _ = np.histogram(x, edges)
        h = histogram(edges, counts, x_ticks=[(1, dur(1e-6)), (1e3, dur(1e-3)), (1e6, dur(1))], x_range=(1, 1e6),
                      color=C.blue, x_label="latency")
        self.play(h.grow())
        self.play(h.marker(h.quantile(0.5), "median " + dur(np.median(x) * 1e-6, 1)))
        self.play(h.region(1, 300, C.yellow, pct((x < 300).mean()) + " under 300 µs"))
        self.wait(0.5)

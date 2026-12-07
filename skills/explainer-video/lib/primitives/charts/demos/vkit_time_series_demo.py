"""Line over time revealed by a cursor (dot on the tip, live readout) with dashed, labelled event lines.

    from vkit.charts import time_series
    ts = time_series(t, y, t_ticks=[(0, "14:00"), (1800, "14:30")], events=[(0, "release"), (1800, "rollback")],
                     y_label="latency, ms", readout=lambda v: fmt(v, 1) + " ms")
    self.play(ts.intro()); self.play(ts.show_events(0)); self.play(ts.reveal(1800, run_time=6))

Source: vkit/charts.py (TimeSeries, time_series), from the order-matching film kit.
"""
from vkit.charts import *

PREVIEW = [3.0, 99]


class VkitTimeSeriesDemo(Scene):
    def construct(self):
        t = np.arange(-1800, 3601, 10.0)
        y = 20 + 3 * np.sin(t / 400) + np.where(t > 0, 25 * np.exp(-np.clip(t, 0, None) / 900), 0)
        y += np.random.default_rng(2).normal(0, 0.8, len(t))
        ts = time_series(t, y, t_ticks=[(-1800, "13:30"), (0, "14:00"), (1800, "14:30"), (3600, "15:00")],
                         events=[(0, "release"), (1800, "rollback")], y_label="latency, ms",
                         readout=lambda v: fmt(v, 1) + " ms")
        self.play(ts.intro())
        self.play(ts.show_events(0))
        self.play(ts.reveal(1800, run_time=3))
        self.play(ts.show_events(1))
        self.play(ts.reveal(3600, run_time=2))
        self.wait(0.5)

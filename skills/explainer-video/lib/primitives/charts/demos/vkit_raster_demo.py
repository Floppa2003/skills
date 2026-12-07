"""Event raster ("rain"): one row per entity, dots pop as a cursor passes; shares its time with a clock + slow-mo badge.

    from vkit.charts import raster, clock, slowmo
    r = raster(t, rows, sizes, flag, order=["w1", "w2", None, "db"], t_range=(0, 3), colors=(C.gain, C.loss))
    ck = clock("13:59:59.500", tz="UTC", tracker=r.t)
    self.play(r.intro(), FadeIn(ck)); self.play(r.reveal(3, run_time=10))

Source: vkit/charts.py (Raster, raster, clock, slowmo), from the order-matching film kit.
"""
from vkit.charts import *

PREVIEW = [2.0, 99]


class VkitRasterDemo(Scene):
    def construct(self):
        g = np.random.default_rng(3)
        n = 160
        t, rows = np.sort(g.uniform(0, 3, n)), g.choice(["a", "b", "c", "d"], n)
        r = raster(t, rows, g.lognormal(0, 0.8, n), g.random(n) < 0.5, order=["a", "b", None, "c", "d"],
                   labels=["agent 1", "agent 2", None, "venue A", "venue B"], t_range=(0, 3),
                   t_ticks=[(0, "0"), (1, dur(1)), (2, dur(2)), (3, dur(3))])
        ck = clock("13:59:59.000", tz="UTC", tracker=r.t).to_corner(UR, buff=0.5)
        sm = slowmo(100).next_to(ck, DOWN, buff=0.15).align_to(ck, RIGHT)
        self.play(r.intro(), FadeIn(ck), FadeIn(sm))
        self.play(r.reveal(3, run_time=4))
        self.wait(0.5)

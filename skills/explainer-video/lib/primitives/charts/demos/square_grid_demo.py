"""Demo: 4,500 quoted books as two grids; 3,000 quotes vanish in a diagonal sweep, then most come back."""
from primitives.charts.square_grid import SquareGrid
from vkit.charts import *

PREVIEW = [1.8, 3.4]


class SquareGridDemo(Scene):
    def construct(self):
        a = SquareGrid(1500, cols=37, center=[-4.25, 0.1, 0])
        b = SquareGrid(3000, cols=77, center=[1.85, 0.1, 0])
        la = T("single options", FS.label).next_to(a.outline(), DOWN, buff=0.25)
        lb = T("option packages", FS.label).next_to(b.outline(), DOWN, buff=0.25).align_to(la, UP)
        n = Num(fmt(a.n_lit() + b.n_lit()), FS.body, C.text, LEFT)
        cap = T("books with a two-sided quote:", FS.label, C.dim)
        row = VGroup(cap, n).arrange(RIGHT, buff=0.2).move_to([0, 3.2, 0])
        n.add_updater(lambda m: m.set(fmt(a.n_lit() + b.n_lit())))
        self.add(row)
        self.play(a.reveal(), b.reveal(), FadeIn(la), FadeIn(lb))
        rng = np.random.default_rng(1)
        oa = np.argsort(a.cx - 0.5 * a.cy + rng.uniform(0, 1, a.n))
        ob = np.argsort(b.cx - 0.5 * b.cy + rng.uniform(0, 1, b.n))
        self.play(a.switch(oa[:1400]), b.switch(ob[:2900]), run_time=1.2)
        self.wait(0.3)
        self.play(a.switch(rng.permutation(oa[:1400])[:900], on=True), b.switch(rng.permutation(ob[:2900])[:1800], on=True),
                  run_time=2.0)
        self.wait(0.5)

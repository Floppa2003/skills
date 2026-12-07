"""Demo: the textbook pro-rata example plus a 3-lot order (TOP 200, then a 50-lot cut; < 2 lots -> 0; FIFO rest); a sweep."""
from primitives.market.pro_rata_fill import ProRataQueue
from vkit.diagrams import *

PREVIEW = [6.4, 9.6, 11.8, 99]


class ProRataFillDemo(Scene):
    def construct(self):
        q = ProRataQueue([200, 25, 50, 10, 3], top=0, owners={0: "fund", 1: "bank", 2: "us", 3: "HFT", 4: "retail"},
                         ours=[2], width=lambda s: max(0.95, 0.04 * s)).move_to(DOWN * 0.6)
        self.play(q.intro())
        q.fill(250)
        for name in q.steps:
            self.play(q.step(name))
            self.wait(0.4)
        self.play(q.join(60, owner="HFT"))
        q.fill(200)                                        # more than the whole level: sweep in time order
        for name in q.steps[:-1]:                          # stop before "done" to hold the swept picture
            self.play(q.step(name))
        self.wait(0.8)

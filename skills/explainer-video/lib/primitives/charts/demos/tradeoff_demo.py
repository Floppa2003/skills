"""Demo: eight models on a cost (log) vs quality plane; computed Pareto frontier, reading guide, reference line, arrow."""
from primitives.charts.tradeoff import Tradeoff
from vkit.style import *

PREVIEW = [8.6, 99]

PTS = {"a": (0.39, 1000), "b": (0.20, 1092), "c": (0.033, 1024), "d": (1.2, 1096), "e": (0.95, 1078),
       "f": (0.14, 1048), "g": (0.045, 944)}
NAMES = {"a": "Model A · in prod", "b": "Model B", "c": "Model C", "d": "Model D", "e": "Model E", "f": "Model F",
         "g": "Model G"}


class TradeoffDemo(Scene):
    def construct(self):
        tr = Tradeoff(PTS, x_range=(0.02, 1.6), y_range=(930, 1120), names=NAMES, log_x=True,
                      x_ticks=[(0.03, "3¢"), (0.1, "10¢"), (0.3, "30¢"), (1, "$1")], y_ticks=[(v, str(v)) for v in (950, 1000, 1050, 1100)],
                      x_label="cost per task, log scale", y_label="quality (Model A = 1000)",
                      label_dirs={"c": DR, "g": RIGHT, "f": UL, "b": LEFT, "a": DR, "d": UL, "e": DR})
        self.play(tr.intro())
        self.play(tr.show("a"))
        self.play(tr.show(*[k for k in PTS if k != "a"]))
        self.play(tr.frontier())
        self.play(tr.compass("cheaper", "better"))
        self.play(tr.hline(972, "Model H · price unknown", color=C.pink, at=LEFT))
        self.play(tr.link("a", "b", "≈ 2x cheaper", direction=RIGHT))
        self.play(tr.focus("a", "b"))
        self.wait(0.5)

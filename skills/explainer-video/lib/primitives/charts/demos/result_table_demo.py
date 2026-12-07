"""Demo: a results table with blurred numbers; rows come into focus one by one, the best gets the crown."""
from primitives.charts.result_table import ResultTable
from vkit.diagrams import *

PREVIEW = [2.3, 99]


class ResultTableDemo(Scene):
    def construct(self):
        tb = ResultTable([("linear model", C.orange, 0.110, 20.0), ("gradient boosting", C.sky, 0.120, 22.0),
                          ("neural net", C.sky, None, 23.0), ("ensemble of all three", C.text, 0.125, 25.0)],
                         cols=("score", "edge, bp"), fmts=(lambda v: fmt(v, 3), lambda v: fmt(v, 1)), tag="test · 10 assets")
        self.play(tb.intro())
        for i in range(4):
            self.play(tb.reveal(i))
        self.play(tb.focus(1, 3))
        self.play(tb.unfocus())
        self.play(tb.crown(3))
        self.wait(0.5)

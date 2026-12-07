"""Demo: 128 tokens, the older half folds into blocks, blocks repeat, events fly out of a block, old history is cut."""
from primitives.ml.token_tape import TokenTape
from vkit.diagrams import *

PREVIEW = [2.9, 5.3, 10.0, 99]


class TokenTapeDemo(Scene):
    def construct(self):
        tp = TokenTape([("tok", 64), ("tok", 64)], center=UP * 0.3)
        self.play(tp.intro(), tp.counter("tokens"))
        self.play(tp.counter("reach"))
        self.play(tp.label(1, "recent 64 tokens"))
        self.play(tp.fold(0, 64, block=16))
        self.play(tp.label((0, 4), "4 blocks of 16"))
        self.wait(0.5)
        self.play(tp.repeat([0, 1, 2, 3], 3))
        self.play(tp.label((0, 12), "each block repeated x3"))
        self.wait(0.5)
        self.play(tp.insert(4, [("event", 5)], src=3))
        self.play(tp.highlight("event"))
        self.play(tp.reset())
        self.play(tp.cut(0, 8))
        self.play(tp.refit())
        self.wait(0.5)

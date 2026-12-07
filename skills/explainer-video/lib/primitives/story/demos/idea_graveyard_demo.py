"""Demo: ideas that did not help drop into a grid and turn grey; one is brought back."""
from primitives.story.idea_graveyard import IdeaGraveyard
from vkit.diagrams import *

PREVIEW = [1.6, 99]


class IdeaGraveyardDemo(Scene):
    def construct(self):
        gv = IdeaGraveyard([("label smoothing", "−0.003"), ("bigger batch", "≈ 0"), ("cosine schedule", "−0.004"),
                            ("extra dropout", "−0.010"), ("half the data, 2x epochs", "−0.005"),
                            ("bigger model", "≈ 0"), ("longer warm-up", "≈ 0"), ("mixed precision", "−0.004")], cols=4)
        self.play(gv.drop(range(4)))
        self.play(gv.drop())
        self.play(gv.highlight(7))
        self.wait(0.5)

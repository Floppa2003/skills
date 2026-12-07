"""Demo: a quote card with a source line appears under a heading."""
from primitives.story.quote_card import QuoteCard
from vkit.style import *

PREVIEW = [99]


class QuoteCardDemo(Scene):
    def construct(self):
        head = heading("The first lesson")
        q = QuoteCard("look at the raw data first: the model is rarely the first bottleneck", 
                      "note to self, day one", y=0.2)
        self.play(FadeIn(head), q.intro())
        self.wait(0.6)

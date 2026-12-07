"""Demo: a package of two ticker cards, a plain card and a dashed (hidden) card, then a row package."""
from primitives.diagrams.cards import card, package, rounded_frame, ticker_card
from vkit.diagrams import *

PREVIEW = [99]


class CardsDemo(Scene):
    def construct(self):
        pk = package([ticker_card("ABCH1 P1000", "put · strike 100.0 · to 15.03"),
                      ticker_card("ABCH1 C1000", "call · strike 100.0 · to 15.03")], label="straddle = one package")
        pk.move_to([-3.2, 0.3, 0])
        seller = card([T("seller", FS.label, C.dim), T("−1", FS.title, C.gold), T("put", FS.small, C.gold)], C.gold,
                      w=2.6).move_to([1.2, 1.0, 0])
        hidden = card([T("as if holding", FS.small, C.dim), T("+0.15", FS.title, C.blue), T("futures", FS.small, C.blue)],
                      C.blue, w=2.6, dashed=True).move_to([5.0, 1.0, 0])
        eq = M(r"\approx", size=FS.title).move_to([3.1, 1.0, 0])
        row = package([ticker_card("+1", "call 99.5", w=1.9), ticker_card("−2", "calls 100.0", w=1.9),
                       ticker_card("+1", "call 100.5", w=1.9)], direction=RIGHT, gap=0.2).move_to([3.1, -1.6, 0])
        self.play(FadeIn(pk, shift=0.2 * UP))
        self.play(FadeIn(seller), FadeIn(eq), Create(hidden.box), FadeIn(hidden.txt))
        self.play(FadeIn(row, shift=0.2 * UP))
        self.wait(0.6)

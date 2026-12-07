"""Card that grows as text lines are added: shown lines stay centred, the card resizes, new lines come in after it.

Status: incubator (no demo / preview yet). Verbatim from the film, not adapted to the group contract: Stack is a
plain object (not a VGroup), grow() returns a LIST of animations (self.play(*st.grow(2))) and positions new items at
build time. To promote: make it a VGroup with .box / .items, return one step(...), add a demo, build the preview.
Used in 3 chapters of the film (ch03, ch05) for explanation cards that fill line by line.

    st = Stack([l1, l2, l3], gaps=[0.3, 0.16], make=lambda h: rounded_frame(5.9, h, C.blue), x=0, y=-0.5)
    self.play(*st.grow(1)); self.play(*st.grow(2))

Source: options film, scenes/ch03_hedge.py Stack (2026-10); copied 2026-11-11.
"""
from vkit.diagrams import *


class Stack:
    """Items stacked top-down in a card, the shown ones always centred at (x, y); item i sits gaps[i - 1] below item
    i - 1. The card make(h) grows with the shown items; or an existing `box` is kept as it is (the items re-centre).
    grow(k) -> animations: the card grows, the shown items slide to their new places, the next k items come in."""

    def __init__(self, items, gaps, make=None, x=0.0, y=-0.55, pad=0.4, box=None):
        self.items, self.gaps, self.make, self.x, self.y, self.pad = items, [0.0] + list(gaps), make, x, y, pad
        self.n, self.own = 0, box is None
        self.box = box or self.card(1)

    def height(self, n):
        return sum(self.gaps[i] + self.items[i].height for i in range(n))

    def card(self, n):
        return self.make(self.height(n) + 2 * self.pad).move_to([self.x, self.y, 0])

    def grow(self, k=1, intro=None):
        n0, n = self.n, self.n + k
        top = self.y + self.height(n) / 2
        ys = []
        for i in range(n):
            top -= self.gaps[i]
            ys.append(top - self.items[i].height / 2)
            top -= self.items[i].height
        an = [self.items[i].animate.set_y(ys[i]) for i in range(n0)]
        for i in range(n0, n):
            self.items[i].set_y(ys[i])
        if self.own:
            an.append(FadeIn(self.box.become(self.card(n))) if n0 == 0 else Transform(self.box, self.card(n)))
        self.n = n
        intro = intro or [FadeIn(VGroup(*self.items[n0:n]), shift=0.1 * UP)]
        # into a card that is already on screen the new lines come once the card has made room
        return an + (intro if n0 == 0 else [Succession(Wait(0.25), AnimationGroup(*intro, run_time=0.45))])

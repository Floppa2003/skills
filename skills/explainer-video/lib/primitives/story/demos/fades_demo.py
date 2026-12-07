"""Demo: cards dim and come back exactly (fade_to, Dim), a hidden pill is revealed, a caption cross-fades."""
from primitives.story.fades import Dim, Reveal, crossfade_text, fade_to, hide
from vkit.style import *

PREVIEW = [1.6, 99]


class FadesDemo(Scene):
    def construct(self):
        cards = VGroup(*[VGroup(panel(3.4, 2.0).set_stroke(c, 2.5).set_fill(c, 0.12), T(t, FS.body, c)) for t, c in
                         (("thinking", C.purple), ("tool output", C.orange), ("answers", C.text))]).arrange(RIGHT, buff=0.5)
        for c in cards:
            c[1].move_to(c[0])
        cards.shift(0.4 * UP)
        cap = T("fade_to: dim from a pristine copy", FS.label, C.dim).next_to(cards, DOWN, buff=0.6)
        tag = pill("revealed in place", C.sky).next_to(cards[1], UP, buff=0.3)
        self.add(hide(tag))
        self.play(FadeIn(cards), FadeIn(cap))
        self.play(fade_to(cards[0], 0.3), fade_to(cards[2], 0.3))
        self.play(fade_to(cards[0], 1), fade_to(cards[2], 1), fade_to(cards[1], 0.3))
        self.play(fade_to(cards[1], 1))
        cap2 = T("Dim: scale the live parts' own opacities", FS.label, C.dim)
        self.play(crossfade_text(cap, cap2, align=ORIGIN))
        self.play(Dim(cards[0], 0.3), Dim(cards[2], 0.3), Reveal(tag, shift=0.2 * UP))
        self.wait(0.5)

"""Demo: one heading retitled three times (fade out, fade in, no letter morph), with an icon inside the title."""
from primitives.story.retitle import Retitle
from vkit.style import *

PREVIEW = [1.3, 2.05, 2.9, 99]


class RetitleDemo(Scene):
    def construct(self):
        head = heading("Delta")
        body = T("the heading stays one mobject", FS.label, C.dim)
        self.play(FadeIn(head), FadeIn(body))
        self.play(Retitle(head, heading("Delta does not stand still")), run_time=0.8)
        self.wait(0.3)
        t = VGroup(icon("clock", 0.5, C.yellow), T("Time works for the seller", FS.subtitle)).arrange(RIGHT, buff=0.2)
        self.play(Retitle(head, t.move_to(heading("x"))), run_time=0.8)
        self.wait(0.3)
        self.play(Retitle(head, heading("Conclusion")), run_time=0.8)
        self.wait(0.5)

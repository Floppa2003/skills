"""Smooth Bezier arrows between boxes (solid or dashed), soft glow halo, word-wrapped multi-line labels.

    from vkit.diagrams import path_arrow, glow, wrap, text_lines
    a = path_arrow(box1.get_right(), box2.get_left(), d0=RIGHT, d1=RIGHT, dashed=True); self.play(Create(a))
    lab = text_lines(wrap("a long label that wraps", FS.small, 3.0), FS.small); halo = glow(box, C.sky)

Source: vkit/diagrams.py (path_arrow, glow, wrap, text_lines), from the order-matching film kit.
"""
from vkit.diagrams import *


class VkitPathArrowDemo(Scene):
    def construct(self):
        def box(txt, pos, col):
            lab = text_lines(wrap(txt, FS.small, 2.6), FS.small, C.text)
            p = panel(3.0, lab.height + 0.5).set_stroke(col, 2)
            return VGroup(p, lab.move_to(p)).move_to(pos)
        a = box("market data feed", [-4.6, 1.4, 0], C.sky)
        b = box("strategy decides in microseconds", [0, -1.4, 0], C.orange)
        c = box("exchange gateway", [4.6, 1.4, 0], C.sky)
        self.play(*[FadeIn(x) for x in (a, b, c)])
        ab = path_arrow(a.get_bottom(), b.get_left(), d0=DOWN, d1=RIGHT)
        bc = path_arrow(b.get_right(), c.get_bottom(), d0=RIGHT, d1=UP, dashed=True)
        self.play(Create(ab))
        self.play(Create(bc))
        self.play(FadeIn(glow(b[0], C.orange)))
        self.wait(0.5)

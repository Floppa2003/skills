"""Rounded badge with a label and a live number: appears, changes its value, collects short notes below.

    from primitives._template.value_badge import ValueBadge
    b = ValueBadge("fill rate", pct(0.42), color=C.sky)     # every word on screen is an argument
    self.play(b.intro())
    self.play(b.change(pct(0.57)))
    self.play(b.note("after the fix"))
    self.play(b.out())                                      # fades only what is on screen

Parts: .box (panel), .label, .value (Num), .notes (VGroup: only notes already shown).
This is the copy-me example of the conventions in primitives/README.md: methods return animations, nothing changes
on screen at build time (notes join .notes when their animation starts), colours and labels are parameters.

Source: new, written for the catalogue conventions (explainer-video, 2026-11-11).
"""
from vkit.charts import Num
from vkit.diagrams import *


class ValueBadge(VGroup):
    def __init__(self, label, value, color=C.sky, width=3.6, size=FS.title):
        super().__init__()
        self.color = color
        self.label = T(label, FS.label, C.dim)
        self.value = Num(value, size, color, edge=ORIGIN)
        body = VGroup(self.label, self.value).arrange(DOWN, buff=0.3)
        self.box = panel(width, body.height + 0.7).move_to(body).set_z_index(-1)
        self.notes = VGroup()
        self.add(self.box, self.label, self.value, self.notes)

    def intro(self):
        return step(self, FadeIn(self.box), FadeIn(self.label, shift=0.15 * DOWN), FadeIn(self.value, scale=0.8),
                    lag_ratio=0.2)

    def change(self, value, run_time=0.8):
        """Cross-fade the number to `value` in place (the group keeps its members)."""
        def f(m, a):
            if a >= 0.5:
                m.set(value)
            m.set_opacity(abs(1 - 2 * a))
        flash = self.box.animate(rate_func=there_and_back, run_time=run_time).set_stroke(self.color, 3)
        return step(self, UpdateFromAlphaFunc(self.value, f, run_time=run_time), flash)

    def note(self, text, color=C.text):
        last = self.notes[-1] if len(self.notes) else self.box
        n = pill(text, color).next_to(last, DOWN, buff=0.2)
        return step(self, into(self.notes, FadeIn(n, shift=0.15 * DOWN)))

    def out(self):
        return FadeOut(self, shift=0.2 * DOWN)

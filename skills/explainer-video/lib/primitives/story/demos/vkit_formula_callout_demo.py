"""Framed TeX formula with a caption, a coloured part and a callout arrow; pills and a legend.

    from vkit.style import formula_box, callout, pill, legend
    fb = formula_box(r"\text{score} = ", r"\frac{\text{passed}}{\text{attempted}}", label="the whole definition")
    c = callout("trouble lives here", fb.formula[1], DR, C.orange); self.play(GrowArrow(c[0]), FadeIn(c[1]))
    legend([("ours", C.sky), ("baseline", C.grey)], line=True); pill("beta", C.purple)

Source: vkit/style.py (formula_box, callout, pill, legend, highlight), from the order-matching film kit.
"""
from vkit.style import *


class VkitFormulaCalloutDemo(Scene):
    def construct(self):
        fb = formula_box(r"\text{score} = ", r"\frac{\text{passed}}{\text{attempted}}", label="the whole definition")
        fb.shift(UP)
        self.play(FadeIn(fb, shift=0.2 * UP))
        den = fb.formula[1][-9:]
        c = callout("trouble lives here", den, DR, C.orange)
        self.play(den.animate.set_color(C.orange), GrowArrow(c[0]), FadeIn(c[1]))
        lg = legend([("ours", C.sky), ("baseline", C.grey), ("hidden", C.sand)], line=True).to_edge(DOWN, buff=1.4)
        pills = VGroup(pill("beta", C.purple), pill("best-of-N", C.orange, filled=True), pill("fixed seeds", C.sky)) \
            .arrange(RIGHT, buff=0.3).next_to(lg, DOWN, buff=0.4)
        self.play(FadeIn(lg), LaggedStart(*[FadeIn(p) for p in pills], lag_ratio=0.2))
        self.wait(0.5)

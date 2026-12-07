"""Demo: the shared look helpers: one dash style, solid vs dashed blocks, buy / sell triangles (virtual = dashed),
labels on true baselines (text_block) vs bounding boxes aligned, ≈ at text size, a plate over a line, a
flash that leaves no dot.

    from primitives.core.look import *

Source: latency film, common/palette.py (2026-10-18); generic since 2026-11-11.
"""
from primitives.core.look import *

PREVIEW = [99]


class LookDemo(Scene):
    def construct(self):
        # row 1: blocks and lines
        prod = solid_box(1.4, 1.0, C.text, 0.85)
        bt = dashed_box(1.4, 1.0, C.text)
        ln_s = Line(LEFT, RIGHT).set_stroke(C.orange, 4)
        ln_d = dashed_line(LEFT, RIGHT, C.orange)
        hv = dashed_box(1.4, 1.0, C.purple)
        row1 = VGroup(*[VGroup(m, text_block(t, FS.label, C.dim).next_to(m, DOWN, buff=0.25))
                        for m, t in ((prod, "real"), (bt, "backtest"), (VGroup(ln_s, ln_d).arrange(DOWN, buff=0.5),
                                                                          "fast / slow"), (hv, "virtual"))])
        row1.arrange(RIGHT, buff=0.9, aligned_edge=DOWN).move_to([-1.9, 1.6, 0])
        # markers
        mk = VGroup(trade_marker("buy", 0.4), trade_marker("sell", 0.4), trade_marker("buy", 0.4, C.purple, True))
        mk.arrange(RIGHT, buff=0.4)
        mk = VGroup(mk, text_block("buy / sell / virtual", FS.label, C.dim).next_to(mk, DOWN, buff=0.25))
        mk.move_to([4.9, 1.8, 0])
        # row 2: baselines
        words = "pay day, net sum"
        good = VGroup(*[text_block(w, FS.title) for w in words.split()]).arrange(RIGHT, buff=0.3, aligned_edge=DOWN)
        bad = VGroup(*[T(w, FS.title) for w in words.split()]).arrange(RIGHT, buff=0.3, aligned_edge=DOWN)
        def rule(g):                    # baseline rule in the gaps between the words (never through a glyph)
            xs = [g.get_left()[0] - 0.5] + [x for w in g for x in (w.get_left()[0], w.get_right()[0])] + [g.get_right()[0] + 0.5]
            return VGroup(*[Line([a + 0.06, 0, 0], [b - 0.06, 0, 0]) for a, b in zip(xs[::2], xs[1::2])]).set_stroke(C.faint, 1.5)
        good.move_to([-3.4, -0.6, 0])
        bad.move_to([-3.4, -1.9, 0])
        r1 = rule(good).set_y(baseline(good[0][0]))
        r2 = rule(bad).set_y(baseline(bad[0]))
        tags = VGroup(T("text_block", FS.label, C.sky).next_to(r1, RIGHT, buff=0.3),
                      T("boxes aligned", FS.label, C.orange).next_to(r2, RIGHT, buff=0.3))
        # row 2 right: ≈ and halo over a line
        ax = approx_text("route ≈50 ms", FS.body).move_to([4.4, -0.6, 0])
        line = Line([2.6, -1.9, 0], [6.2, -1.9, 0]).set_stroke(C.orange, 4).set_z_index(-1)
        hn = plate(T("+2.0–3.0", FS.body)).move_to([4.4, -1.9, 0])
        self.play(LaggedStart(FadeIn(row1), FadeIn(mk), lag_ratio=0.3), run_time=1.2)
        self.play(FadeIn(VGroup(good, bad, r1, r2, tags)), FadeIn(ax), Create(line), FadeIn(hn))
        self.play(flash(prod), flash(mk[0][0], buff=0.08))
        self.wait(1.0)

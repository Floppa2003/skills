"""Ablation ladder: bars added one by one, each a variant, against a dashed reference line; risers join the tops.

    from primitives.charts.ablation_ladder import AblationLadder
    st = AblationLadder((0.098, 0.117), n=6, ref=0.115, ref_label="production · 0.115", y_label="score · validation")
    self.play(st.intro())                                   # axes, ticks, y label, dashed reference line
    self.play(st.add_step("v1", 0.100, "baseline"))        # next slot: bar grows, value pops above, name + note below
    self.play(st.add_step("v2", 0.104, "+ more data"))
    self.play(st.highlight(1)); self.play(st.reset())

The value axis covers y_range ONLY (not from zero: small improvements become visible; say so on screen if it matters).
fmt_v formats values and ticks (default fmt(v, 3)). Notes: <= 2 short lines (~12 characters per line at the default
width) or they reach the frame bottom. Parts: .plot (vkit Plot), .ref (line, label), .bars (VGroup(bar, value,
labels[, riser]) each; .bar, .val = VGroup(backing, text)), .over.

Source: transformers film, common/board.py Staircase (2026-11-09); adapted 2026-11-11.
"""
from primitives.story.fades import Dim
from vkit.charts import *
from vkit.diagrams import *


class AblationLadder(VGroup):
    def __init__(self, y_range, n=6, ref=None, ref_label=None, fmt_v=None, y_ticks=None, y_label=None,
                 width=10.4, height=3.8, top=1.75, cx=0.3, color=C.sky, ref_color=C.orange):
        super().__init__()
        fmt_v = fmt_v or (lambda v: fmt(v, 3))
        self.f, self.col, self.n = fmt_v, color, n
        if y_ticks is None:
            yv = nice_ticks(*y_range, n=4)
            y_ticks = [v for v in yv if y_range[0] - 1e-9 <= v <= y_range[1] + 1e-9]
        self.plot = Plot((0, n), y_range, width=width, height=height, y_ticks=[(v, fmt_v(v)) for v in y_ticks],
                         y_label=y_label, zero_line=False, x_pad=0)
        self.plot.shift([cx - width / 2 - self.plot.dl.get_x(), top - height - self.plot.dl.get_y(), 0])
        self.add(self.plot)
        self.ref = VGroup()
        if ref is not None:
            l, b, r, t = self.plot.box()
            y = self.plot.y2s(ref)
            line = DashedLine([l, y, 0], [r, y, 0], dash_length=0.14, color=ref_color, stroke_width=3.5)
            lab = T(ref_label or fmt_v(ref), FS.label, ref_color).next_to([l + 0.2, y, 0], UP, buff=0.12)
            lab.align_to([l + 0.2, 0, 0], LEFT)
            self.ref = VGroup(line, lab)
        self.bars, self.over = VGroup(), VGroup()
        self.add(self.ref, self.bars, self.over)

    def _slot(self, i):
        l, b, r, t = self.plot.box()
        w = (r - l) / self.n
        return l + w * (i + 0.5), w, b

    def intro(self, run_time=1.4):
        anims = [self.plot.intro()]
        if len(self.ref):
            anims += [Create(self.ref[0]), FadeIn(self.ref[1], shift=0.1 * RIGHT)]
        return step(self, *anims, lag_ratio=0.3, run_time=run_time)

    def add_step(self, name, value, note=None, color=None, run_time=1.4):
        """Next bar (left to right) grows to `value`; its value pops above it; the name (and a short dim note,
        <= 2 lines) sit under the axis."""
        i = len(self.bars)
        x, w, b = self._slot(i)
        top = self.plot.y2s(np.clip(value, self.plot.ymin, self.plot.ymax))
        bw = w * 0.56
        bar = Rectangle(width=bw, height=max(top - b, 0.02), stroke_width=0, fill_color=color or self.col,
                        fill_opacity=0.9).move_to([x, (top + b) / 2, 0])
        val = T(self.f(value), FS.label, C.text).next_to(bar, UP, buff=0.12)
        val = VGroup(BackgroundRectangle(val, color=C.bg, fill_opacity=1, buff=0.05), val)   # hides the ref line
        nm = T(name, FS.label, C.text).next_to([x, b, 0], DOWN, buff=0.2)
        lab = VGroup(nm)
        if note:
            lab.add(text_lines(wrap(note, FS.small, w - 0.3), FS.small, C.dim, buff=0.05).next_to(nm, DOWN, buff=0.08))
        g = VGroup(bar, val, lab)
        anims = [GrowBar(bar, DOWN), FadeIn(val, shift=0.15 * UP), FadeIn(lab, shift=0.1 * UP)]
        if i:
            pb = self.bars[i - 1][0]
            riser = DashedLine(pb.get_corner(UR), [bar.get_left()[0], pb.get_top()[1], 0], dash_length=0.08,
                               color=C.dim, stroke_width=2)
            g.add(riser)
            anims.append(Create(riser))
        g.bar, g.val = bar, val
        return step(self, into(self.bars, AnimationGroup(*anims, lag_ratio=0.3), g), run_time=run_time)

    def highlight(self, i, dim=0.3, run_time=0.8):
        """Bar i stays bright, the others dim (reset() restores)."""
        return step(self, *[Dim(m, 1 if k == i else dim) for k, g in enumerate(self.bars) for m in self._solid(g)],
                    run_time=run_time)

    def reset(self, run_time=0.8):
        return step(self, *[Dim(m, 1) for g in self.bars for m in self._solid(g)], run_time=run_time)

    @staticmethod
    def _solid(g):
        return g.bar, g.val[1], *g[2:]          # everything but the value backing (it keeps hiding the ref line)



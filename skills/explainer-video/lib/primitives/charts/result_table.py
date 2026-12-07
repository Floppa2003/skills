"""Results table whose numbers start out of focus and snap sharp one row (or cell) at a time; crown on the winner.

    from primitives.charts.result_table import ResultTable
    tb = ResultTable([("baseline", C.orange, 0.110, 20.0), ("our model", C.sky, 0.120, 22.0),
                      ("ensemble", C.sky, None, 23.0)], cols=("score", "edge"), fmts=(lambda v: fmt(v, 3), pct),
                     tag="test set")
    self.play(tb.intro())             # tag pill + header + rows: names coloured, numbers blurred (unreadable)
    self.play(tb.reveal(0))           # row 0 comes into focus; tb.reveal(1, col=1): one cell only
    self.play(tb.focus(1)); self.play(tb.unfocus())
    self.play(tb.crown(2))            # gold frame + crown at the row end (the final winner only)

rows = [(name, colour, v1, v2, ...)]; None -> a dim dash. fmts: one formatter per column (default fmt(v, 3)).
Width = name_w + len(cols) * col_w (default 11.4); height = 0.4 + rows * row_h below `top`. The blur is a fake
out-of-focus copy (rings of faint offset copies): cheap, no shaders. Parts: .head, .rule, .rows (VGroup(swatch,
name, blurs..., separator) each; .name_t, .swatch), .nums[i][j] (crisp numbers, joined on reveal), .over.

Source: transformers film, common/board.py ResultTable (2026-11-09); adapted 2026-11-11.
"""
from primitives.story.fades import Dim
from vkit.diagrams import *


def _blur(t, rings=((0.0, 1, 0.16), (0.05, 8, 0.12), (0.1, 10, 0.08), (0.15, 12, 0.05))):
    """Fake out-of-focus copy of a text: rings of faint offset copies (no crisp core)."""
    g = VGroup()
    for r, n, op in rings:
        for k in range(n):
            a = 2 * PI * k / n + r * 7
            g.add(t.copy().shift(r * np.array([np.cos(a), 0.8 * np.sin(a), 0])).set_opacity(op))
    return g


class ResultTable(VGroup):
    def __init__(self, rows, cols, fmts=None, name_w=6.2, col_w=2.6, row_h=0.95, top=1.75, cx=0.0, tag=None,
                 crown_color=C.gold):
        super().__init__()
        fmts, self.crown_color = fmts or [lambda v: fmt(v, 3)] * len(cols), crown_color
        W = name_w + col_w * len(cols)
        x0, self.W, self.x0 = cx - W / 2, W, cx - W / 2
        rx = [x0 + name_w + col_w * (j + 1) - 0.25 for j in range(len(cols))]
        self.head = VGroup(*[T(c, FS.label, C.dim).move_to([0, top, 0]) for c in cols])
        for h, x in zip(self.head, rx):
            h.align_to([x, 0, 0], RIGHT)
        self.rule = Line([x0, top - 0.38, 0], [x0 + W, top - 0.38, 0], color=C.faint, stroke_width=2)
        self.tag = pill(tag, C.dim).move_to([0, top, 0]).align_to([x0, 0, 0], LEFT) if tag else VGroup()
        self.rows, self.blurs, self.nums, self.over = VGroup(), [], [], VGroup()
        for i, (name, color, *vals) in enumerate(rows):
            y = top - 0.38 - row_h * (i + 0.5)
            sw = RoundedRectangle(width=0.13, height=0.5, corner_radius=0.05, stroke_width=0, fill_color=color,
                                  fill_opacity=1).move_to([x0 + 0.15, y, 0])
            nm = T(name, FS.body, color)
            nm.shift([x0 + 0.45 - nm.get_left()[0], y - baseline(nm) - T("0", FS.body).height / 2, 0])
            nums = []
            for f, v, x in zip(fmts, vals, rx):
                t = T(f(v) if v is not None else "—", FS.subtitle, C.text if v is not None else C.dim)
                dy = y - baseline(t) - T("0", FS.subtitle).height / 2 if v is not None else y - t.get_y()
                nums.append(t.shift([x - t.get_right()[0], dy, 0]))
            bl = [_blur(t) for t in nums]
            sep = Line([x0, y - row_h / 2, 0], [x0 + W, y - row_h / 2, 0], color=C.grid, stroke_width=1.5)
            r = VGroup(sw, nm, *bl, sep)
            r.name_t, r.swatch = nm, sw
            self.rows.add(r)
            self.blurs.append(bl)
            self.nums.append(nums)
        self.row_h = row_h
        self.add(self.tag, self.head, self.rule, self.rows, self.over)

    def intro(self, run_time=1.8):
        return step(self, FadeIn(VGroup(self.tag, self.head), shift=0.1 * DOWN), Create(self.rule),
                    LaggedStart(*[FadeIn(r, shift=0.15 * RIGHT) for r in self.rows], lag_ratio=0.25),
                    lag_ratio=0.2, run_time=run_time)

    def reveal(self, i, col=None, run_time=1.2):
        """Row i (or only its cell `col`) comes into focus: the blur contracts, the crisp number lands on it."""
        js = range(len(self.nums[i])) if col is None else [col]
        anims = []
        for j in js:
            bl, num, row = self.blurs[i][j], self.nums[i][j], self.rows[i]
            focused = VGroup(*[num.copy().set_opacity(0.03) for _ in bl])
            anims.append(Succession(Transform(bl, focused, run_time=0.75), into(row, FadeIn(num, run_time=0.25)),
                                    out(row, bl, anim=FadeOut(bl, run_time=0.01))))
        return step(self, LaggedStart(*anims, lag_ratio=0.3), run_time=run_time)

    def crown(self, i, run_time=1.0):
        """Gold frame around row i + a crown at its right end (the final winner only)."""
        r = self.rows[i]
        y = r.swatch.get_y()
        fr = RoundedRectangle(width=self.W + 0.3, height=self.row_h - 0.08, corner_radius=0.12, stroke_color=self.crown_color,
                              stroke_width=3).move_to([self.x0 + self.W / 2, y, 0])
        cr = crown(0.5, self.crown_color).next_to(fr, RIGHT, buff=0.18)
        g = VGroup(fr, cr)
        return step(self, into(self.over, AnimationGroup(Create(fr), FadeIn(cr, scale=0.5, shift=0.2 * DOWN),
                                                         lag_ratio=0.4), g), run_time=run_time)

    def _solid(self, i):
        r = self.rows[i]
        return [r.swatch, r.name_t] + [n for n in self.nums[i] if any(m is n for m in r)]

    def focus(self, *idx, dim=0.3, run_time=0.8):
        """Rows idx stay bright, the others dim (unfocus() restores)."""
        return step(self, *[Dim(m, 1 if i in idx else dim) for i in range(len(self.rows)) for m in self._solid(i)],
                    run_time=run_time)

    def unfocus(self, run_time=0.8):
        return step(self, *[Dim(m, 1) for i in range(len(self.rows)) for m in self._solid(i)], run_time=run_time)



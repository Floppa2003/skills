"""Thousands of small squares (one per order / book / client) drawn as two layers, dim and lit: fast at any count.

    from primitives.charts.square_grid import SquareGrid
    g = SquareGrid(4355, cols=114, pitch=0.1, color=C.sky)      # all lit, centred in the content area
    self.play(g.reveal(run_time=1.5))                            # builds left to right
    order = np.argsort(g.cx - 0.5 * g.cy + rng.uniform(0, 1, g.n))      # a diagonal sweep
    self.play(g.switch(order[:3000], on=False, run_time=1.2))   # 3,000 quotes vanish in that order
    self.play(g.switch(order[:2500], on=True, run_time=2))      # ... and come back
    g.add_updater(lambda m: m.set_lit(mask_at(tracker.get_value())))   # or drive the lit set from data

Why a primitive: a VGroup of 4,000 Squares renders in minutes and stutters; here each layer is ONE VMobject whose
points are rebuilt from a cached (n, 16, 3) array only when the lit set changes (the trick from a 4,500-book grid).
Parts: .base (dim layer: every cell), .lit (bright layer), .on (bool mask, the model), .cx / .cy (cell centres,
row-major from the top left), cell(i) -> point, n_lit() (lit on screen now), outline(color) -> frame around the grid.
Position with center= (or move the group: cells follow shifts; do not .scale() it). switch() and reveal() read the
current state when built: build each right before playing it.

Source: options film, scenes/ch00_cold_open.py squares() / layer() / Grid (2026-10, after v2
ch03 cells()); generalised for the catalogue 2026-11-11.
"""
from vkit.diagrams import *


def _squares(cx, cy, s):
    """(n, 16, 3) Bezier points of n squares of side s centred at (cx, cy), one closed subpath each."""
    q = (np.array([(0, 0), (1, 0), (1, -1), (0, -1), (0, 0)], float) - [0.5, -0.5]) * s
    seg = np.concatenate([[a, a + (b - a) / 3, a + 2 * (b - a) / 3, b] for a, b in zip(q[:-1], q[1:])])
    pts = np.zeros((len(cx), 16, 3))
    pts[..., 0] = cx[:, None] + seg[:, 0]
    pts[..., 1] = cy[:, None] + seg[:, 1]
    return pts


class SquareGrid(VGroup):
    def __init__(self, n, cols, pitch=0.1, fill=0.8, color=C.sky, base_opacity=0.13, lit_opacity=0.9, on=None,
                 center=None):
        super().__init__()
        rows = -(-n // cols)
        c0 = np.array(center if center is not None else [0, (CONTENT_TOP + CONTENT_BOTTOM) / 2, 0], float)
        r, c = np.divmod(np.arange(n), cols)
        self.n, self.cols = n, cols
        self.cx = c0[0] - cols * pitch / 2 + (c + 0.5) * pitch
        self.cy = c0[1] + rows * pitch / 2 - (r + 0.5) * pitch
        self.pitch, self.pts = pitch, _squares(self.cx, self.cy, fill * pitch)
        self.anchor, self.c0 = VectorizedPoint(c0), c0
        self.on = np.ones(n, bool) if on is None else np.asarray(on, bool)
        self.base = VMobject(stroke_width=0, fill_color=color, fill_opacity=base_opacity)
        self.lit = VMobject(stroke_width=0, fill_color=color, fill_opacity=lit_opacity)
        self.add(self.anchor, self.base, self.lit)
        self._show(np.ones(n, bool), self.on)

    def _show(self, base, lit):
        d = self.anchor.get_center() - self.c0
        self.base.set_points((self.pts[base] + d).reshape(-1, 3))
        self.lit.set_points((self.pts[lit] + d).reshape(-1, 3))
        self.shown = int(lit.sum())

    def cell(self, i):
        return np.array([self.cx[i], self.cy[i], 0.0]) + self.anchor.get_center() - self.c0

    def n_lit(self):
        """Cells lit on screen right now (follows switch() / reveal() frame by frame: use it in a counter updater)."""
        return self.shown

    def set_lit(self, mask):
        """Instant: show exactly the cells in `mask` lit (for updaters driven by data)."""
        self.on = np.asarray(mask, bool)
        self._show(np.ones(self.n, bool), self.on)
        return self

    def outline(self, color=None, buff=0.06, width=2.5):
        d = self.anchor.get_center() - self.c0
        x0, x1 = self.cx.min() - self.pitch / 2 - buff, self.cx.max() + self.pitch / 2 + buff
        y0, y1 = self.cy.min() - self.pitch / 2 - buff, self.cy.max() + self.pitch / 2 + buff
        return Rectangle(width=x1 - x0, height=y1 - y0, stroke_color=color or self.lit.get_fill_color(),
                         stroke_width=width).move_to([(x0 + x1) / 2 + d[0], (y0 + y1) / 2 + d[1], 0])

    def reveal(self, run_time=1.5):
        """Both layers build from left to right (a sweep line)."""
        lo, hi = self.cx.min() - self.pitch, self.cx.max() + self.pitch
        on = self.on.copy()

        def f(m, a):
            seen = self.cx <= lo + a * (hi - lo)
            self._show(seen, seen & on)
        return UpdateFromAlphaFunc(self, f, run_time=run_time, rate_func=linear)

    def switch(self, order, on=False, run_time=1.0, rate_func=linear):
        """Cells in `order` turn off (on=False) or on, one after another in that order, over the animation."""
        order, start = np.asarray(order), self.on.copy()
        self.on = start.copy()
        self.on[order] = on

        def f(m, a):
            cur = start.copy()
            cur[order[:int(round(a * len(order)))]] = on
            self._show(np.ones(self.n, bool), cur)
        return UpdateFromAlphaFunc(self, f, run_time=run_time, rate_func=rate_func)

"""Ranked agenda ladder: numbered circles on a rail with rung titles; a highlight band and a pointer walk the rungs.

Status: incubator (no demo / preview yet). Verbatim from the film: it relies on module constants (RUNGS = titles,
LYS = rung y's, LX / LT = x of circles / titles, BX / BW = band centre / width, PTX = pointer x) and the film's
place(m, x, y, edge, size) baseline helper (copied below). go(k) returns a LIST of animations. To promote: take
titles / geometry as arguments, return one step(...), add a demo, build the preview.

    lad = Ladder(); self.play(FadeIn(lad)); self.play(*lad.go(0)); self.play(*lad.go(1))

Source: options film, scenes/ch12_game.py Ladder (2026-10); copied 2026-11-11.
"""
from vkit.diagrams import *

LX, LT = -6.2, -5.7                           # number circles, titles (left edge)
LYS = [1.95 - 0.825 * k for k in range(7)]    # rungs, rank 1 on top
BX, BW, PTX = -3.9, 5.36, -0.98               # highlight band centre / width, pointer x
RUNGS = ("speed", "costs and status", "risk and capital", "relationships", "data", "machine learning", "maths")


def place(m, x, y, edge=ORIGIN, size=None):
    """Put the `edge` side of text m at x and its baseline at y (size ignored here; the film centred digits)."""
    return m.shift([x - m.get_critical_point(edge)[0], y - baseline(m), 0])


class Ladder(VGroup):
    """The ranked ladder «что трудно»: rank circles on a rail (1 on top) and rung titles. Every row keeps its full look in
    .saved_state; .lvl(k, a) brings row k to opacity a of it. .go(k) lights rung k (the previous one to 0.6), moves the
    highlight band and the pointer to it."""

    def __init__(self):
        super().__init__()
        self.rows, self.rails = VGroup(), VGroup()
        for k, (name, y) in enumerate(zip(RUNGS, LYS)):
            c = Circle(0.27).set_stroke(C.text, 2.5).set_fill(C.bg, 1).move_to([LX, y, 0])
            n = T(str(k + 1), FS.label).move_to([LX, y, 0])
            t = place(T(name, FS.body), LT, y, LEFT, FS.body)
            r = VGroup(c, n, t)
            r.save_state()
            r.fade(0.55)
            self.rows.add(r)
            if k:
                self.rails.add(Line([LX, LYS[k - 1] - 0.27, 0], [LX, y + 0.27, 0]).set_stroke(C.faint, 2))
        self.band = RoundedRectangle(width=BW, height=0.66, corner_radius=0.14).set_stroke(width=0)
        self.band.set_fill(C.faint, 0.32).move_to([BX, LYS[0], 0]).set_z_index(-1)
        self.ptr = Triangle().set_stroke(width=0).set_fill(C.text, 1).scale(0.12).rotate(-PI / 2)
        self.ptr.move_to([PTX, LYS[0], 0])
        self.cur = None
        self.add(self.rails, self.rows)

    def lvl(self, k, a, run_time=0.6):
        t = self.rows[k].saved_state.copy()
        if a < 1:
            t.fade(1 - a)
        return Transform(self.rows[k], t, run_time=run_time)

    def slide(self, dx):
        """Shift the ladder by dx, its rows' full looks too -> self (use .animate on the caller side for motion)."""
        for r in self.rows:
            r.saved_state.shift(dx * RIGHT)
        return self

    def go(self, k, run_time=0.6):
        y = LYS[k]
        if self.cur is None:                                # first rung: the band and the pointer come in
            self.band.move_to([BX, y, 0])
            self.ptr.move_to([PTX, y, 0])
            an = [FadeIn(self.band, run_time=run_time), FadeIn(self.ptr, run_time=run_time)]
            an += [self.lvl(j, 0.3, run_time) for j in range(7) if j != k]
        else:
            an = [self.band.animate(run_time=run_time).move_to([BX, y, 0]),
                  self.ptr.animate(run_time=run_time).move_to([PTX, y, 0]), self.lvl(self.cur, 0.6, run_time)]
        self.cur = k
        return an + [self.lvl(k, 1.0, run_time)]

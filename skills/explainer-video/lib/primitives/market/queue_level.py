"""One price level as a queue of orders in time priority: orders join at the back, fill FIFO or pro-rata, cancel.

    from primitives.market.queue_level import QueueLevel
    lv = QueueLevel([1200, 400, 2500], x0=-5.5, y=0)        # resting orders (lots), oldest on the left
    self.play(lv.intro())
    self.play(lv.join(500, C.sky, "ours", ours=True))        # arrives last -> back of the queue
    self.play(lv.eat(1400))                                  # FIFO fill: the front is eaten first
    self.play(lv.cut(0.25, skip=(0,)))                       # pro-rata: every order loses the same share
    self.play(lv.clear()); self.play(lv.drop(1))             # remove the marks; cancel the 2nd order

What it shows that the order book ladder (OrderBook, a whole DOM) does not: the inside of ONE level, every resting
order as a block (width ~ sqrt(lots), label = lots when it fits), the arrival order and how a trade is split.
For the exact pro-rata-with-TOP algorithm step by step (TOP order, cut, rounding, FIFO leftover, owners) use
market/pro_rata_fill.py (ProRataQueue); QueueLevel is the light, rule-free version.
Parts: .blocks (VGroup of the blocks on screen, each VGroup(rect[, label])), .over (fill marks, the pro-rata knife),
.knife, .slices (after cut()). block(i) = i-th order in the queue; right() = x of the back of the queue.
Colours: color= per order (default C.grey), ours=True = white outline + white label; fill marks color= (default
C.yellow). Every method builds the new state when it is CALLED: build each step right before playing it.

Source: night-session film, common/level.py Level (2026-10); adapted for the catalogue 2026-11-11 (FIFO eat(),
group contract: pieces join on animation start).
"""
from vkit.diagrams import *


def sqrt_width(lots):
    return max(0.42, 0.055 * lots ** 0.5)


class QueueLevel(VGroup):
    def __init__(self, sizes, colors=None, x0=-5.5, y=0.0, gap=0.08, height=0.72, width=sqrt_width, label_min=0.6):
        super().__init__()
        self.x0, self.y, self.gap, self.h, self.wfun, self.label_min = x0, y, gap, height, width, label_min
        self.q = [self._block(s, c) for s, c in zip(sizes, colors or [C.grey] * len(sizes))]   # model: queue order
        self._layout(self.q)
        self.blocks, self.over, self.slices, self.knife = VGroup(*self.q), VGroup(), VGroup(), None
        self.add(self.blocks, self.over)

    def _block(self, s, color, label=None, dashed=False, ours=False):
        w = self.wfun(s)
        r = Rectangle(width=w, height=self.h, stroke_color=C.white if ours else color, stroke_width=3 if ours else 1.5,
                      fill_color=color, fill_opacity=0.12 if dashed else 0.55)
        if dashed:
            r = DashedVMobject(r, num_dashes=24).set_stroke(color, 2)
        g = VGroup(r)
        if w >= self.label_min:
            g.add(T(fmt(s) if label is None else label, FS.tiny if w < 1.0 else FS.small,
                    C.white if ours else C.text).move_to(r))
        g.lots, g.color_, g.kw = s, color, dict(dashed=dashed, ours=ours, label=label)
        return g

    def _xs(self, q):
        xs, x = [], self.x0
        for b in q:
            xs.append(x + b[0].width / 2)
            x += b[0].width + self.gap
        return xs

    def _layout(self, q):
        for b, x in zip(q, self._xs(q)):
            b.move_to([x, self.y, 0])

    def _reflow(self):
        return [b.animate.move_to([x, self.y, 0]) for b, x in zip(self.q, self._xs(self.q))]

    def right(self):
        return self.x0 + sum(b[0].width + self.gap for b in self.q)

    def block(self, i):
        return self.q[i]

    def intro(self, run_time=1.0):
        return step(self, LaggedStart(*[FadeIn(b, shift=0.2 * RIGHT) for b in self.q], lag_ratio=0.15),
                    run_time=run_time)

    def join(self, lots, color=C.grey, label=None, dashed=False, ours=False, run_time=0.8):
        """A new order arrives at the back of the queue (slides in from the right)."""
        b = self._block(lots, color, label, dashed, ours)
        b.move_to([self.right() + b[0].width / 2, self.y, 0])
        self.q.append(b)
        return step(self, into(self.blocks, FadeIn(b, shift=1.2 * LEFT)), run_time=run_time)

    def drop(self, i, run_time=0.8):
        """Order i is cancelled (or fully filled): it falls out, the queue behind it moves up."""
        b = self.q.pop(i)
        return Succession(out(self.blocks, b, shift=0.5 * DOWN, run_time=run_time * 0.5),
                          AnimationGroup(*self._reflow(), Wait(0.01), run_time=run_time * 0.5))

    def eat(self, lots, color=C.yellow, run_time=1.6):
        """FIFO fill of `lots`: paints the eaten part of the front orders, then removes them; a partly filled order
        shrinks to its remainder and keeps its place at the front."""
        paint, gone, rem = VGroup(), [], lots
        for b in list(self.q):
            if rem <= 0:
                break
            take = min(rem, b.lots)
            r = b[0]
            paint.add(Rectangle(width=r.width * take / b.lots, height=r.height, stroke_width=0, fill_color=color,
                                fill_opacity=0.9).align_to(r, LEFT).set_y(self.y).set_z_index(1))
            gone.append((b, take))
            rem -= take
        full = [b for b, t in gone if t == b.lots]
        for b in full:
            self.q.remove(b)
        last, take = gone[-1]
        tgt = list(self.q)
        if take < last.lots:                     # the partly filled order keeps its place and shrinks
            tgt[0] = self._block(last.lots - take, last.color_, **last.kw)
            last.lots -= take
        moves = [Transform(b, t.move_to([x, self.y, 0])) if t is not b else b.animate.move_to([x, self.y, 0])
                 for b, t, x in zip(self.q, tgt, self._xs(tgt))]
        return Succession(
            into(self.over, LaggedStart(*[GrowFromEdge(p, LEFT) for p in paint], lag_ratio=0.6), *paint),
            AnimationGroup(out(self.over, *paint), out(self.blocks, *full, shift=0.4 * DOWN), *moves),
            run_time=run_time)

    def cut(self, frac, color=C.yellow, ours_color=C.sky, ours=(), skip=(), run_time=1.0):
        """Pro-rata: the same bottom fraction of every order (except `skip`) is painted (orders in `ours`: ours_color);
        a dashed knife line marks the fraction."""
        idx = [k for k in range(len(self.q)) if k not in skip]
        self.slices = VGroup(*[Rectangle(width=self.q[k][0].width, height=self.h * frac, stroke_width=0,
                                         fill_color=ours_color if k in ours else color, fill_opacity=0.9)
                               .align_to(self.q[k][0], DOWN).align_to(self.q[k][0], LEFT).set_z_index(1) for k in idx])
        yk = self.y - self.h / 2 + self.h * frac
        self.knife = DashedLine([self.q[idx[0]][0].get_left()[0] - 0.3, yk, 0], [self.right() + 0.1, yk, 0],
                                color=color, stroke_width=3).set_z_index(1)
        return Succession(into(self.over, Create(self.knife), self.knife),
                          into(self.over, LaggedStart(*[GrowFromEdge(s, DOWN) for s in self.slices], lag_ratio=0.08),
                               *self.slices), run_time=run_time)

    def clear(self, run_time=0.5):
        """Remove the fill marks and the knife."""
        return out(self.over, *self.over, run_time=run_time)

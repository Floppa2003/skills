"""Order book ladder (DOM): one row per tick, quotes that go stale, get eaten from the outer end, re-quote, ghosts.

    from primitives.market.orderbook import OrderBook
    book = OrderBook(bids=[(4.874, 850), (4.873, 1200)], asks=[(4.875, 700), (4.876, 1300)], x=3.4, top=2.3,
                     title="exchange B", heads=("bid", "ask"), ours={"bid": (4.874, 300)}, us_label="us", pad=2)
    self.play(book.intro()); self.play(book.eat("bid", 1150, by="hidden", label="fastest"))
    self.play(book.quote("bid", 4.873)); self.play(book.reprice(2)); self.play(book.ghost("bid", 4.872, "not placed"))

Highest price on top, prices (C.text) in the middle column, bid volume LEFT, ask volume RIGHT (bar length ∝ lots;
max_lots = a full bar: give two books the same value to compare them). Head: title (FS.body, color= : the only
coloured text) over an optional heads=("bid", "ask") row. Others = other= (C.grey); our quote = us= (C.text) block
with us_label inside, at the INNER end of its row (back of the queue: aggressors eat a level from its OUTER end).
Crossed (bid rows above ask rows) and locked (one row) books read from the geometry. Runs of > gap empty ticks
collapse into one break row (//). Nothing is drawn beyond |x| = 6.58. tick / nd: price step and decimals (e.g. 0.001 / 3,
0.1 / 1). row_h < 0.3 (or prices=False): no price labels, a thin rule instead (a small-tick book next to a
big-tick one on one bps scale). Placement: x = centre; rows centred on y, or top= (the head's top: side-by-side books
with one top and row_h line up by price), or mid= (the mid-price at y = mid: two books on one mid-price line).
A normal mobject otherwise: FadeOut(book), book.animate.shift(v), move_to / next_to all work (intro() builds the bars).
Steps (return animations; side "bid" | "ask", prices as floats):
  intro()                                    title + heads, prices, levels grow out of the price column (ours too)
  eat(side, lots, by="other", price=None, label=None)   an aggressor (by: "other" grey, "us" white, "hidden" purple
      dashed; more via by={name: (colour, dashed)}) eats `lots` at the best level from the outer end: arrow in from
      outside, eaten chunk flashes, bar retreats (an emptied level is removed); reaching our quote shrinks it and pops
      our fill marker (▲ bid / ▼ ask) across the price column. ValueError if the outer edge leaves < 0.6 for the arrow.
  cancel(side, price, lots=None)             others cancel (the outer chunk drifts up and fades)
  add_lots(side, price, lots)                others add (a new level grows out of the price column)
  quote(side, price, lots=None) / pull(side) our quote moves / appears (back of that queue) / is cancelled
  ghost(side, price, text=None, lots=None)   the quote we do NOT place: dashed outline in a slot at the inner end
  label(side, price, text, where="out"|"across"|"up"|"down"|"below")   "below" = caption under the whole book
  mark(side, price, text=None, color=C.sky)  outline what is left of a level + a tag («10% left»)
  reprice(ticks, keep_ours=True)             the others' levels jump by `ticks` (rows must exist: pad >= |ticks|);
                                             our quotes stay where they were (stale); a short flash on the book
  clear_tags()                               labels / ghosts / marks go; ghost slots close
Geometry for overlays: y(price), mid_y(), x_inner(side), x_outer(side). Parts: .bar[(side, tick)] .me[side] .title
.heads .labels .bars .marks .tags; state .oth / .ours. A whole level eaten at once: eat(side, others + ours).

Source: latency film, common/orderbook.py OrderBook FROZEN v1 (2026-10); venue colours, «мы»,
«бид» / «аск» and aggressor colours made arguments 2026-11-11.
"""
from primitives.core.look import *

BAR = 0.62              # others' bar height / row height
GAP = 0.05              # gap between our block (or a ghost slot) and the others' bar of its row
PADT = 0.06             # padding around us_label inside our block
SAFE = FW / 2 - MARGIN - 0.03  # |x| of the frame's safe area, less 4 px: anti-aliased ink stays inside
BY = {"other": (C.grey, False), "us": (C.text, False), "hidden": (C.purple, True)}   # eat(by=): colour, dashed


def _inframe(t, m=SAFE):
    """Shift t sideways so that it stays within |x| <= m."""
    return t.shift(RIGHT * (min(0, m - t.get_right()[0]) + max(0, -m - t.get_left()[0])))


def _arrow(a, b, color, dash):
    """Arrow a -> b in the film's one look: dashed body (hidden / virtual) or solid, small solid tip."""
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    e = b - 0.17 * d
    body = dashed_line(a, e, color, 3) if dash else Line(a, e, stroke_color=color, stroke_width=3)
    tip = Triangle().set_stroke(width=0).set_fill(color, 1).stretch_to_fit_width(0.16).stretch_to_fit_height(0.2)
    tip.rotate(angle_of_vector(d) - PI / 2)
    tip.shift(b - tip.get_vertices()[0])
    return VGroup(body, tip)


class OrderBook(VGroup):
    """Price ladder of one venue, built at its final size. bids / asks: [(price, lots), ...]; ours={"bid": (price,
    lots), "ask": ...}: our resting quotes (inside those levels, at the inner end). tick: price step; nd: decimals of
    the price labels (3 -> «4,874», tick=0.1, nd=1 -> «1250,4»). prices=False (or row_h < 0.3): no price labels
    (thin rows). heads=("bid", "ask"): a header row over the two sides. max_lots: lots that fill a side's bar area (default: the
    largest level; give the same value to compare books). pad: empty ticks kept above / below the levels (room for
    reprice()); gap: longer runs of empty ticks inside the book collapse into one break row.
    Placement: x = centre; the rows centred on y, or the head (title + header row) with its top at top=, or the
    mid-price (halfway between the best bid and ask rows) at y = mid= (with top= the head stays at top, e.g. two books
    with one title row and one mid-price line; ValueError if the rows then reach into the head)."""

    def __init__(self, bids, asks, x=0.0, y=0.0, width=5.0, row_h=0.42, color=C.sky, tick=0.001, nd=3, title=None,
                 heads=None, prices=True, ours=None, max_lots=None, pad=0, gap=3, top=None, mid=None, us_label="",
                 other=C.grey, us=C.text, by=None):
        super().__init__()
        self.tick, self.nd, self.col, self.rh, self.W = tick, nd, color, row_h, width
        self.us_label, self.oc, self.uc, self.by = us_label, other, us, {**BY, "us": (us, False), **(by or {})}
        t = lambda p: int(round(p / tick))
        self.oth = {("bid", t(p)): q for p, q in bids} | {("ask", t(p)): q for p, q in asks}
        self.ours = {s: (t(p), q) for s, (p, q) in (ours or {}).items()}
        self.size = {s: q for s, (_, q) in self.ours.items()}     # our quote size (re-quote after a full fill)
        self.ghosts = {}                                          # (side, tick) -> reserved slot width
        ticks = sorted({k for _, k in self.oth} | {k for k, _ in self.ours.values()})
        keep = sorted({k + d for k in ticks for d in range(-pad, pad + 1)}, reverse=True)
        self.rows = []                                    # top -> bottom: tick, or None (break row)
        for k in keep:
            if self.rows and self.rows[-1] is not None and self.rows[-1] - k > 1:
                if self.rows[-1] - k > gap + 1:
                    self.rows.append(None)
                else:
                    self.rows += list(range(self.rows[-1] - 1, k, -1))
            self.rows.append(k)
        self.prices = prices and row_h >= 0.3
        self.pw = (T(fmt(max(ticks) * tick, nd), FS.label).width + 0.36) if self.prices else 0.2
        self.sw = (width - self.pw) / 2                   # bar area per side
        self.k = 0.94 * self.sw / (max_lots or max([*self.oth.values()] + [q for _, q in self.ours.values()]))
        self.H = len(self.rows) * row_h
        mt = T(us_label or "x", FS.label, C.bg)
        self.us_txt = bool(us_label) and mt.height + 2 * PADT <= 0.95 * row_h      # the label fits with its padding
        self.us_min = mt.width + 2 * PADT if self.us_txt else 0.0
        self.us_h = max(row_h * BAR, mt.height + 2 * PADT) if self.us_txt else row_h * BAR
        # head: title (FS.body, color) over the heads row (FS.small), placed by their baselines
        ab, db, _ = line_metrics(FS.body)
        as_, ds, _ = line_metrics(FS.small)
        ht_title, ht_heads = (ab + db + 0.15 if title else 0.0), (as_ + ds + 0.12 if heads else 0.0)
        if mid is not None:
            y = mid - (self._ry(self._row(self._best("bid"))) + self._ry(self._row(self._best("ask")))) / 2
        elif top is not None:
            y = top - ht_title - ht_heads - self.H / 2
        head = top if top is not None else y + self.H / 2 + ht_title + ht_heads
        if y + self.H / 2 > head - ht_title - ht_heads + 1e-6:
            raise ValueError(f"OrderBook: the rows reach {y + self.H / 2 - head + ht_title + ht_heads:.2f} into the "
                             f"title / header row (lower mid=, higher top=, smaller row_h or fewer levels)")
        self.F = Frame([x, y, 0])
        self.title = text_block(title, FS.body, self.col).shift([x, head - ab, 0]) if title else VGroup()
        c, yh = self.pw / 2 + self.sw / 2, head - ht_title - as_
        self.heads = VGroup(*[text_block(s, FS.small, C.dim).shift([x + d * c, yh, 0])
                              for s, d in zip(heads, (-1, 1))]) if heads else VGroup()
        self.labels = VGroup(*[put_text(T(fmt(k * tick, nd), FS.label, C.text), self.F.p(0, self._ry(i)), ORIGIN,
                                        FS.label) for i, k in enumerate(self.rows) if k is not None]) \
            if self.prices else VGroup()
        brk = VGroup()
        for i, k in enumerate(self.rows):
            if k is None:
                c = self.F.p(0, self._ry(i))
                brk.add(*[Line(c + [-0.12 + d, -0.08, 0], c + [0.12 + d, 0.08, 0]) for d in (-0.07, 0.07)])
        self.breaks = brk.set_stroke(C.dim, 2)
        self.rule = Line(self.F.p(0, self.H / 2), self.F.p(0, -self.H / 2), stroke_color=C.faint, stroke_width=2) \
            if not self.prices else VGroup()
        self.bars, self.marks, self.tags = VGroup(), VGroup(), VGroup()
        self.bar = {key: self._oth_rect(key) for key in self.oth}
        self.me = {s: self._our_rect(s) for s in self.ours}
        self.add(self.F.o, self.F.u, self.title, self.heads, self.labels, self.breaks, self.rule, self.bars,
                 self.marks, self.tags)

    # ------------------------------------------------------------------------------------------ geometry
    def _ry(self, i):
        return self.H / 2 - (i + 0.5) * self.rh

    def _row(self, k):
        return self.rows.index(k)

    def _t(self, p):
        return int(round(p / self.tick))

    def y(self, price):
        """Scene y of a price row."""
        return self.F.p(0, self._ry(self._row(self._t(price))))[1]

    def mid_y(self):
        """Scene y halfway between the best bid and the best ask rows."""
        return (self.y(self._best("bid") * self.tick) + self.y(self._best("ask") * self.tick)) / 2

    def x_inner(self, side):
        """Scene x where side's bars start (next to the price column)."""
        return self.F.p((-1 if side == "bid" else 1) * self.pw / 2)[0]

    def x_outer(self, side):
        """Scene x of the book's outer edge on that side."""
        return self.F.p((-1 if side == "bid" else 1) * self.W / 2)[0]

    def _best(self, side):
        ks = [k for (s, k), q in self.oth.items() if s == side and q > 0] + \
             [k for s, (k, q) in self.ours.items() if s == side and q > 0]
        return max(ks) if side == "bid" else min(ks)

    def _seg(self, side, k, u0, u1, h=None):
        """Rectangle on row k of `side` from u0 to u1 units out from the inner edge (min width 1e-3), height h
        (default: the others' bar)."""
        s = -1 if side == "bid" else 1
        x0, x1 = s * (self.pw / 2 + u0), s * (self.pw / 2 + u1)
        return Rectangle(width=max(abs(x1 - x0), 1e-3), height=h or self.rh * BAR).move_to(
            self.F.p((x0 + x1) / 2, self._ry(self._row(k))))

    def _ours_on(self, side, k):
        return side in self.ours and self.ours[side][0] == k and self.ours[side][1] > 0

    def _us_w(self, side):
        """Width of our block: its lots, at least the padded us_label."""
        return max(self.ours[side][1] * self.k, self.us_min)

    def _start(self, side, k):
        """Units out from the price column where row k's others' bar starts: after our block and a ghost slot."""
        u = self._us_w(side) + GAP if self._ours_on(side, k) else 0.0
        return u + (self.ghosts[(side, k)] + GAP if (side, k) in self.ghosts else 0.0)

    def _outer(self, side, k):
        """Units out to the outer end of row k's ink (others' bar, else our block / ghost slot)."""
        q, a = self.oth.get((side, k), 0), self._start(side, k)
        return a + q * self.k if q else max(0.0, a - GAP)

    def _oth_rect(self, key):
        a = self._start(*key)
        return self._seg(*key, a, a + self.oth[key] * self.k).set_stroke(width=0).set_fill(self.oc, 1)

    def _our_rect(self, side):
        r = self._seg(side, self.ours[side][0], 0, self._us_w(side), self.us_h).set_stroke(width=0).set_fill(self.uc, 1)
        return VGroup(r, T(self.us_label, FS.label, C.bg).move_to(r) if self.us_txt else VectorizedPoint(r.get_center()))

    def _tag_at(self, side, k, text, color, where="out"):
        """Label for row k: beyond the bar's outer end ("out"; if it would stick out of the book by > 0.6, "across"),
        on the other side of the price column ("across": that side of a bid row is empty unless the book is
        crossed / locked; on our quote's row it keeps 0.5 off the column, the slot of eat()'s fill marker), over /
        under the row ("up" / "down": must fit in that side's half), or centred under the whole book ("below": a
        caption for the book's state, e.g. «locked: bid = ask»). Kept inside the safe area."""
        t = T(text, FS.label, color)
        s, yk = (-1 if side == "bid" else 1), self._ry(self._row(k))
        x = s * (self.pw / 2 + self._outer(side, k) + 0.3)
        if where == "out" and abs(x) + t.width > self.W / 2 + 0.6:
            where = "across"
        if where == "out":
            put_text(t, self.F.p(x, yk), RIGHT if s < 0 else LEFT, FS.label)
        elif where == "across":
            g = 0.5 if self._ours_on(side, k) else 0.15
            put_text(t, self.F.p(-s * (self.pw / 2 + g), yk), LEFT if s < 0 else RIGHT, FS.label)
        elif where == "below":
            t.next_to(self.F.p(0, -self.H / 2), DOWN, buff=0.2)
        else:
            dy = (self.rh / 2 + 0.06 + t.height / 2) * (1 if where == "up" else -1)
            t.move_to(self.F.p(s * (self.pw / 2 + 0.1) + s * t.width / 2, yk + dy))
        return halo(_inframe(t))

    def _restack(self, side, k):
        """Others' bar on row k after our quote / a ghost slot arrived or left: Transform to its new start."""
        return [Transform(self.bar[(side, k)], self._oth_rect((side, k)))] if (side, k) in self.bar else []

    def _drop(self, m, side):
        """m (an emptied level's bar, our filled block) shrinks into its inner end and leaves the book: no sliver."""
        return out(self.bars, m, anim=Transform(m, m.copy().stretch(0, 0, about_edge=RIGHT if side == "bid" else LEFT)))

    # --------------------------------------------------------------------------------------------- steps
    def intro(self, run_time=1.2):
        """Title and header row, prices, then all levels grow out from the price column (ours too). The bars are
        (re)built here, so a book moved before intro() (shift / move_to) gets them in the right place."""
        self.bar = {key: self._oth_rect(key) for key in self.oth}
        self.me = {s: self._our_rect(s) for s in self.ours}
        grow = [into(self.bars, GrowBar(m, RIGHT if s == "bid" else LEFT), m) for (s, _), m in self.bar.items()] + \
               [into(self.bars, GrowBar(m, RIGHT if s == "bid" else LEFT), m) for s, m in self.me.items()]
        return intro_step(self, FadeIn(VGroup(self.title, self.heads)), FadeIn(self.labels), FadeIn(self.breaks),
                          Create(self.rule), AnimationGroup(*grow, lag_ratio=0.03), lag_ratio=0.25, run_time=run_time)

    def eat(self, side, lots, by="other", price=None, label=None, run_time=1.6):
        """An aggressor eats `lots` at the best level of `side` (or `price`) from the OUTER end: its arrow comes in
        from outside (by="hidden": purple dashed, "other": grey, "us": white; its tail stops at the safe area, and
        ValueError if the book's outer edge leaves < 0.6 for it), the eaten chunk flashes yellow and the bar end
        retreats (an emptied level's bar is removed); if our quote is reached it shrinks too (gone when filled) and
        our white fill marker (▲ bid / ▼ ask) pops up across the price column until the arrow leaves.
        label: text at the arrow's tail (e.g. «fastest»); no room in the safe area: over a bid's / under an
        ask's arrow (the spread side of the row)."""
        k = self._best(side) if price is None else self._t(price)
        s, yk, key = (-1 if side == "bid" else 1), self._ry(self._row(k)), (side, k)
        if SAFE - s * self.x_outer(side) < 0.6:
            raise ValueError(f"OrderBook.eat: the {side} side's outer edge (x = {self.x_outer(side):.2f}) leaves < 0.6 "
                             f"for the arrow inside |x| <= {SAFE:.2f}: move the book in or make it narrower")
        out0 = self._outer(side, k)
        e_o = min(lots, self.oth.get(key, 0))
        e_u = min(lots - e_o, self.ours[side][1] if self._ours_on(side, k) else 0)
        col, dash = self.by[by]
        tip = self.F.p(s * (self.pw / 2 + out0 + 0.06), yk)
        x0 = self.F.p(s * (self.W / 2 + 0.9))[0]
        xa = min(x0, SAFE) if s > 0 else max(x0, -SAFE)
        a = _arrow([xa, tip[1], 0], tip, col, dash)
        tail = VGroup()
        if label:
            t = put_text(T(label, FS.label, col), [xa + 0.05 * s, tip[1], 0], LEFT if s > 0 else RIGHT, FS.label)
            if s * t.get_critical_point(RIGHT if s > 0 else LEFT)[0] > SAFE:     # no room beside the tail
                edge = RIGHT if s > 0 else LEFT
                t.move_to(a.get_critical_point(edge), aligned_edge=edge)        # 0.1 clear of the row's bar
                t.shift(UP * (self.rh * BAR / 2 + 0.1 + t.height / 2) * (1 if s < 0 else -1))
            tail = halo(_inframe(t))
        anims, fill = [], VGroup()
        if e_o:
            self.oth[key] -= e_o
            if self.oth[key]:
                anims.append(Transform(self.bar[key], self._oth_rect(key)))
            else:
                del self.oth[key]
                anims.append(self._drop(self.bar.pop(key), side))
        if e_u:
            q = self.ours[side][1] - e_u
            self.ours[side] = (k, q)
            anims.append(Transform(self.me[side], self._our_rect(side)) if q else self._drop(self.me.pop(side), side))
            fill = trade_marker("buy" if side == "bid" else "sell", 0.24, self.uc).move_to(
                self.F.p(-s * (self.pw / 2 + 0.25), yk))
            anims.append(into(self.marks, GrowFromCenter(fill), fill))
        chunk = self._seg(side, k, self._outer(side, k), out0).set_stroke(width=0).set_fill(opacity=0)
        seq = [into(self.marks, AnimationGroup(Create(a), FadeIn(tail)), a, tail),
               flash(chunk, buff=0.05, run_time=0.5), AnimationGroup(*anims), Wait(0.4),
               out(self.marks, a, tail, fill, run_time=0.6)]
        return step(self, Succession(*seq), run_time=run_time)

    def cancel(self, side, price, lots=None, run_time=1.0):
        """Others cancel `lots` (default all) at a level: that outer chunk drifts up and fades, the bar end retreats
        (a level cancelled to zero loses its bar)."""
        k = self._t(price)
        key = (side, k)
        q = self.oth[key] if lots is None else lots
        out0 = self._outer(side, k)
        ghost = self._seg(side, k, out0 - q * self.k, out0).set_stroke(width=0).set_fill(self.oc, 1)
        self.oth[key] -= q
        if self.oth[key]:
            bar = Transform(self.bar[key], self._oth_rect(key))
        else:
            del self.oth[key]
            bar = self._drop(self.bar.pop(key), side)
        return step(self, out(self.marks, ghost, shift=0.15 * UP), bar, run_time=run_time)  # never into(FadeOut)

    def add_lots(self, side, price, lots, run_time=0.8):
        """Others add `lots` at a level (a new level grows out of the price column)."""
        key = (side, self._t(price))
        new = key not in self.bar
        self.oth[key] = self.oth.get(key, 0) + lots
        m = self._oth_rect(key)
        if new:
            self.bar[key] = m
            return step(self, into(self.bars, GrowBar(m, RIGHT if side == "bid" else LEFT), m), run_time=run_time)
        return step(self, Transform(self.bar[key], m), run_time=run_time)

    def quote(self, side, price, lots=None, run_time=0.8):
        """Our quote on `side` goes to `price` (back of that level's queue; a resting one moves there), or appears
        (after pull() / a full fill). lots: default the last size."""
        k = self._t(price)
        old = self.ours[side] if side in self.me else None           # our block on screen
        self.size[side] = lots or self.size[side]
        self.ours[side] = (k, self.size[side])
        m = self._our_rect(side)
        anims = self._restack(side, k)
        if old is not None and old[0] != k:
            anims += self._restack(side, old[0])
        if old is not None:
            anims.append(Transform(self.me[side], m))
        else:
            self.me[side] = m
            anims.append(into(self.bars, GrowBar(m, RIGHT if side == "bid" else LEFT), m))
        return step(self, *anims, run_time=run_time)

    def pull(self, side, run_time=0.6):
        """Our quote on `side` is cancelled (fades; others close the gap)."""
        k, _ = self.ours.pop(side)
        m = self.me.pop(side)
        return step(self, out(self.bars, m), *self._restack(side, k), run_time=run_time)

    def ghost(self, side, price, text=None, lots=None, run_time=0.8):
        """The quote we do NOT place: white dashed outline + faint fill, our block's size, in a slot reserved at the
        inner end of the row (that row's others' bar slides outward: the ghost sits on the background), label across
        the price column (e.g. «not placed for 10 ms»). clear_tags() removes it and closes the slot."""
        k = self._t(price)
        w = max((lots or self.size.get(side, 0)) * self.k, self.us_min)
        u0 = self._us_w(side) + GAP if self._ours_on(side, k) else 0.0
        self.ghosts[(side, k)] = w
        r = self._seg(side, k, u0, u0 + w, self.us_h)
        g = dashed_box(r.width, r.height, self.uc, FILL_BT).move_to(r)
        parts = [*self._restack(side, k), into(self.marks, FadeIn(g), g)]
        if text:
            t = self._tag_at(side, k, text, self.uc, "across")
            parts.append(into(self.tags, FadeIn(t), t))
        return step(self, *parts, run_time=run_time)

    def label(self, side, price, text, where="out", color=None, run_time=0.6):
        """Tag for a level: beyond its bar ("out"), across the price column ("across"), over / under the row ("up" /
        "down"), or under the whole book ("below"; side / price unused), e.g.
        book.label("ask", 4.873, "stale quote", "across")."""
        t = self._tag_at(side, self._t(price), text, color or self.uc, where)
        return step(self, into(self.tags, FadeIn(t), t), run_time=run_time)

    def mark(self, side, price, text=None, color=C.sky, where="out", run_time=0.8):
        """Outline what is left of a level in `color` (e.g. sky) with a C.text tag (e.g. «10% left»)."""
        k = self._t(price)
        r = self._seg(side, k, 0, self._outer(side, k), self.us_h if self._ours_on(side, k) else None)
        box = SurroundingRectangle(r, buff=0.05, stroke_color=color, stroke_width=3, corner_radius=0.03)
        parts = [into(self.marks, Create(box), box)]
        if text:
            t = self._tag_at(side, k, text, C.text, where)
            parts.append(into(self.tags, FadeIn(t), t))
        return step(self, *parts, run_time=run_time)

    def reprice(self, ticks, keep_ours=True, run_time=1.0):
        """All of the others' levels re-price by `ticks` (the market jumps; rows must exist: pad >= |ticks|); our
        quotes stay at their old prices (keep_ours) - now off the market. A short yellow flash on the book."""
        self.oth = {(s, k + ticks): q for (s, k), q in self.oth.items()}
        self.bar = {(s, k + ticks): m for (s, k), m in self.bar.items()}
        if not keep_ours:
            self.ours = {s: (k + ticks, q) for s, (k, q) in self.ours.items()}
        anims = [Transform(m, self._oth_rect(key)) for key, m in self.bar.items()]
        if not keep_ours:
            anims += [Transform(m, self._our_rect(s)) for s, m in self.me.items()]
        frame = Rectangle(width=self.W + 0.2, height=self.H + 0.2).move_to(self.F.p(0, 0))
        return step(self, *anims, flash(frame, buff=0.0, run_time=run_time), run_time=run_time)

    def clear_tags(self, run_time=0.5):
        """Fade every label / ghost / mark added by the steps; ghost slots close (those bars slide back in)."""
        keys, self.ghosts = list(self.ghosts), {}
        return step(self, out(self.tags, *self.tags), out(self.marks, *self.marks),
                    *[a for key in keys for a in self._restack(*key)], run_time=run_time)

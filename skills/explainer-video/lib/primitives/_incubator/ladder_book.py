"""Order-book ladder (OrderBookView): vertical price ladder, aggregated bars or individual orders, trades through
the pro-rata allocation, sweeps, TOP crown, implied ghost blocks, spread bracket, optional implied-rate column.

    (incubator: not importable as is; see "Missing" below)
    book = OrderBookView(asks={50.20: 410, 50.25: 830}, bids={50.15: [300, 120, 340], 50.10: 1480}, tick=0.05,
                         tops={"bid": 50.15})
    self.play(book.intro()); self.play(book.trade(50.20, 150)); self.play(book.sweep(50.20))
    self.play(book.place(50.20, 90, "bid", top=True)); self.play(book.implied(50.15, 60))

Kept after the Phase 3 duplicate review (market/orderbook.py is the catalogue order book). Why kept: the per-order detailed mode (trades split by allocate(), TOP first) and the implied ghost blocks are not in
the catalogue order book (market/orderbook*) nor in market/queue_level. Built on the Keyed base class of
primitives/market/pro_rata_fill.py (keys -> morph, the same engine as ProRataQueue).
Missing: (1) project colours C.bid / C.ask (teal-green vs salmon: NOT colour-blind safe) / C.aggr / C.top / C.implied /
C.ours / C.sweep -> parameters with CVD-safe defaults (e.g. bid C.sky, ask C.orange, like vkit gain/loss);
(2) Russian texts ("тик/тика/тиков", rate column "%") -> arguments; (3) `price()` / `rate()` formatters of the source
film's style module (4-decimal exchange prices, rate = 100 - price); (4) demo + preview. Merge with market/orderbook if it covers
the same ground by then.

Source: order-matching film, common/book.py OrderBookView (2026-10); parked 2026-11-11.
"""
from primitives.market.pro_rata_fill import Keyed, _block, _band, _outline, _fade, allocate
from vkit.diagrams import *


def _ghost(x0, x1, y0, y1):
    """Implied liquidity: dashed purple outline + faint fill."""
    w, h = max(x1 - x0, 1e-3), y1 - y0
    r = RoundedRectangle(width=w, height=h, corner_radius=min(0.04, w / 2.01)).move_to([(x0 + x1) / 2, (y0 + y1) / 2, 0])
    dash = DashedVMobject(r.copy().set_stroke(C.implied, 3).set_fill(opacity=0), num_dashes=max(8, int(2 * (w + h) / 0.11)),
                          dashed_ratio=0.55)
    return VGroup(r.set_fill(C.implied, 0.24).set_stroke(width=0), dash)


class OrderBookView(Keyed):
    """Vertical price ladder: asks above, bids below; price labels on the left (optional implied-rate column),
    bars to the right (aggregated: one bar per level, length ~ total, number at the end; detailed=True: individual
    orders in time priority). Best bid/ask bright, other levels dimmed. Spread bracket with 'N тик(ов)'. Gold crown
    badge next to the level whose first order is TOP. Implied liquidity = dashed purple ghost after the real orders.

        book = OrderBookView(asks={50.20: 410, 50.25: 830, 50.30: 1250},
                             bids={50.15: [300, 120, 340], 50.10: 1480}, tick=0.05, tops={"bid": 50.15})
        self.play(book.intro())
        self.play(book.trade(50.20, 150))       # aggressor eats 150 lots at the best ask (yellow flash, bar shrinks)
        self.play(book.sweep(50.20))            # whole level eaten: bar vanishes, best ask moves up, spread widens
        self.play(book.place(50.20, 90, "bid", top=True))   # better bid inside the spread, gets the crown
        self.play(book.implied(50.15, 60))     # ghost implied block at 50.15
        self.play(book.resize(50.30, 900))         # resize a level (list = individual orders in detailed mode)
    Rows: prices from min to max given (or prices=(lo, hi)); fixed while the scene runs. Last trade numbers:
    book.last_alloc. book.row(p) -> mobjects of that row (for highlight/callout), book.best_price(side)."""

    ROW_KINDS = ("px", "rt", "bar", "sz", "isz", "imp", "eat")
    ORDER_KINDS = ("o", "on", "ours", "eat")

    def __init__(self, asks, bids, tick=0.05, prices=None, detailed=False, width=None, row=0.56, bar=0.4, rates=False,
                 tops=None):
        super().__init__()
        self.tick, self.detailed, self.rh, self.bh, self.rates = tick, detailed, row, bar, rates
        self._ids = itertools.count()
        self.levels = {}
        for side, book in (("ask", asks), ("bid", bids)):
            for p, s in book.items():
                self.levels[self._k(p)] = dict(side=side, orders=[self._new(int(x)) for x in np.atleast_1d(s)])
        ks = list(self.levels) if prices is None else [self._k(p) for p in prices]
        self.k_lo, self.k_hi = min(ks), max(ks)
        big = max(sum(o["size"] for o in lv["orders"]) for lv in self.levels.values())
        self.wfn = width or ((lambda s: max(0.34, 0.13 * s ** 0.5)) if detailed else (lambda s: 5.5 * s / big))
        self.tops = {"ask": None, "bid": None}
        for side, p in (tops or {}).items():
            self.tops[side] = self.levels[self._k(p)]["orders"][0]["id"]
        self.imp, self._eat, self.last_alloc = {}, {}, None
        self._set()
        self.center()

    def _k(self, p):
        return int(round(p / self.tick))

    def _new(self, size, owner=None, ours=False):
        return dict(id=next(self._ids), size=size, owner=owner, ours=ours)

    def _y(self, k):
        return (k - (self.k_lo + self.k_hi) / 2) * self.rh

    def best(self, side):
        ks = [k for k, lv in self.levels.items() if lv["side"] == side]
        return (min(ks) if side == "ask" else max(ks)) if ks else None

    def best_price(self, side):
        return self.best(side) * self.tick

    def _render(self):
        parts, bh = {}, self.bh
        ba, bb = self.best("ask"), self.best("bid")
        px_w = T(price(self.k_hi * self.tick), FS.label).width
        x_rate = -0.65 - px_w - 0.4
        x_spread = (x_rate - T(rate(self.k_hi * self.tick), FS.small).width if self.rates else -0.65 - px_w) - 0.3
        for k in range(self.k_lo, self.k_hi + 1):
            y, lv, best = self._y(k), self.levels.get(k), k in (ba, bb)
            parts["px", k] = T(price(k * self.tick), FS.label, C.text if best else C.dim if lv else C.faint).next_to(
                [-0.65, y, 0], LEFT, buff=0)
            if self.rates:
                parts["rt", k] = T(rate(k * self.tick), FS.small, C.dim if best else C.faint).next_to([x_rate, y, 0], LEFT, buff=0)
            if not lv:
                continue
            color, op = (C.ask if lv["side"] == "ask" else C.bid), (0.9 if best else 0.38)
            x = 0.0
            if self.detailed:
                for o in lv["orders"]:
                    w = self.wfn(o["size"])
                    parts["o", o["id"]] = _block(x, x + w, y - bh / 2, y + bh / 2, color, op)
                    if o["ours"]:
                        parts["ours", o["id"]] = _outline(x, x + w, y - bh / 2, y + bh / 2, width=3)
                    n = T(fmt(o["size"]), FS.tiny, C.bg if best else C.text, weight=BOLD)
                    if n.width < w - 0.1:
                        parts["on", o["id"]] = n.move_to([x + w / 2, y, 0]).set_z_index(3)
                    if o["id"] in self._eat:
                        parts["eat", o["id"]] = _band(x + w * (1 - self._eat[o["id"]] / o["size"]), x + w, y - bh / 2,
                                                      y + bh / 2, C.aggr, z=2)
                    x += w + 0.05
                x -= 0.05
            else:
                tot = sum(o["size"] for o in lv["orders"])
                x = self.wfn(tot)
                parts["bar", k] = _block(0, x, y - bh / 2, y + bh / 2, color, op)
                eaten = sum(self._eat.get(o["id"], 0) for o in lv["orders"])
                if eaten:
                    parts["eat", k] = _band(x * (1 - eaten / tot), x, y - bh / 2, y + bh / 2, C.aggr, z=2)
            if k in self.imp:
                w = self.wfn(self.imp[k])
                parts["imp", k] = _ghost(x + 0.07, x + 0.07 + w, y - bh / 2, y + bh / 2)
                x += 0.07 + w
            labels = [] if self.detailed else [("sz", fmt(sum(o["size"] for o in lv["orders"])), color if best else C.dim)]
            if k in self.imp:
                labels.append(("isz", "+" + fmt(self.imp[k]), C.implied))
            if labels:
                g = VGroup(*[T(t, FS.small, c) for _, t, c in labels]).arrange(RIGHT, buff=0.12).next_to([x, y, 0], RIGHT, 0.18)
                align_baselines(list(g), y - T("0", FS.small).height / 2)
                for (name, _, _), m in zip(labels, g):
                    parts[name, k] = m
            if self.tops[lv["side"]] == lv["orders"][0]["id"]:
                parts["crown", lv["side"]] = crown(0.3).move_to([-0.33, y, 0]).set_z_index(4)
        if ba is not None and bb is not None:
            ya, yb, n = self._y(ba), self._y(bb), ba - bb
            parts["spr", None] = VGroup(Line([x_spread, ya, 0], [x_spread, yb, 0]), Line([x_spread, ya, 0], [x_spread + 0.12, ya, 0]),
                                        Line([x_spread, yb, 0], [x_spread + 0.12, yb, 0])).set_stroke(C.dim, 2)
            parts["sprl", None] = T(f"{n} {plural(n, 'тик', 'тика', 'тиков')}", FS.small, C.dim).next_to(
                [x_spread, (ya + yb) / 2, 0], LEFT, buff=0.15)
        return parts

    # ---- animations
    def intro(self, lag=0.06):
        """Price column fades in, then bars grow from the left, best levels first."""
        ba, bb = self.best("ask"), self.best("bid")
        rows = sorted(self.levels, key=lambda k: min(abs(k - (ba or k)), abs(k - (bb or k))))
        bars = []
        for m in [m for k in rows for key, m in self.parts.items()
                  if key[0] in ("bar", "o") and (key[1] == k if key[0] == "bar" else key[1] in self._ids_at(k))]:
            end = m.copy()
            bars.append(Transform(m.stretch(1e-3, 0, about_edge=LEFT), end))     # grow to the right only
        later = ("sz", "isz", "on", "imp", "ours")
        return Succession(AnimationGroup(FadeIn(self._group(lambda key: key[0] not in ("bar", "o") + later)),
                                         LaggedStart(*bars, lag_ratio=lag), lag_ratio=0.3),
                          FadeIn(self._group(lambda key: key[0] in later), run_time=0.5))

    def _ids_at(self, k):
        return {o["id"] for o in self.levels[k]["orders"]} if k in self.levels else set()

    def trade(self, p, qty, run_time=1.4):
        """Aggressor of qty lots hits level p: the eaten parts flash yellow and vanish (detailed: per order via
        allocate, TOP first). qty >= level size -> level swept (row empties, best price moves). Numbers: self.last_alloc."""
        k = self._k(p)
        lv = self.levels[k]
        a = self.last_alloc = allocate([o["size"] for o in lv["orders"]], qty,
                                       top=0 if self.tops[lv["side"]] == lv["orders"][0]["id"] else None)
        self._eat = {o["id"]: f for o, f in zip(lv["orders"], a.fill) if f}
        flash = self._sync(run_time=0.35 * run_time)
        self._eat = {}
        for o, f in zip(lv["orders"], a.fill):
            o["size"] -= f
        lv["orders"] = [o for o in lv["orders"] if o["size"] > 0]
        if not lv["orders"]:
            del self.levels[k]
        if self.tops[lv["side"]] is not None and all(self.tops[lv["side"]] not in self._ids_at(j) for j in self.levels):
            self.tops[lv["side"]] = None
        return Succession(flash, self._sync(run_time=0.65 * run_time))

    def sweep(self, p, run_time=1.4):
        """The whole level p is eaten (FIFO sweep): flash, bar vanishes, best price moves."""
        return self.trade(p, sum(o["size"] for o in self.levels[self._k(p)]["orders"]), run_time)

    def place(self, p, size, side=None, top=False, owner=None, ours=False):
        """New order at price p (appended to the level's queue; creates the level, side required then).
        top=True: it becomes the TOP order of its side (crown flies there)."""
        lv = self.levels.setdefault(self._k(p), dict(side=side, orders=[]))
        o = self._new(size, owner, ours)
        lv["orders"].append(o)
        if top:
            self.tops[lv["side"]] = o["id"]
        return self._sync(enter=lambda key, m: m.shift(RIGHT * 0.6 * self.u).set_opacity(0))

    def resize(self, p, sizes, side=None):
        """Set level p to sizes (int or list of orders; existing orders keep their identity and order)."""
        k = self._k(p)
        lv = self.levels.setdefault(k, dict(side=side, orders=[]))
        sizes = [int(x) for x in np.atleast_1d(sizes)]
        lv["orders"] = lv["orders"][:len(sizes)] + [self._new(0) for _ in sizes[len(lv["orders"]):]]
        for o, s in zip(lv["orders"], sizes):
            o["size"] = s
        return self._sync()

    def implied(self, p, qty):
        """Show qty lots of implied liquidity at p as a purple dashed ghost after the real orders (0 removes it)."""
        k = self._k(p)
        self.imp.pop(k, None) if qty == 0 else self.imp.__setitem__(k, qty)
        return self._sync(enter=lambda key, m: m.shift(RIGHT * 0.4 * self.u).set_opacity(0))

    def row(self, p):
        """Mobjects of the row at price p."""
        k = self._k(p)
        ids = self._ids_at(k)
        return self._group(lambda key: (key[0] in self.ROW_KINDS and key[1] == k) or (key[0] in self.ORDER_KINDS and key[1] in ids))

    def level_point(self, p, x=0.0):
        """Scene point on the row of price p (x in local units from the bar baseline)."""
        return self.pt(x, self._y(self._k(p)))


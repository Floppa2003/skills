"""One price level as a queue, filled step by step by a pro-rata-with-TOP matching algorithm: TOP order, pro-rata cut, FIFO rest.

    from primitives.market.pro_rata_fill import ProRataQueue, allocate
    q = ProRataQueue([200, 25, 50, 10], top=0, owners={0: "fund", 1: "bank", 2: "us", 3: "HFT"}, ours=[2],
                     width=lambda s: max(0.6, 0.038 * s)).move_to(DOWN * 0.9)
    self.play(q.intro())                                   # orders appear in time order, the crown drops in
    a = q.fill(250)                                        # Alloc (a.top, a.raw, a.prorata, a.fifo, a.fill); q.steps
    for name in q.steps:                                   # arrive, top, cut, round, fifo, done  (or arrive, sweep, done)
        self.play(q.step(name))                            # one animation per step: sync each to a narration mark
    self.play(q.join(40, owner="HFT")); self.play(q.cancel(1)); self.play(q.modify(0, 120)); self.play(q.set_top(0))

The steps (the classic "pro-rata with TOP order" algorithm used by some exchanges for short-term rate futures and
their spreads; allocate() is the pure-python rule, allocate([200, 25, 50, 10], 250, top=0).fill == [200, 16, 29, 5],
the textbook example; self-test: python -m primitives.market.pro_rata_fill):
  arrive  the aggressor bar (width ~ qty) slides in above the queue with its caption (aggr_label)
  top     the TOP order's filled part turns gold, the crown leaves if it is filled completely; "N left" counter
  cut     scissors run along ONE horizontal line at height M/Q through all other orders: the same fraction of every
          order turns blue; raw shares ("14.7  29.4  5.9") appear above
  round   floor; slices < prorata_min (2) lots turn orange with a cross and drop back ("0")
  fifo    lots left by rounding (white) go to the first orders in time ("+2" pops in)
  sweep   (qty >= the whole level) every order is filled in time order, painted purple
  done    filled parts fly into the aggressor, then the queue settles to the remaining sizes
Related: market/queue_level.py (QueueLevel) is the light, generic level: FIFO eat / proportional cut / join /
drop of plain blocks, no exchange rules. Use ProRataQueue when the exact algorithm (TOP, rounding, FIFO
leftover) is the point; QueueLevel when only "front first" vs "everyone loses the same share" matters.
Queue rules of the algorithm: join = back of the queue; cancel TOP = no TOP; modify up = loses time priority (hops to the back)
and TOP; modify down keeps both.

Look: block width = width(lots) (default max(0.5, 0.03 * lots); big levels: lambda s: max(0.45, 0.12 * s ** 0.5)),
left -> right = time priority, size inside (above when the block is narrow), owner tag below, crown above the TOP
order, white outline + bold tag = "ours". Colours: color= the resting orders (default C.grey, one side at a time),
colors= dict overriding COLORS (aggr yellow, top gold, prorata blue, fifo white, sweep purple, zero orange + a cross,
ours white): meaning never rests on red vs green. Vertical room: the aggressor bar ~1.5 above the blocks + 0.4
caption; owner tags ~0.45 below. Methods must be called in play order (each returns ONE animation that morphs the
picture into the new model state). Position with .move_to / .scale as usual: geometry follows (Keyed base class).
Parts: q.block(i), q.order(i) (all parts of order i), q.aggressor() (during a fill), q.orders (model), q.fs.

Source: order-matching film, common/book.py allocate, Keyed, QueueView (2026-10); adapted for
the catalogue 2026-11-11 (CVD-safe colours, English default texts as arguments).
"""
import itertools
from dataclasses import dataclass

from vkit.diagrams import *

COLORS = dict(aggr=C.yellow, top=C.gold, prorata=C.blue, fifo=C.white, sweep=C.purple, zero=C.orange, ours=C.white)


@dataclass
class Alloc:
    sizes: list      # resting sizes in time priority
    qty: int         # aggressor quantity
    top: list        # TOP-step fill per order
    raw: list        # pro-rata share before rounding, q_i / Q * M
    prorata: list    # pro-rata fill after floor and the 2-lot minimum
    fifo: list       # FIFO-residual fill
    fill: list       # total fill per order
    sweep: bool      # qty >= displayed level qty -> whole level filled in time priority
    rest: int        # aggressor lots left over after a sweep

    @property
    def M(self):
        """Lots left for the pro-rata step."""
        return 0 if self.sweep else self.qty - sum(self.top)


def allocate(sizes, qty, top=None, prorata_min=2):
    """Pro-rata with TOP (outrights, calendar spreads, butterflies of short-term rate futures).
      sweep: qty >= sum(sizes) -> every order is filled in time priority (FIFO exception), rest = qty - sum(sizes)
      1) TOP: the TOP order (index `top`) fills first, up to its size
      2) pro-rata: the remaining M lots; every other order gets floor(q_i / Q * M), Q = their total; < prorata_min -> 0
      3) FIFO: lots left over by rounding go to orders in time priority, up to their unfilled size
    allocate([200, 25, 50, 10], 250, top=0).fill == [200, 16, 29, 5]      (textbook example)"""
    n = len(sizes)
    if qty >= sum(sizes):
        return Alloc(list(sizes), qty, [0] * n, [0.0] * n, [0] * n, list(sizes), list(sizes), True, qty - sum(sizes))
    tp = [min(s, qty) if i == top else 0 for i, s in enumerate(sizes)]
    left = [s - t for s, t in zip(sizes, tp)]
    m, Q = qty - sum(tp), sum(left)
    pr = [l * m // Q if l * m // Q >= prorata_min else 0 for l in left]
    ff, r = [], m - sum(pr)
    for l, p in zip(left, pr):
        ff.append(min(r, l - p))
        r -= ff[-1]
    return Alloc(list(sizes), qty, tp, [l * m / Q for l in left], pr, ff, [a + b + c for a, b, c in zip(tp, pr, ff)],
                 False, 0)


# ------------------------------------------------------------------------------------------- primitives


def _block(x0, x1, y0, y1, color, opacity=0.88, r=0.04):
    """Order block (rounded rectangle) in local coordinates."""
    w, h = max(x1 - x0, 1e-3), max(y1 - y0, 1e-3)
    m = RoundedRectangle(width=w, height=h, corner_radius=min(r, w / 2.01, h / 2.01))
    return m.set_fill(color, opacity).set_stroke(color, 1.5).move_to([(x0 + x1) / 2, (y0 + y1) / 2, 0])


def _band(x0, x1, y0, y1, color, z=1):
    """Flat coloured region drawn over a block (filled part)."""
    m = Rectangle(width=max(x1 - x0, 1e-3), height=max(y1 - y0, 1e-3)).set_fill(color, 1).set_stroke(width=0)
    return m.move_to([(x0 + x1) / 2, (y0 + y1) / 2, 0]).set_z_index(z)


def _outline(x0, x1, y0, y1, color, width=4):
    """'Our order' outline drawn on top of a block and its fills."""
    return _block(x0, x1, y0, y1, color, 0).set_stroke(color, width).set_z_index(2)


def _fade(key, m):
    return m.set_opacity(0)


def _hop(start, end, alpha, height=0.9):
    """Transform path: straight move plus an upward bump, no rotation (an order jumping over the queue)."""
    return start + alpha * (end - start) + np.array([0, height * np.sin(PI * alpha), 0])


class Keyed(VGroup):
    """VGroup whose parts are addressed by keys (kind, id). Subclasses implement _render() -> {key: mobject} in LOCAL
    coordinates; _sync() morphs the current parts into that state. The local frame follows the group when the scene
    moves/scales it: local (0, 0) = self._o, one local unit = self.u scene units."""

    def __init__(self):
        super().__init__()
        self.parts, self.last, self._dead = {}, {}, []
        self._o, self._u = VectorizedPoint(ORIGIN), VectorizedPoint(0.1 * RIGHT)
        self.add(self._o, self._u)

    @property
    def u(self):
        return np.linalg.norm(self._u.get_center() - self._o.get_center()) / 0.1

    def pt(self, x, y):
        """Local -> scene coordinates."""
        return self._o.get_center() + self.u * np.array([x, y, 0.0])

    def _place(self, m):
        return m.scale(self.u, about_point=ORIGIN).shift(self._o.get_center())

    def _set(self):
        for k, m in self._render().items():
            self.parts[k] = self.last[k] = self._place(m)
            self.add(m)

    def _sync(self, enter=_fade, exit=_fade, run_time=1.0, arc_ids=(), **kw):
        """Animate to self._render(): same key -> Transform; changed Text -> slide + cross-fade; new key -> from
        enter(key, copy_of_target); vanished key -> into exit(key, copy_of_last_state). Scene coordinates.
        Parts whose id is in arc_ids hop over the others."""
        target = {k: self._place(m) for k, m in self._render().items()}
        self.remove(*self._dead)
        self._dead, anims = [], []
        for k in [k for k in self.parts if k not in target]:
            m = self.parts.pop(k)
            anims.append(Transform(m, exit(k, self.last.pop(k).copy())))
            self._dead.append(m)
        for k, t in target.items():
            path = {"path_func": _hop} if k[1] in arc_ids else {}
            if k not in self.parts:
                m = self.parts[k] = enter(k, t.copy())
                self.add(m)
                anims.append(Transform(m, t))
            elif getattr(self.last[k], "text", None) != getattr(t, "text", None):
                old = self.parts[k]
                anims.append(Transform(old, self.last[k].copy().move_to(t).set_opacity(0), **path))
                self._dead.append(old)
                m = self.parts[k] = t.copy().move_to(self.last[k]).set_opacity(0)
                self.add(m)
                anims.append(Transform(m, t, **path))
            else:
                anims.append(Transform(self.parts[k], t, **path))
            self.last[k] = t
        return AnimationGroup(*anims, run_time=run_time, **kw)

    def _group(self, pred):
        return VGroup(*[m for k, m in self.parts.items() if pred(k)])


# ------------------------------------------------------------------------------------------- QueueView
BANDS = ("btop", "bpr", "bff", "bsw")


class ProRataQueue(Keyed):
    def __init__(self, sizes, top=None, owners=None, ours=(), width=None, height=0.62, gap=0.07, color=C.grey,
                 colors=None, aggr_label="buy", left_text=None, prorata_min=2):
        super().__init__()
        self.col, self.h, self.gap, self.c = color, height, gap, dict(COLORS, **(colors or {}))
        self.aggr_label, self.prorata_min = aggr_label, prorata_min
        self.left_text = left_text or (lambda n: f"{fmt(n)} left")
        self.wfn = width or (lambda s: max(0.5, 0.03 * s))
        self._ids, owners = itertools.count(), owners or {}
        self.orders = [dict(id=next(self._ids), size=s, owner=owners.get(i), ours=i in ours) for i, s in enumerate(sizes)]
        self.top_id = None if top is None else self.orders[top]["id"]
        self.fs = None      # running fill: dict(alloc, done=set of finished steps, blade)
        self._set()
        self.center()

    # ---- layout
    def _spans(self):
        x, out = 0.0, []
        for o in self.orders:
            w = self.wfn(o["size"])
            out.append((x, x + w))
            x += w + self.gap
        return out

    def _aggr_geom(self):
        """Aggressor bar: x0, x1, y_center, height (local)."""
        return 0.0, self.wfn(self.fs["alloc"].qty), self.h / 2 + 1.2, 0.5

    def _render(self):
        h, parts, fs = self.h, {}, self.fs
        taken = fs is not None and "taken" in fs["done"]      # fills removed, blocks drained to what is left
        for k, (o, (x0, x1)) in enumerate(zip(self.orders, self._spans())):
            i, cx, s = o["id"], (x0 + x1) / 2, o["size"]
            rem = s - fs["alloc"].fill[k] if taken else s
            if rem == 0:
                continue
            y1 = -h / 2 + rem / s * h
            parts["blk", i] = _block(x0, x1, -h / 2, y1, self.col)
            if o["ours"]:
                parts["ours", i] = _outline(x0, x1, -h / 2, y1, self.c["ours"])
            if not taken:
                num = T(fmt(s), FS.small, C.bg, weight=BOLD).move_to([cx, 0, 0]).set_z_index(3)
                if num.width > x1 - x0 - 0.12:
                    num.set_color(self.col).next_to([cx, h / 2, 0], UP, buff=0.12)
                parts["num", i] = num
            if o["owner"]:
                tag = T(o["owner"], FS.tiny, self.c["ours"] if o["ours"] else C.dim, weight=BOLD if o["ours"] else NORMAL)
                parts["own", i] = tag.move_to([cx, 0, 0]).shift(UP * (-h / 2 - 0.36 - baseline(tag)))   # common baseline
            if i == self.top_id and not (fs and "top" in fs["done"] and fs["alloc"].top[k] == s):
                parts["crown", None] = crown(0.42, self.c["top"]).next_to([cx, h / 2, 0], UP, buff=0.1).set_z_index(4)
        if fs:
            self._render_fill(parts, taken)
        return parts

    def _render_fill(self, parts, taken):
        a, done, h = self.fs["alloc"], self.fs["done"], self.h
        ax0, ax1, ay, ah = self._aggr_geom()
        parts["ag", None] = _block(ax0, ax1, ay - ah / 2, ay + ah / 2, self.c["aggr"], 0.95)
        parts["agn", None] = T(fmt(a.qty), FS.small, C.bg, weight=BOLD).move_to([(ax0 + ax1) / 2, ay, 0]).set_z_index(3)
        parts["agc", None] = T(self.aggr_label, FS.small, self.c["aggr"]).next_to(
            [ax0, ay + ah / 2, 0], UP, buff=0.12, aligned_edge=LEFT)
        c = 0
        for step, lots, color in [("top", sum(a.top), self.c["top"]), ("round", sum(a.prorata), self.c["prorata"]),
                                  ("fifo", sum(a.fifo), self.c["fifo"]), ("sweep", sum(a.fill) * a.sweep, self.c["sweep"])]:
            if step in done and lots:
                parts["ags", step] = _band(ax0 + (ax1 - ax0) * c / a.qty, ax0 + (ax1 - ax0) * (c + lots) / a.qty,
                                           ay - ah / 2, ay + ah / 2, color)
                c += lots
        if len(done) > 1 and a.qty > c:
            parts["agl", None] = T(self.left_text(a.qty - c), FS.small, self.c["aggr"]).next_to([ax1, ay, 0], RIGHT, buff=0.25)
        if self.fs["blade"] is not None:        # scissors waiting at the left end of the cut line
            x, y = self.fs["blade"]
            parts["blade", None] = icon("scissors", 0.5, C.white).move_to([x, y, 0]).set_z_index(6)
            parts["cutline", None] = Line([x - 0.01, y, 0], [x, y, 0], color=C.white, stroke_width=2.5).set_z_index(5)
        for k, (o, (x0, x1)) in enumerate(zip(self.orders, self._spans())):
            i, s, yb = o["id"], o["size"], h / 2
            bands, labels = [], []
            if taken:
                continue
            if "top" in done and a.top[k]:
                bands.append(("btop", a.top[k], self.c["top"]))
                labels.append(("ltop", fmt(a.top[k]), self.c["top"]))
            if "cut" in done and a.raw[k]:
                zero = a.prorata[k] == 0
                if "round" not in done:
                    bands.append(("bpr", a.raw[k], self.c["prorata"]))
                    labels.append(("lpr", fmt(a.raw[k], 1), self.c["prorata"]))
                else:
                    if not zero:
                        bands.append(("bpr", a.prorata[k], self.c["prorata"]))
                    elif "drop" not in done:
                        bands.append(("bpr", a.raw[k], self.c["zero"]))
                        parts["x", i] = icon("cross", 0.3, C.white, width=4).move_to(
                            [(x0 + x1) / 2, h / 2 - a.raw[k] / s * h / 2, 0]).set_z_index(4)
                    labels.append(("lpr", fmt(a.prorata[k]), self.c["zero"] if zero else self.c["prorata"]))
            if "fifo" in done and a.fifo[k]:
                bands.append(("bff", a.fifo[k], self.c["fifo"]))
                labels.append(("lff", "+" + fmt(a.fifo[k]), self.c["fifo"]))
            if "sweep" in done:
                bands.append(("bsw", s, self.c["sweep"]))
                labels.append(("lsw", fmt(s), self.c["sweep"]))
            for name, lots, color in bands:
                dh = min(max(lots / s * h, 0.1), yb + h / 2)     # keep a 1-2 lot FIFO band visible
                parts[name, i] = _band(x0, x1, yb - dh, yb, color)
                yb -= dh
            if labels:
                g = VGroup(*[T(t, FS.small, c) for _, t, c in labels]).arrange(RIGHT, buff=0.12).move_to([(x0 + x1) / 2, 0, 0])
                align_baselines(list(g), h / 2 + 0.2 + 0.5 * (("crown", None) in parts and i == self.top_id))
                for (name, _, _), m in zip(labels, g):
                    parts[name, i] = m

    # ---- simple queue operations
    def intro(self, lag=0.15):
        """Orders appear one by one in time order, then the crown drops in."""
        anims = [FadeIn(self._group(lambda k, i=o["id"]: k[1] == i), shift=0.3 * RIGHT) for o in self.orders]
        if ("crown", None) in self.parts:
            anims.append(FadeIn(self.parts["crown", None], shift=0.3 * DOWN))
        return LaggedStart(*anims, lag_ratio=lag)

    def join(self, size, owner=None, ours=False, top=False):
        """New order joins the back of the queue (slides in from the right); top=True -> it gets the crown."""
        o = dict(id=next(self._ids), size=size, owner=owner, ours=ours)
        self.orders.append(o)
        self.top_id = o["id"] if top else self.top_id
        return self._sync(enter=lambda k, m: m.shift(RIGHT * self.u).set_opacity(0))

    def cancel(self, i):
        """Order i leaves (drops out), the queue closes the gap. Cancelling the TOP order removes TOP (not passed on)."""
        o = self.orders.pop(i)
        self.top_id = None if o["id"] == self.top_id else self.top_id
        return self._sync(exit=lambda k, m: m.shift(DOWN * 0.5 * self.u).set_opacity(0))

    def modify(self, i, size):
        """Change order i's size. An increase loses time priority (order moves to the back) and TOP status;
        a decrease keeps both."""
        o, up = self.orders[i], size > self.orders[i]["size"]
        if up:
            self.orders.append(self.orders.pop(i))
            self.top_id = None if o["id"] == self.top_id else self.top_id
        o["size"] = size
        return self._sync(arc_ids={o["id"]} if up else ())

    def set_top(self, i=None):
        """Give the crown to order i (None removes it)."""
        self.top_id = None if i is None else self.orders[i]["id"]
        return self._sync()

    def block(self, i):
        """Block mobject of order i (for callouts/highlights)."""
        return self.parts["blk", self.orders[i]["id"]]

    def order(self, i):
        """All parts of order i (block, size, tag, fill bands/labels)."""
        return self._group(lambda k, j=self.orders[i]["id"]: k[1] == j)

    def aggressor(self):
        """Aggressor bar parts during a fill."""
        return self._group(lambda k: k[0] in ("ag", "agn", "agc", "ags", "agl"))

    # ---- the knife
    def fill(self, qty):
        """Start an aggressor fill of qty lots (pro-rata with TOP, TOP = the crowned order). Returns the Alloc;
        self.steps = names of the steps to play with self.step(name)."""
        top = next((k for k, o in enumerate(self.orders) if o["id"] == self.top_id), None)
        a = allocate([o["size"] for o in self.orders], qty, top=top, prorata_min=self.prorata_min)
        self.fs = dict(alloc=a, done=set(), blade=None)
        self.steps = (["arrive", "sweep", "done"] if a.sweep else
                      ["arrive"] + ["top"] * any(a.top) + ["cut", "round"] * (a.M > 0) + ["fifo"] * any(a.fifo) + ["done"])
        return a

    def fill_steps(self, qty):
        """Generator of (step_name, animation) for a whole fill; each animation is built when requested."""
        self.fill(qty)
        for name in list(self.steps):
            yield name, self.step(name)

    def step(self, name):
        """Animation for one fill step (see class docstring)."""
        if name == "cut":
            return self._cut()
        if name == "done":
            return self._settle()
        self.fs["done"].add(name)
        if name == "arrive":
            return self._sync(enter=lambda k, m: m.shift(LEFT * 1.5 * self.u).set_opacity(0), run_time=1.2)
        if name == "top":
            return self._sync(exit=lambda k, m: m.shift(UP * 0.5 * self.u).set_opacity(0), run_time=1.2)
        if name == "round" and 0 in [p for p, r in zip(self.fs["alloc"].prorata, self.fs["alloc"].raw) if r]:
            first = self._sync(run_time=1.0)
            self.fs["done"].add("drop")
            return Succession(first, Wait(0.3), self._sync(exit=lambda k, m: m.shift(DOWN * 0.3 * self.u).set_opacity(0),
                                                            run_time=0.6))
        if name == "fifo":      # the '+N' labels pop in so the small residual is noticed
            return self._sync(enter=lambda k, m: (m.scale(2.2) if k[0] == "lff" else m).set_opacity(0), run_time=1.0)
        return self._sync(run_time=1.0)

    def _cut(self):
        """Scissors run along one horizontal line at height M/Q through all non-TOP orders: the same fraction of every
        order turns blue (proportional cut); then the raw shares appear above."""
        a, h, spans = self.fs["alloc"], self.h, self._spans()
        ks = [k for k in range(len(spans)) if a.raw[k]]
        y = h / 2 - a.M / (sum(a.sizes) - sum(a.top)) * h
        x0, x1 = spans[ks[0]][0] - 0.55, spans[ks[-1]][1] + 0.45
        self.fs["blade"] = (x0, y)
        show = self._sync(run_time=0.5)
        self.fs["done"].add("cut")
        final = {k: self._place(m) for k, m in self._render().items() if k[0] == "bpr"}
        live = {}
        for k, b in final.items():
            live[k] = self.parts[k] = b.copy().stretch_to_fit_width(1e-3).align_to(b, LEFT)
            self.last[k] = b
            self.add(live[k])
        blade, line = self.parts["blade", None], self.parts["cutline", None]
        p0, p1 = self.pt(x0, y), self.pt(x1, y)

        def run(_, t):
            x = p0 + t * (p1 - p0)
            for k, b in final.items():
                live[k].become(b.copy().stretch_to_fit_width(np.clip(x[0] - b.get_left()[0], 1e-3, b.width)).align_to(b, LEFT))
            blade.move_to(x)
            line.put_start_and_end_on(p0, x)

        sweep = UpdateFromAlphaFunc(VGroup(blade, line, *live.values()), run, run_time=1.8, rate_func=smooth)
        self.fs["blade"] = None
        self.last["blade", None] = self.last["blade", None].copy().move_to(p1)
        self.last["cutline", None] = line.copy().put_start_and_end_on(p0, p1)
        return Succession(show, sweep, self._sync(run_time=0.8))

    def _settle(self):
        """1) filled parts fly into the aggressor, blocks drain to what is left; 2) the aggressor leaves and the
        queue settles: remaining sizes as full-height blocks, filled orders gone, gaps closed."""
        a = self.fs["alloc"]
        ax0, ax1, ay, _ = self._aggr_geom()
        target = self.pt((ax0 + ax1) / 2, ay)
        self.fs["done"].add("taken")
        take = self._sync(exit=lambda k, m: (m.scale(0.3).move_to(target) if k[0] in BANDS or k[0][0] == "l" else m)
                          .set_opacity(0), run_time=0.9)
        for o, f in zip(self.orders, a.fill):
            o["size"] -= f
        self.top_id = self.top_id if any(o["id"] == self.top_id and o["size"] for o in self.orders) else None
        self.orders = [o for o in self.orders if o["size"] > 0]
        self.fs = None
        settle = self._sync(exit=lambda k, m: (m.shift(UP * 0.4 * self.u) if k[0].startswith("ag") else m).set_opacity(0),
                            run_time=1.0)
        return Succession(take, settle)


if __name__ == "__main__":
    a = allocate([200, 25, 50, 10], 250, top=0)        # textbook "pro-rata with TOP" example
    assert (a.top, a.prorata, a.fifo, a.fill) == ([200, 0, 0, 0], [0, 14, 29, 5], [0, 2, 0, 0], [200, 16, 29, 5]), a
    b = allocate([100, 200, 300, 400], 291, top=0)     # a 4-order book: 100 + 42/63/84 + 2 FIFO
    assert b.fill == [100, 44, 63, 84], b
    c = allocate([100, 3, 40], 50)                     # 2-lot minimum: the 3-lot order gets 0 pro-rata, FIFO residual
    assert c.prorata == [34, 0, 13] and c.fifo == [3, 0, 0] and c.fill == [37, 0, 13], c
    d = allocate([30, 20], 60)                         # sweep: whole level in time priority, 10 left over
    assert d.sweep and d.fill == [30, 20] and d.rest == 10, d
    e = allocate([300, 50], 120, top=0)                # TOP absorbs everything
    assert e.fill == [120, 0] and e.M == 0, e
    print("allocate: all checks passed;", a)

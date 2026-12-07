"""LLM context as a column of coloured blocks by role: fills up, sorts by role, morphs, gets compacted.

    from primitives.chat.context_stack import ContextStack, ROLES
    st = ContextStack(vmax=400e3, refs=[(400e3, "window 400k", C.dim, False), (368e3, "compaction", C.text, True)])
    self.play(st.intro())
    self.play(st.push(("system", 9899, "tool descriptions"), ("user", 29, "«Hi!» ~30")))
    self.play(st.grow_steps([[("thinking", 900), ("tool_out", 4000)], ...], run_time=8))   # request by request
    self.play(st.sort_kinds())                          # blocks slide into role groups, one label + share per group
    self.play(st.crush(8800, "summary ~9k"))            # flash, collapse into a thin summary sheet, counter falls
    self.play(st.push(("tool_out", 30e3, "re-read files"), drop=True))

One request of the model = one column; blocks stand in request order from the bottom up (the newest lands on top),
height is honest (tokens / vmax). `blocks` / specs: [(role, tokens[, label]), ...]; `colors` maps role -> colour
(default ROLES: user yellow, system sky, thinking purple, answer white, tool_call sand, tool_out orange, image pink,
report blue, summary grey, other faint; for a red-green colour-blind viewer gold = orange and blue = purple, so the
main roles avoid those pairs; thinking vs report and image vs summary stay close: label them). Roles in `hairline` (default "user") get a fixed-width line on top of their
often sub-pixel block so they stay visible. `refs` = horizontal scale lines [(tokens, label, colour, dashed)] with labels
on the left. The monospace counter sits above the column (`cfmt` formats it); labels sit on the right with leaders
and never overlap (they are packed).
Methods (all return animations): intro(), push(*specs, drop=False), grow_steps(steps, totals=None, run_time),
morph_to(specs), sort_kinds(order=None, labels=None), crush(summary, label, text, first=()), highlight(*roles),
label(role, text), count_to(value, text=None). Parts: .blocks (each with .role .t0 .t1), .labels, .marks, .counter,
.over, .slot, .base; .total, .y_of(tokens), .top(), .blocks_of(*roles). ContextStack.mini(...) = no labels / counter.
Full height (5.5 units from y0=-2.75) plus the counter use y -2.75 ... +3.2: no heading at the same time.
Mobject updaters are suspended while a step plays: do not add your own updaters to its parts.

Source: agent-pool film, common/ap.py ContextStack (2026-10-18) + crush2 of
scenes/ch02_compaction.py (first= stage); adapted for the catalogue 2026-11-11.
"""
from vkit.charts import GrowBar, Num, _ink
from vkit.diagrams import *

ROLES = dict(user=C.yellow, system=C.sky, thinking=C.purple, answer=C.text, tool_call=C.sand, tool_out=C.orange,
             image=C.pink, report=C.blue, summary=C.grey, other=C.faint)   # deutan-separable for the 6 main roles


def pack_labels(ys, hs, gap=0.06, hi=np.inf):
    """Spread label centres ys (heights hs) apart by at least gap, keeping their order; the top one stays below hi."""
    o = np.argsort(ys, kind="stable")
    y, h = np.asarray(ys, float)[o], np.asarray(hs, float)[o]
    for i in range(1, len(y)):
        y[i] = max(y[i], y[i - 1] + (h[i - 1] + h[i]) / 2 + gap)
    if len(y) and y[-1] + h[-1] / 2 > hi:
        y[-1] = hi - h[-1] / 2
        for i in range(len(y) - 2, -1, -1):
            y[i] = min(y[i], y[i + 1] - (h[i] + h[i + 1]) / 2 - gap)
    res = np.empty_like(y)
    res[o] = y
    return res


def _spec(s):
    return s[0], float(s[1]), (s[2] if len(s) > 2 else None)


class _Span(VMobject):
    """Invisible label anchor = vertical span of a block group (after a sort); follows the blocks."""

    def __init__(self, st, blocks):
        super().__init__()
        self.st, self.bs = st, blocks

    def get_center(self):
        return np.array([0, self.st.y_of((self.bs[0].t0 + self.bs[-1].t1) / 2), 0])


class ContextStack(VGroup):
    def __init__(self, blocks=(), x=0.0, y0=-2.75, height=5.5, width=1.3, vmax=200e3, refs=(), colors=None,
                 hairline=("user",), counter=True, labels=True, scale_labels=True, size=FS.small, cfmt=fmt,
                 alert=C.text, summary_role="summary"):
        super().__init__()
        self.vmax, self.size, self.cfmt, self.show_labels = vmax, size, cfmt, labels
        self.colors, self.hair, self.alert, self.summary_role = dict(ROLES, **(colors or {})), hairline, alert, summary_role
        self.p0, self.p1 = VectorizedPoint([x - width / 2, y0, 0]), VectorizedPoint([x + width / 2, y0 + height, 0])
        self.total, self.ctext, self._anchor, self._lrole, self._op = 0.0, None, {}, {}, {}
        self.slot = Rectangle(width=width, height=height).set_fill(C.panel, 1).set_stroke(width=0)
        self.slot.move_to([x, y0 + height / 2, 0])
        self.base = Line([x - width / 2 - 0.14, y0, 0], [x + width / 2 + 0.14, y0, 0]).set_stroke(C.faint, 2.5)
        self.marks = VGroup()
        for v, txt, col, dashed in refs:
            a, b = [x - width / 2 - 0.22, self.y_of(v), 0], [x + width / 2 + 0.22, self.y_of(v), 0]
            ln = (DashedLine(a, b, dash_length=0.09) if dashed else Line(a, b)).set_stroke(col, 2.2)
            self.marks.add(ln)
            if scale_labels and txt:
                self.marks.add(T(txt, FS.tiny, col).next_to(ln, LEFT, buff=0.12))
        self.blocks, self.labels, self.over = VGroup(), VGroup(), VGroup()
        self.val = ValueTracker(0)
        self.counter = Num(cfmt(0), FS.label, C.text, ORIGIN, font=MONO)
        self.counter.place([x, self.y_of(vmax) + 0.3, 0])
        labs = []
        for s in blocks:
            b = self._new(*_spec(s))
            self.blocks.add(b)
            if b.label and labels:
                labs.append(self._label(b, b.label))
        for l, t in zip(labs, self._place(labs)):
            l.become(t)
            self.labels.add(l)
        self.val.set_value(self.total)
        self.counter.set(cfmt(self.total))
        self.add(self.p0, self.p1, self.slot, self.base, self.marks, self.blocks, self.over, self.labels)
        if counter:
            self.add(self.counter)

    @classmethod
    def mini(cls, blocks=(), **kw):
        """Small column: no labels, no counter, no scale texts (kw override, e.g. height=5.5, width=0.3)."""
        return cls(blocks, **dict(dict(height=2.4, width=0.45, labels=False, scale_labels=False, counter=False), **kw))

    # -- geometry
    def y_of(self, t):
        a, b = self.p0.get_y(), self.p1.get_y()
        return a + t / self.vmax * (b - a)

    def top(self):
        """Point at the top of the current fill, on the column axis."""
        return np.array([(self.p0.get_x() + self.p1.get_x()) / 2, self.y_of(self.total), 0])

    def _shape(self, role, t0, t1):
        x0, x1 = self.p0.get_x(), self.p1.get_x()
        y0, y1 = self.y_of(t0), self.y_of(t1)
        h = max(y1 - y0, 0.004)
        r = Rectangle(width=x1 - x0, height=h).move_to([(x0 + x1) / 2, (y0 + y1) / 2, 0])
        r.set_fill(self.colors[role], 1).set_stroke(C.bg, 1.2 if h > 0.06 else 0)
        g = VGroup(r)
        if role in self.hair:
            g.add(Line([x0, (y0 + y1) / 2, 0], [x1, (y0 + y1) / 2, 0]).set_stroke(self.colors[role], 3))
        return g

    def _new(self, role, t, label=None, t0=None):
        t0 = self.total if t0 is None else t0
        b = self._shape(role, t0, t0 + t)
        b.role, b.t0, b.t1, b.label = role, t0, t0 + t, label
        self.total = max(self.total, t0 + t)
        return b

    # -- labels
    def _label(self, anchor, text, role=None):
        role = role or anchor.role
        l = VGroup(Line(ORIGIN, 0.1 * RIGHT), T(text, self.size, _ink(self.colors[role])))
        self._anchor[id(l)], self._lrole[id(l)] = anchor, role
        return l

    def _place(self, labs):
        if not labs:
            return []
        ys = [self._anchor[id(l)].get_center()[1] for l in labs]
        py = pack_labels(ys, [l[1].height for l in labs], 0.07, self.y_of(self.vmax) + 0.15)
        xr, res = self.p1.get_x() + 0.42, []
        for l, y, ya in zip(labs, py, ys):
            t = l[1].copy()
            t.move_to([xr + t.width / 2, y, 0])
            res.append(VGroup(Line([self.p1.get_x() + 0.06, ya, 0], [xr - 0.08, y, 0]).set_stroke(C.faint, 1.5), t))
        return res

    def _relabel(self, new=()):
        labs, new_ids = list(self.labels) + list(new), {id(n) for n in new}
        anims = []
        for l, t in zip(labs, self._place(labs)):
            if id(l) in new_ids:
                l.become(t)
                anims.append(into(self.labels, FadeIn(l, shift=0.1 * LEFT), l))
            else:
                anims.append(Transform(l, t))
        return anims

    def blocks_of(self, *roles):
        """VGroup of the blocks of these roles (for your own moves / copies)."""
        return VGroup(*[b for b in self.blocks if b.role in roles])

    def label(self, role, text):
        """One extra label on the right for all blocks of a role (e.g. after a morph)."""
        return step(self, *self._relabel([self._label(self.blocks_of(role), text, role)]))

    def count_to(self, value, text=None, run_time=1.0):
        """Counter to value; text replaces the number at the end ('~9k'). With text the count runs linearly and, if the
        counter is already at value, the text shows at once."""
        v0 = [None]

        def f(m, a):
            if v0[0] is None:
                v0[0], self.ctext = self.val.get_value(), None
            self.val.set_value(v0[0] + (value - v0[0]) * a)
            if text and (a >= 1 or abs(value - v0[0]) < 1):
                self.ctext = text
            m.set(self.ctext or self.cfmt(self.val.get_value()))
        return UpdateFromAlphaFunc(self.counter, f, run_time=run_time, rate_func=linear if text else smooth)

    # -- steps
    def intro(self, run_time=1.5):
        """Slot, baseline and scale lines draw in; the initial blocks grow from the bottom, labels and counter fade in."""
        an = [FadeIn(self.slot), Create(self.base)] + [FadeIn(m) for m in (self.marks, self.labels) if len(m)]
        if len(self.blocks):
            an.append(LaggedStart(*[GrowBar(b, DOWN) for b in self.blocks], lag_ratio=0.25))
        if self.counter in self.submobjects:
            an.append(FadeIn(self.counter))
        return step(self, *an, lag_ratio=0.12, run_time=run_time)

    def push(self, *specs, drop=False, run_time=1.2, lag=0.25):
        """New blocks land on top in order (grow from below; drop=True: fall in from above, e.g. what is re-attached
        after a compaction). Labels re-pack, the counter counts up."""
        bs = [self._new(*_spec(s)) for s in specs]
        labs = [self._label(b, b.label) for b in bs if b.label and self.show_labels]
        grow = [into(self.blocks, FadeIn(b, shift=0.6 * DOWN) if drop else GrowBar(b, DOWN), b) for b in bs]
        return step(self, LaggedStart(*grow, lag_ratio=lag), *self._relabel(labs),
                    self.count_to(self.total, run_time=1 + (len(bs) - 1) * lag), run_time=run_time)

    def _fill(self, bs, levels, shown=None):
        """Reveal blocks bs as a fill level passes their middles; levels[k] = level at alpha k/n. The counter shows the
        level (or `shown`, same length: e.g. the exact request sizes)."""
        mids, ptr, n = [(b.t0 + b.t1) / 2 for b in bs], [0], len(levels) - 1
        shown = levels if shown is None else shown
        for b in bs:
            b.set_opacity(0)

        def f(m, a):
            u = a * n
            k = min(int(u), n - 1)
            lv = levels[k] + (levels[k + 1] - levels[k]) * (u - k)
            while ptr[0] < len(bs) and (mids[ptr[0]] <= lv or a >= 1):
                bs[ptr[0]].set_opacity(1)
                ptr[0] += 1
            self.val.set_value(shown[k] + (shown[k + 1] - shown[k]) * (u - k))
            self.ctext = None
            self.counter.set(self.cfmt(self.val.get_value()))
        return into(self.blocks, UpdateFromAlphaFunc(self.blocks, f, rate_func=linear), *bs)

    def grow_steps(self, steps, totals=None, run_time=8.0):
        """The stack climbs request by request: steps = [[(role, tokens), ...], ...] (what each request added; inside a
        step: the model's output first, then what came back). Equal time per step. totals = exact request sizes after
        each step: the counter passes every one of them."""
        lv, bs = [self.total], []
        for st in steps:
            bs += [self._new(*_spec(s)) for s in st if s[1] > 0]
            lv.append(self.total)
        shown = None if totals is None else [self.val.get_value()] + list(totals)
        return step(self, self._fill(bs, lv, shown), run_time=run_time)

    def morph_to(self, specs, run_time=3.0, labels=True):
        """Replace the stack by another request: the old blocks fade, the new ones are drawn bottom-up in true order
        (the counter counts with the fill), then their labels appear."""
        old, olab, over = list(self.blocks), list(self.labels), list(self.over)
        self.total = 0.0
        bs = [self._new(*_spec(s)) for s in specs]
        labs = [self._label(b, b.label) for b in bs if b.label and labels and self.show_labels]
        for l, t in zip(labs, self._place(labs)):
            l.become(t)
        return step(self, out(self.blocks, *old, run_time=0.6), out(self.labels, *olab), out(self.over, *over),
                    Succession(Wait(0.3), self._fill(bs, [0.0, self.total]),
                               *([AnimationGroup(*[into(self.labels, FadeIn(l), l) for l in labs], run_time=0.6)]
                                 if labs else [])), run_time=run_time)

    def sort_kinds(self, order=None, labels=None, shares=True, dashed=("thinking",), run_time=2.5):
        """Blocks slide into contiguous groups by role (order: roles bottom first, default by size). One label per
        group: labels={role: text}, else "<role> · <share>". Roles in `dashed` get a dashed outline (hidden things)."""
        tot = {}
        for b in self.blocks:
            tot[b.role] = tot.get(b.role, 0) + b.t1 - b.t0
        order = order or sorted(tot, key=lambda r: -tot[r])
        moves, acc, groups = [], 0.0, {}
        for r in order:
            for b in [b for b in self.blocks if b.role == r]:
                d = b.t1 - b.t0
                dy = self.y_of(acc + d / 2) - self.y_of((b.t0 + b.t1) / 2)
                if abs(dy) > 1e-4:
                    moves.append(b.animate.shift(dy * UP))
                b.t0, b.t1, acc = acc, acc + d, acc + d
                groups.setdefault(r, []).append(b)
        self.blocks.submobjects.sort(key=lambda b: b.t0)
        all_ = sum(tot.values())
        labs = []
        for r in order:
            text = (labels or {}).get(r) or (r.replace("_", " ") + (" · " + pct(tot[r] / all_, 1) if shares else ""))
            labs.append(self._label(_Span(self, groups[r]), text, r))
        for l, t in zip(labs, self._place(labs)):
            l.become(t)
        outl = []
        for r in dashed:
            if r in groups and self.y_of(tot[r]) - self.y_of(0) > 0.08:
                g = groups[r]
                y0, y1 = self.y_of(g[0].t0), self.y_of(g[-1].t1)
                rr = Rectangle(width=self.p1.get_x() - self.p0.get_x() + 0.08, height=y1 - y0)
                rr.move_to([(self.p0.get_x() + self.p1.get_x()) / 2, (y0 + y1) / 2, 0])
                outl.append(DashedVMobject(rr.set_stroke(self.colors[r], 2.5), num_dashes=int((rr.width + rr.height) * 9)))
        n = max(len(moves), 1)
        return step(self, out(self.labels, *self.labels, run_time=0.4),
                    AnimationGroup(*moves, lag_ratio=0.6 / n) if moves else Wait(0.1),
                    AnimationGroup(*[into(self.labels, FadeIn(l, shift=0.1 * LEFT), l) for l in labs],
                                   *[into(self.over, Create(o), o) for o in outl], lag_ratio=0.08),
                    lag_ratio=0.35, run_time=run_time)

    def crush(self, summary, label=None, text=None, first=(), run_time=2.4):
        """Compaction: the stack flashes `alert` and collapses into a thin summary sheet of `summary` tokens at the
        baseline (honest height); labels go; the counter falls (text replaces it at the end, e.g. '~9k'); the sheet's
        label appears. first=(roles): those blocks flash and vanish first (e.g. images and thinking are dropped)."""
        blocks, labs, over = list(self.blocks), list(self.labels), list(self.over)
        self.total = 0.0
        sheet = self._new(self.summary_role, summary)
        a = [b for b in blocks if b.role in first]
        rest = [b for b in blocks if b.role not in first]
        new = [self._label(sheet, label)] if label and self.show_labels else []
        for l, t in zip(new, self._place(new)):
            l.become(t)

        def flash(bs, rt):
            return AnimationGroup(*[b.animate.set_color(self.alert) for b in bs], run_time=rt)
        lead = 0.0
        pre = []
        if a:
            lead = 0.95
            pre = [out(self.blocks, *a, anim=Succession(flash(a, 0.35), Wait(0.1),
                                                        FadeOut(VGroup(*a), scale=0.92, run_time=0.5)))]
        squash = out(self.blocks, *rest, anim=Succession(*([Wait(lead)] if a else []), flash(rest, 0.5), Wait(0.15),
                                                         Transform(VGroup(*rest), sheet.copy(), run_time=1.2)))
        return step(self, out(self.labels, *labs, run_time=0.4), out(self.over, *over, run_time=0.4), *pre,
                    Succession(squash, into(self.blocks, FadeIn(sheet, run_time=0.05), sheet),
                               *[into(self.labels, FadeIn(l, shift=0.1 * LEFT, run_time=0.5), l) for l in new]),
                    Succession(Wait(0.65 + lead), self.count_to(summary, text, run_time=1.2)),
                    run_time=run_time + lead)

    def highlight(self, *roles, level=0.18, run_time=0.8):
        """Dim every block (and label) whose role is not in roles; highlight() with no roles restores all."""
        items = [(b, b.role) for b in self.blocks] + [(l, self._lrole[id(l)]) for l in self.labels]
        tgt = {id(m): (1.0 if not roles or r in roles else level) for m, r in items}
        start = {id(m): self._op.get(id(m), 1.0) for m, _ in items}

        def f(g, a):
            for m, _ in items:
                o = start[id(m)] + (tgt[id(m)] - start[id(m)]) * a
                m.set_opacity(o)
                self._op[id(m)] = o
        return step(self, UpdateFromAlphaFunc(self.blocks, f, run_time=run_time))

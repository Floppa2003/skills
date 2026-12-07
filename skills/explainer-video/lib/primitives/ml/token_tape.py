"""Token history strip: a row of tokens ending at "now" that folds old tokens into blocks, repeats, inserts, cuts.

    from primitives.ml.token_tape import TokenTape
    tp = TokenTape([("tok", 64), ("tok", 64)])             # spec items oldest first; the last touches "now"
    self.play(tp.intro(), tp.counter("tokens"))            # live counter "128 tokens" above the left end
    self.play(tp.fold(0, 64, block=16))                     # 64 old tokens glide into 4 blocks of 16
    self.play(tp.label((0, 4), "4 blocks of 16"))          # bracket + text under a span
    self.play(tp.repeat([0, 1, 2, 3], 4))                  # each block duplicated x4 in place
    self.play(tp.insert(tp.n, [("event", 6)]))             # new tokens next to "now" (src=i: they fly out of token i)
    self.play(tp.cut(0, 8)); self.play(tp.refit())         # truncate old history; spread over the full width again
    self.play(tp.highlight("event")); self.play(tp.reset())

Spec items: (kind, n) = n unit tokens; (kind, size, count) = count tokens of `size` units each; (kind, [s0, s1, ...]) =
tokens of the given sizes. Bar width ~ max(1, log2(size)). kinds = {kind: colour} (default tok sky, blk blue, event
yellow, ctx purple); fold() makes `fold_kind` blocks. The row is right-anchored at "now"; it never grows past the
left bound of `width`: tokens get thinner instead (hundreds of tokens become a near-solid band; <= 150 for close-ups).
Indices are positions in the CURRENT row (0 = oldest): tp.n, tp.kinds(), tp.seg_range(s) (tokens of spec item s),
tp.token(i). counter(kind) = "tokens" (count) or "reach" (sum of sizes of reach_kinds, repeat copies excluded); its
text is a function of the number (default English). Layout steps (fold / repeat / insert / cut / refit) fade the
labels: re-label afterwards. Labels wider than their span may hit a neighbour: use side=UP or lane=1.

Source: transformers film, common/tape.py Tape (2026-11-09); adapted 2026-11-11.
"""
from primitives.story.fades import Dim, Reveal, hide
from vkit.charts import Num
from vkit.diagrams import *

KINDS = {"tok": C.sky, "blk": C.blue, "event": C.yellow, "ctx": C.purple}
TOKEN_GAP = 0.4               # gap between neighbouring tokens, in unit-token widths


def _units(size):
    return max(1.0, np.log2(size))


def _expand(spec, seg0=0):
    """spec -> list of token dicts (kind, size, units, seg)."""
    toks = []
    for s, it in enumerate(spec):
        sizes = list(it[1]) if isinstance(it[1], (list, tuple)) else [it[1]] * it[2] if len(it) == 3 else [1] * it[1]
        toks += [dict(kind=it[0], size=z, units=_units(z), seg=seg0 + s) for z in sizes]
    return toks


class TokenTape(VGroup):
    def __init__(self, spec, kinds=None, width=11.0, center=ORIGIN, height=0.9, u_max=0.16, now_label="now",
                 fold_kind="blk", reach_kinds=("tok", "blk"), tokens_text=None, reach_text=None):
        super().__init__()
        self.colors, self.fold_kind, self.reach_kinds = kinds or KINDS, fold_kind, reach_kinds
        self.texts = {"tokens": tokens_text or (lambda n: f"{fmt(n)} {'token' if n == 1 else 'tokens'}"),
                      "reach": reach_text or (lambda n: f"covers {fmt(n)}")}
        self.H = height
        total = sum(t["units"] for t in _expand(spec))
        self.u = min(u_max, width / total)
        self.anchor = VectorizedPoint([center[0] + total * self.u / 2, center[1], 0])  # "now" point (moves with us)
        self.span = self.anchor.get_x() - (center[0] - width / 2)                     # max length of the row
        self.nseg = len(spec)
        self.items = _expand(spec)
        self.toks, self.lab, self.cnt = VGroup(), VGroup(), VGroup()
        self.counters = []
        for it, (cx, bw) in zip(self.items, self._geom()):
            it["mob"] = hide(self._bar(it["kind"], cx, bw))
            it["shown"] = False
            self.toks.add(it["mob"])
        xn = self.xn
        self.now_line = Line([xn + 0.13, self.y - height / 2 - 0.12, 0], [xn + 0.13, self.y + height / 2 + 0.12, 0],
                             color=C.text, stroke_width=3)
        self.now_text = T(now_label, FS.label, C.text).next_to(self.now_line, UP, buff=0.12)
        self.now = hide(VGroup(self.now_line, self.now_text))
        self.add(self.anchor, self.toks, self.now, self.lab, self.cnt)

    # ------------------------------------------------------------------------------------------ geometry
    @property
    def xn(self):
        return self.anchor.get_x()

    @property
    def y(self):
        return self.anchor.get_y()

    @property
    def left(self):
        return self.xn - self.span

    @property
    def n(self):
        return len(self.items)

    def kinds(self):
        return [it["kind"] for it in self.items]

    def seg_range(self, s):
        """(i0, i1) slice of the tokens that came from spec item s (or were made from it by fold/insert)."""
        idx = [i for i, it in enumerate(self.items) if it["seg"] == s]
        return idx[0], idx[-1] + 1

    def token(self, i):
        """The mobject of token i (for local add-ons: callouts, dots flying out of it, ...)."""
        return self.items[i]["mob"]

    def _geom(self, items=None):
        """[(centre x, bar width)] for items laid out right-to-left from "now"; shrinks self.u on overflow."""
        items = self.items if items is None else items
        total = sum(t["units"] for t in items)
        xn = self.anchor.get_x()
        if xn - total * self.u < self.left - 1e-6:
            self.u = (xn - self.left) / total
        u, x, out = self.u, xn, []
        for t in reversed(items):
            w = t["units"] * u
            out.append((x - w / 2, w - TOKEN_GAP * u))
            x -= w
        return out[::-1]

    def _bar(self, kind, cx, bw):
        return Rectangle(width=bw, height=self.H, stroke_width=0, fill_color=self.colors[kind],
                         fill_opacity=1).move_to([cx, self.y, 0])

    def _counts(self):
        return {"tokens": self.n,
                "reach": int(sum(t["size"] for t in self.items if t["kind"] in self.reach_kinds and not t.get("dup")))}

    def _relayout(self, skip=()):
        """Animations moving every shown token to its slot (hidden ones jump there silently)."""
        anims = []
        for it, (cx, bw) in zip(self.items, self._geom()):
            if id(it) in skip:
                continue
            m = it["mob"]
            if not it["shown"]:
                m.stretch_to_fit_width(bw).move_to([cx, self.y, 0])
            elif abs(m.get_x() - cx) > 1e-3 or abs(m.width - bw) > 1e-3:
                anims.append(m.animate.stretch_to_fit_width(bw).move_to([cx, self.y, 0]))
        return anims

    def _count_anims(self, before):
        """Counters count to the new values; LEFT-anchored ones also follow the tape's left end."""
        after, anims = self._counts(), []
        x1 = self.xn - sum(t["units"] for t in self.items) * self.u
        for num, kind, side in self.counters:
            a, b = before[kind], after[kind]
            f = self.texts[kind]
            x0 = num.pin.get_x()
            xe = x1 if side is LEFT else x0

            def upd(m, t, a=a, b=b, f=f, x0=x0, xe=xe):
                m.set(f(round(a + (b - a) * t)))
                m.place([x0 + (xe - x0) * t, m.pin.get_y(), 0])
            anims.append(UpdateFromAlphaFunc(num, upd))
        return anims

    def _drop_labels(self):
        return [out(self.lab, *self.lab, run_time=0.4)] if len(self.lab) else []

    # ------------------------------------------------------------------------------------------- steps
    def intro(self, segs=None, from_now=False, run_time=1.6):
        """Reveal the tokens of spec items `segs` (default: all not yet shown), sweeping left-to-right
        (from_now=True: right-to-left, starting at "now"). The "now" marker comes with the first intro."""
        its = [it for it in self.items if not it["shown"] and (segs is None or it["seg"] in segs)]
        if from_now:
            its = its[::-1]
        for it in its:
            it["shown"] = True
        anims = [Reveal(it["mob"]) for it in its]
        lag = 3.0 / max(len(anims), 3)
        sweep = LaggedStart(*anims, lag_ratio=lag, run_time=run_time)
        extra = []
        if not getattr(self, "_now_shown", False):
            self._now_shown = True
            extra.append(Reveal(self.now, shift=0.1 * DOWN, run_time=0.6))
        return step(self, sweep, *extra)

    def fold(self, i0, i1, block=None, run_time=1.4):
        """Tokens i0..i1-1 merge into fold_kind blocks of `block` units each (default: one block). Members glide
        together into slices of the block; older tokens shift right, "now" stays."""
        before = self._counts()
        run = self.items[i0:i1]
        groups, cur, acc = [], [], 0
        for it in run:
            cur.append(it)
            acc += it["size"]
            if block is not None and acc >= block:
                groups.append(cur)
                cur, acc = [], 0
        if cur:
            groups.append(cur)
        new = [dict(kind=self.fold_kind, size=sum(t["size"] for t in g), seg=g[0]["seg"], shown=True, members=g) for g in groups]
        for t in new:
            t["units"] = _units(t["size"])
        self.items[i0:i1] = new
        anims = []
        for t, (cx, bw) in zip(self.items, self._geom()):
            if "members" not in t:
                continue
            g = t.pop("members")
            w_all = sum(m["units"] for m in g)
            x, merge = cx - bw / 2, []
            for m in g:
                sw = bw * m["units"] / w_all
                tgt = m["mob"].copy().set_fill(self.colors[self.fold_kind], 1).stretch_to_fit_width(sw + 0.004)
                merge.append(Transform(m["mob"], tgt.move_to([x + sw / 2, self.y, 0])))
                x += sw
            blk = self._bar(self.fold_kind, cx, bw)
            t["mob"] = blk
            mobs = [m["mob"] for m in g]       # swap the glued slices for one clean bar when they meet
            anims.append(Succession(AnimationGroup(*merge), into(self.toks, FadeIn(blk, run_time=0.02)),
                                    out(self.toks, *mobs, anim=FadeOut(VGroup(*mobs), run_time=0.02))))
        skip = {id(t) for t in new}
        anims += self._relayout(skip)
        return step(self, *self._drop_labels(), *anims, *self._count_anims(before), run_time=run_time)

    def repeat(self, idx, k=16, run_time=1.4):
        """Token(s) idx (int or list) are duplicated in place: k identical copies in a row (copies slide out of the
        original). The row thins out if it no longer fits."""
        before = self._counts()
        idx = [idx] if isinstance(idx, int) else sorted(idx)
        fresh = []
        for i in reversed(idx):
            it = self.items[i]
            copies = [dict(it, mob=it["mob"].copy(), shown=True, dup=True) for _ in range(k - 1)]
            self.items[i + 1:i + 1] = copies
            fresh += copies
        anims = self._relayout(skip={id(c) for c in fresh})
        pos = {id(t): g for t, g in zip(self.items, self._geom())}
        for c in fresh:
            cx, bw = pos[id(c)]
            anims.append(into(self.toks, c["mob"].animate.stretch_to_fit_width(bw).move_to([cx, self.y, 0]), c["mob"]))
        return step(self, *self._drop_labels(), *anims, *self._count_anims(before), run_time=run_time)

    def insert(self, i, spec, src=None, run_time=1.4):
        """New tokens from `spec` are inserted before position i (i = n appends next to "now"; i may be a list of
        positions, the same spec goes to each). src = index of a token they fly out of (e.g. trades leaving a
        folded block); otherwise they fade in in place."""
        before = self._counts()
        idx = [i] if isinstance(i, int) else sorted(i)
        src_pt = self.items[src]["mob"].get_center() if src is not None else None
        fresh = []
        for j in reversed(idx):
            new = _expand(spec, self.nseg)
            for t in new:
                t["shown"] = True
            self.items[j:j] = new
            fresh += new
        self.nseg += len(spec)
        anims = self._relayout(skip={id(c) for c in fresh})
        pos = {id(t): g for t, g in zip(self.items, self._geom())}
        lag = []
        for c in sorted(fresh, key=lambda t: pos[id(t)][0]):
            cx, bw = pos[id(c)]
            m = self._bar(c["kind"], cx, bw)
            c["mob"] = m
            if src_pt is None:
                lag.append(into(self.toks, FadeIn(m, shift=0.25 * DOWN)))
            else:
                lag.append(into(self.toks, FadeIn(m, target_position=src_pt, path_arc=-0.9)))
        anims.append(LaggedStart(*lag, lag_ratio=1.5 / max(len(lag), 2)))
        return step(self, *self._drop_labels(), *anims, *self._count_anims(before), run_time=run_time)

    def cut(self, i0, i1, run_time=1.0):
        """Tokens i0..i1-1 drop out (truncation of old history); the rest closes the gap."""
        before = self._counts()
        gone = self.items[i0:i1]
        del self.items[i0:i1]
        mobs = [t["mob"] for t in gone if t["shown"]]
        anims = [out(self.toks, *mobs, shift=0.35 * DOWN)] + self._relayout()
        return step(self, *self._drop_labels(), AnimationGroup(*anims, lag_ratio=0.35), *self._count_anims(before),
                    run_time=run_time)

    def refit(self, run_time=1.0):
        """Spread the current row over the full width again (e.g. after folds made it short)."""
        total = sum(t["units"] for t in self.items)
        self.u = (self.xn - self.left) / total
        return step(self, *self._drop_labels(), *self._relayout(), *self._count_anims(self._counts()),
                    run_time=run_time)

    def highlight(self, kinds, dim=0.18, run_time=0.8):
        """Tokens of kind(s) stay bright, the others dim. reset() undoes it."""
        kinds = (kinds,) if isinstance(kinds, str) else tuple(kinds)
        return step(self, *[Dim(t["mob"], 1 if t["kind"] in kinds else dim) for t in self.items if t["shown"]],
                    run_time=run_time)

    def reset(self, run_time=0.8):
        return step(self, *[Dim(t["mob"], 1) for t in self.items if t["shown"]], run_time=run_time)

    def counter(self, kind="tokens", side=LEFT, run_time=0.6):
        """Live counter above the tape: kind="tokens" or "reach" (see the module docstring). It follows every later
        fold / repeat / insert / cut. side = LEFT / RIGHT end of the tape."""
        f = self.texts[kind]
        num = Num(f(self._counts()[kind]), FS.label, C.text, edge=side)
        x = self.items[0]["mob"].get_left()[0] if side is LEFT else self.xn - 0.45
        y = self.y + self.H / 2 + 0.3 + 0.48 * len(self.counters)
        num.place([x, y, 0])
        self.counters.append((num, kind, side))
        return step(self, into(self.cnt, FadeIn(num, shift=0.1 * UP), num), run_time=run_time)

    def label(self, target, text, color=None, side=DOWN, lane=0, run_time=0.7):
        """Bracket + text under (side=DOWN) or over (side=UP) a span: target = spec item number s (its current
        tokens) or a (i0, i1) slice. Colour defaults to the kind colour. Labels fade by themselves when the
        layout changes (fold / repeat / insert / cut / refit)."""
        i0, i1 = self.seg_range(target) if isinstance(target, int) else target
        color = color or self.colors[self.items[i0]["kind"]]
        l, r = self.items[i0]["mob"].get_left()[0], self.items[i1 - 1]["mob"].get_right()[0]
        s = np.sign(side[1])
        y = self.y + s * (self.H / 2 + 0.2 + lane * 0.62)
        br = VGroup(Line([l, y, 0], [r, y, 0]), Line([l, y, 0], [l, y - s * 0.12, 0]),
                    Line([r, y, 0], [r, y - s * 0.12, 0])).set_stroke(color, 2.5)
        tx = T(text, FS.label, color).next_to(br, side, buff=0.1)
        tx.set_x(np.clip(tx.get_x(), -FW / 2 + 0.55 + tx.width / 2, FW / 2 - 0.55 - tx.width / 2))
        g = VGroup(br, tx)
        return step(self, into(self.lab, AnimationGroup(Create(br), FadeIn(tx, shift=0.1 * s * UP), lag_ratio=0.3), g),
                    run_time=run_time)

    def clear_labels(self, run_time=0.5):
        return step(self, *self._drop_labels(), run_time=run_time)



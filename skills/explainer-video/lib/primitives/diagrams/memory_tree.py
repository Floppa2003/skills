"""Memory tree: records, level-k summary lines as pills above; merges, lit view, lens, open card.

    from primitives.diagrams.memory_tree import MemoryTree, cover
    mt = MemoryTree(32, id0=3936, kinds=roles)      # kinds: role per record -> square colour (chat/context_stack ROLES)
    self.play(mt.intro(), mt.records())             # level labels; record squares pop in
    self.play(mt.level(0)); self.play(mt.level(1))  # level-0 lines rise from records; higher ones form from children
    self.play(mt.view(cover(32, 2, 3936)))          # the view: these lines lit (solid), everything else dims
    self.play(mt.view([]))                          # restore
    for k in ["3936+32", "3952+16", "3960+8", "3960+1"]: self.play(mt.lens(k))   # zoom lens walks down
    self.play(mt.open("3961+1", "user: «same again, but by hour»")); self.play(mt.close())

The structure behind "memory as a tree of summaries" (a segment tree / binary counter over a chat log): a line `id+n`
summarises records id .. id+n-1. Keys: "id+n" strings or (id, n). cover(n, per_level, id0) builds the binary-counter view
(per_level lines on every level from the newest records up, the oldest part under the widest lines), e.g. cover(64) =
11 lines. hide(*keys) removes lines (toy step-by-step views). Close-ups: rec= side or (w, h) of record shapes, gap=
between pills, mono=False for serif labels, lab0 = lowest labelled level, fit = label margin. Labels show only where they
fit. Colours: color = lines (default sky), lens_color (yellow), colors = record roles.
Pieces are built when their step is built, at the tree's current place. Parts: .recs, .items (pills shown), .guides
(level labels), .over (lens, cards); .node(key), .rec(i), .y_of(level). Tested with n = 256 (levels 0..8).

Source: agent-pool film, common/ap.py MemoryTree, cover (2026-10-18) + the Tree options of
scenes/ch07_memory.py; adapted for the catalogue 2026-11-11.
"""
import textwrap

from primitives.chat.context_stack import ROLES
from primitives.story.fades import fade_to
from vkit.diagrams import *


def _key(k):
    if isinstance(k, str):
        a, b = k.split("+")
        return int(a), int(b)
    return int(k[0]), int(k[1])


def cover(n, per_level=2, id0=0):
    """A view of n records in the binary-counter shape: per_level lines on every level from the newest records up,
    the oldest part covered by the widest lines. -> list of (id, size), oldest first. cover(64) -> 11 lines."""
    out, pos, k = [], n, 0
    while pos > 0:
        s, cnt = 2 ** k, 0
        while pos - s >= 0 and (cnt < per_level or pos % (2 * s)) and not (pos % s):
            out.append((id0 + pos - s, s))
            pos, cnt = pos - s, cnt + 1
        if pos == 0:
            break
        if pos % (2 * s) == 0:
            k += 1
        else:
            out.append((id0 + pos - s, s))
            pos -= s
    return sorted(out)


class MemoryTree(VGroup):

    def __init__(self, n=32, id0=0, levels=None, kinds=None, width=11.6, row_h=0.6, x=0.45, y0=-3.0,
                 level_labels=("records", "level"), pill_h=0.3, color=C.sky, lens_color=C.yellow, colors=None,
                 rec=None, gap=None, mono=True, fit=0.12, lab0=0):
        super().__init__()
        self.color, self.lens_color, self.colors = color, lens_color, dict(ROLES, **(colors or {}))
        self.rshape, self.gap, self.mono, self.fit, self.lab0 = rec, gap, mono, fit, lab0
        self.n, self.id0, self.L = n, id0, int(np.log2(n)) if levels is None else levels
        self.pitch, self.row_h, self.pill_h, self.W = width / n, row_h, pill_h, width
        self.kinds = list(kinds) if kinds is not None else ["answer"] * n
        self.o, self.probe = VectorizedPoint([x - width / 2, y0, 0]), VectorizedPoint([x - width / 2 + 0.01, y0, 0])
        self.recs, self.items, self.guides, self.over = VGroup(), VGroup(), VGroup(), VGroup()
        self._m, self._r, self._look, self.lit, self._lens = {}, {}, {}, set(), None
        self.level_labels = level_labels
        self.add(self.o, self.probe, self.guides, self.recs, self.items, self.over)

    def _k(self):
        return np.linalg.norm(self.probe.get_center() - self.o.get_center()) / 0.01

    def _p(self, dx, dy):
        return self.o.get_center() + self._k() * np.array([dx, dy, 0])

    def y_of(self, level):
        """y of a level row (level -1 = the records)."""
        return self._p(0, (level + 1) * self.row_h)[1]

    def rec(self, i):
        """Record square i (0-based from id0)."""
        if i not in self._r:
            k = self._k()
            w, h = (self.rshape if isinstance(self.rshape, tuple) else (self.rshape,) * 2) if self.rshape else \
                (min(self.pitch * 0.62, 0.24),) * 2
            self._r[i] = Rectangle(width=w * k, height=h * k).set_stroke(width=0).set_fill(
                self.colors[self.kinds[i]], 1).move_to(self._p((i + 0.5) * self.pitch, 0))
        return self._r[i]

    def node(self, key):
        """Pill of line `id+n` (built on first use)."""
        key = _key(key)
        if key not in self._m:
            i, s = key[0] - self.id0, key[1]
            lv, k = int(round(np.log2(s))), self._k()
            gap = min(0.07, self.pitch * 0.2) if self.gap is None else self.gap
            w = s * self.pitch - gap
            box = RoundedRectangle(width=w * k, height=self.pill_h * k, corner_radius=min(self.pill_h, w) * k / 2)
            box.set_stroke(self.color, 2).set_fill(self.color, 0.16)
            t = (TT if self.mono else T)(f"{key[0]}+{s}", FS.tiny, self.color).scale(k)
            g = VGroup(box)
            if lv >= self.lab0 and t.width < box.width - self.fit and t.height < box.height + 0.05:
                g.add(t.move_to(box))
            g.move_to(self._p((i + s / 2) * self.pitch, (lv + 1) * self.row_h))
            lit = g.copy()
            lit[0].set_fill(self.color, 0.85)
            if len(lit) > 1:
                lit[1].set_color(C.bg)
            self._m[key], self._look[key] = g, dict(lit=lit, base=g.copy())
        return self._m[key]

    def _children(self, key):
        i, s = _key(key)
        return [(i, s // 2), (i + s // 2, s // 2)]

    def intro(self, run_time=0.8):
        """Level labels on the left: level_labels[0] at the records, 0, 1, …, L, level_labels[1] on top."""
        if not self.level_labels:
            return Wait(0.05)
        x = self._p(0, 0)[0] - 0.3
        g = VGroup(T(self.level_labels[0], FS.tiny, C.dim).move_to([x, self.y_of(-1), 0], aligned_edge=RIGHT))
        g.add(*[T(str(k), FS.tiny, C.dim).move_to([x, self.y_of(k), 0], aligned_edge=RIGHT) for k in range(self.L + 1)])
        g.add(T(self.level_labels[1], FS.tiny, C.dim).next_to(g[-1], UP, buff=0.18).align_to(g[-1], RIGHT))
        return step(self, into(self.guides, FadeIn(g), g), run_time=run_time)

    def records(self, i0=0, i1=None, run_time=1.5):
        """Record squares pop in left to right."""
        i1 = self.n if i1 is None else i1
        rs = [self.rec(i) for i in range(i0, i1)]
        return step(self, LaggedStart(*[into(self.recs, FadeIn(r, scale=0.4), r) for r in rs], lag_ratio=0.5 / len(rs)
                                      if len(rs) > 1 else 0), run_time=run_time)

    def show(self, *keys, run_time=1.5):
        """Lines appear: a level-0 line rises from its record; a higher line forms from its two children (their
        ghosts rise and melt into it). Keys already shown are skipped."""
        keys = sorted({_key(k) for k in keys} - {k for k in self._m if self._m[k] in self.items}, key=lambda k: (k[1], k[0]))
        an = []
        for key in keys:
            m = self.node(key)
            if key[1] == 1:
                src = [self.rec(key[0] - self.id0)] if (key[0] - self.id0) in self._r else []
            else:
                src = [self._m[c] for c in self._children(key) if c in self._m and self._m[c] in self.items]
            gh = [s.copy() for s in src]
            rise = [out(self.over, g, anim=AnimationGroup(g.animate.move_to(m).set_opacity(0))) for g in gh]
            an.append(AnimationGroup(*rise, into(self.items, FadeIn(m, shift=0.12 * UP), m)))
        if not an:
            return Wait(0.05)
        return step(self, LaggedStart(*an, lag_ratio=min(0.3, 3.0 / len(an))), run_time=run_time)

    def level(self, k, run_time=1.5):
        """Show every line of level k (pairs merge upward)."""
        s = 2 ** k
        return self.show(*[(self.id0 + j * s, s) for j in range(self.n // s)], run_time=run_time)

    def hide(self, *keys, run_time=0.6):
        ms = [self._m[_key(k)] for k in keys if _key(k) in self._m and self._m[_key(k)] in self.items]
        return step(self, out(self.items, *ms, run_time=run_time) if ms else Wait(0.05))

    def view(self, keys, level=0.25, run_time=1.2):
        """The view: lines in keys light up (solid green, dark text), every other shown line and record dims.
        view([]) restores everything."""
        keys = {_key(k) for k in keys}
        new = [k for k in keys if self.node(k) not in self.items]
        for k in new:
            self._m[k].become(self._look[k]["lit"])
        an = [self.show(*new, run_time=run_time)] if new else []
        for key, m in self._m.items():
            if m not in self.items or key in new:
                continue
            tgt = self._look[key]["lit" if key in keys else "base"].copy().move_to(m)
            if keys and key not in keys:
                tgt.fade(1 - level)
            an.append(Transform(m, tgt))
        self.lit = keys
        an += [fade_to(r, level if keys else 1.0) for r in self.recs]
        return step(self, *an, run_time=run_time)

    def lens(self, key, run_time=1.0):
        """The yellow zoom lens lands on line `key` (first call) or moves to it; the line is shown and lit."""
        m = self.node(key)
        ln = RoundedRectangle(width=m.width + 0.2, height=m.height + 0.2, corner_radius=0.12).move_to(m)
        ln.set_stroke(self.lens_color, 4).set_fill(self.lens_color, 0.06)
        lens = VGroup(glow(ln, self.lens_color), ln)
        if m not in self.items:
            m.become(self._look[_key(key)]["lit"])
            an = [self.show(key, run_time=run_time)]
        else:
            an = [Transform(m, self._look[_key(key)]["lit"].copy().move_to(m))]
        if self._lens is None:
            self._lens = lens
            an.append(into(self.over, FadeIn(lens, scale=1.3), lens))
        else:
            an.append(Transform(self._lens, lens))
        return step(self, *an, run_time=run_time)

    def open(self, key, text, width=7.2, color=C.gold, run_time=1.2):
        """The record under line `key` (id+1) opens into a card with its full text (TT, wrapped) above the tree;
        a thin dashed connector joins them (color = card edge)."""
        i = _key(key)[0] - self.id0
        r = self.rec(i)
        cw = TT("0" * 10, FS.tiny).width / 10
        lines = [TT(s, FS.tiny, C.text) for s in textwrap.wrap(text, int((width - 0.5) / cw))]
        txt = VGroup(*lines).arrange(DOWN, buff=0.1, aligned_edge=LEFT)
        box = RoundedRectangle(width=width, height=txt.height + 0.55, corner_radius=0.16).set_stroke(color, 2.5)
        c = VGroup(box.set_fill(C.panel, 1), txt.move_to(box))
        c.set_z_index(2)
        c.next_to([r.get_x(), self.y_of(self.L), 0], UP, buff=0.35)
        c.set_x(np.clip(r.get_x(), self._p(0, 0)[0] + width / 2, self._p(self.W, 0)[0] - width / 2))
        conn = DashedLine(r.get_top(), c.get_bottom(), dash_length=0.08).set_stroke(color, 2)
        return step(self, into(self.over, Create(conn), conn), into(self.over, FadeIn(c, shift=0.2 * UP), c),
                    lag_ratio=0.4, run_time=run_time)

    def close(self, run_time=0.6):
        """Remove the lens and opened cards."""
        ms = list(self.over)
        self._lens = None
        return step(self, out(self.over, *ms, run_time=run_time) if ms else Wait(0.05))

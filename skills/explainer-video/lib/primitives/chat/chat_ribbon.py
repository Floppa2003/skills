"""Chat as a ribbon: one cell per record coloured by kind; grows, gets cuts, dims, drops a kind.

    from primitives.chat.chat_ribbon import ChatRibbon
    rb = ChatRibbon(kinds)                          # kinds: one role per record ("user", "thinking", "tool_out", ...)
    self.play(rb.grow(run_time=6))                  # cells light up left to right
    self.play(rb.cut(812, "22:07"))                 # a cut after record 812 with a label (a compaction)
    self.play(rb.mute(0, 813)); self.play(rb.light())
    self.play(rb.tick(0, "17:35 · user", C.yellow))   # small label at a record
    self.play(rb.drop("thinking"))                  # those cells jump up and vanish, the rest close up

The CHAT (everything that happened), as opposed to ContextStack (what the model sees in one request). Colours by
kind from `colors` (default: chat/context_stack ROLES, the same role names). Thousands of records become thin bars (a
colour band); rows > 1 wraps the ribbon. All cells are built at opacity 0 and lit by steps (they are members from the
start, so FadeOut of the ribbon is safe). grow(per=[n records per request]) runs in step with
ContextStack.grow_steps(...) given the same run_time.
Methods (return animations): grow(i1, i0, run_time, per), show(i0, i1), mute(i0, i1, level), light(i0, i1),
cut(i, label, color), tick(i, text, color, up), drop(kind), clear_marks(). Parts: .cells, .marks; .x_of(i), .shown.
At 480p hair-thin cells disappear: check dense ribbons at -qm.

Source: agent-pool film, common/ap.py ChatRibbon (2026-10-18); adapted for the catalogue
2026-11-11.
"""
from primitives.chat.context_stack import ROLES
from vkit.diagrams import *


class ChatRibbon(VGroup):

    def __init__(self, kinds, width=12.6, x=0.0, y=-3.3, rows=1, cell=None, height=None, gap=0.22, row_gap=0.1,
                 colors=None):
        super().__init__()
        self.colors = dict(ROLES, **(colors or {}))
        self.kinds, self.W, self.x0, self.y_, self.rows, self.row_gap = list(kinds), width, x - width / 2, y, rows, row_gap
        self.per = -(-len(self.kinds) // rows)
        self.pitch = width / self.per
        self.cw = cell or min(0.2, self.pitch * (1 - gap))
        self.ch = height or max(self.cw, 0.14)
        self.cells = VGroup(*[Rectangle(width=self.cw, height=self.ch).set_stroke(width=0).set_fill(self.colors[k], 0)
                              .move_to(self._pos(i)) for i, k in enumerate(self.kinds)])
        self.op, self.shown = np.zeros(len(self.kinds)), 0
        self.marks = VGroup()
        self.add(self.cells, self.marks)

    def _pos(self, i):
        r, c = divmod(i, self.per)
        return np.array([self.x0 + (c + 0.5) * self.pitch, self.y_ - r * (self.ch + self.row_gap), 0])

    def x_of(self, i):
        return self.cells[i].get_center()

    def _to(self, i0, i1, level, run_time, rate_func=smooth):
        i1 = len(self.kinds) if i1 is None else i1
        cs, a0 = self.cells[i0:i1], self.op[i0:i1].copy()
        self.op[i0:i1] = level

        def f(m, a):
            for c, o in zip(cs, a0 + (level - a0) * a):
                c.set_fill(opacity=o)
        return step(self, UpdateFromAlphaFunc(self.cells, f, run_time=run_time, rate_func=rate_func))

    def grow(self, i1=None, i0=None, run_time=3.0, per=None):
        """Cells i0..i1 light up one by one, left to right (linear). per = cells per time slot (e.g. records per
        request) to keep step with ContextStack.grow_steps (equal time per slot, same run_time)."""
        i0 = self.shown if i0 is None else i0
        i1 = len(self.kinds) if i1 is None else i1
        self.shown = max(self.shown, i1)
        self.op[i0:i1] = 1
        cs = self.cells[i0:i1]
        if per is None:
            at = np.arange(len(cs)) / max(len(cs), 1)
        else:
            at = np.concatenate([k + np.arange(n) / max(n, 1) for k, n in enumerate(per)]) / len(per)
        ptr = [0]

        def f(m, a):
            while ptr[0] < len(cs) and (at[ptr[0]] <= a or a >= 1):
                cs[ptr[0]].set_fill(opacity=1)
                ptr[0] += 1
        return step(self, UpdateFromAlphaFunc(self.cells, f, run_time=run_time, rate_func=linear))

    def show(self, i0=0, i1=None, run_time=0.8):
        """Light cells i0..i1 at once (fade in)."""
        i1 = len(self.kinds) if i1 is None else i1
        self.shown = max(self.shown, i1)
        return self._to(i0, i1, 1.0, run_time)

    def mute(self, i0=0, i1=None, level=0.22, run_time=0.8):
        return self._to(i0, i1, level, run_time)

    def light(self, i0=0, i1=None, run_time=0.8):
        return self._to(i0, i1, 1.0, run_time)

    def cut(self, i, label=None, color=C.text):
        """Cut line between record i and i+1 (e.g. a compaction), optional monospace label above."""
        x = (self._pos(i)[0] + self._pos(i + 1)[0]) / 2 if (i + 1) % self.per else self._pos(i)[0] + self.pitch / 2
        y = self._pos(i)[1]
        ln = Line([x, y - self.ch / 2 - 0.1, 0], [x, y + self.ch / 2 + 0.1, 0]).set_stroke(color, 3)
        g = VGroup(ln, *([self._clip(TT(label, FS.tiny, color).next_to(ln, UP, buff=0.08))] if label else []))
        return step(self, into(self.marks, AnimationGroup(Create(ln), FadeIn(g[1:])), g))

    def _clip(self, m):
        return m.set_x(np.clip(m.get_x(), self.x0 + m.width / 2, self.x0 + self.W - m.width / 2))

    def tick(self, i, text, color=C.dim, up=True):
        """Small label at record i (above or below), with a short tick."""
        p = self._pos(i)
        d = UP if up else DOWN
        tk = Line(p + d * (self.ch / 2 + 0.04), p + d * (self.ch / 2 + 0.16)).set_stroke(color, 2)
        g = VGroup(tk, self._clip(T(text, FS.tiny, color).next_to(tk, d, buff=0.06)))
        return step(self, into(self.marks, FadeIn(g), g))

    def clear_marks(self):
        return step(self, out(self.marks, *self.marks) if len(self.marks) else Wait(0.05))

    def drop(self, kind, run_time=1.6):
        """Cells of one kind jump up and vanish; the rest close up (same pitch). Marks are removed."""
        gone = [c for c, k in zip(self.cells, self.kinds) if k == kind]
        keep = [(c, o) for c, k, o in zip(self.cells, self.kinds, self.op) if k != kind]
        p0 = [c.get_center() for c, _ in keep]
        self.kinds = [k for k in self.kinds if k != kind]
        p1 = [self._pos(i) for i in range(len(keep))]
        self.op = np.array([o for _, o in keep])
        self.shown = int((self.op > 0).sum())
        g0 = [c.get_center() for c in gone]

        def f(m, a):
            u = smooth(min(1, a * 1.6))
            for c, p in zip(gone, g0):
                c.move_to(p + 0.45 * UP * there_and_back(min(1, a * 1.6)) + 0.25 * UP * u).set_fill(opacity=1 - u)
            v = smooth(max(0, a * 1.6 - 0.6))
            for (c, _), q0, q1 in zip(keep, p0, p1):
                c.move_to(q0 + (q1 - q0) * v)
        anim = out(self.cells, *gone, anim=UpdateFromAlphaFunc(self.cells, f, run_time=run_time, rate_func=linear))
        return step(self, anim, *([out(self.marks, *self.marks)] if len(self.marks) else []))

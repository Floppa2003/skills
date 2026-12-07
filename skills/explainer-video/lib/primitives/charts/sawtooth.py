"""Sawtooth line (context size per request, a buffer) with labelled limit lines and drop markers.

    from primitives.charts.sawtooth import Sawtooth
    s = Sawtooth(x, y, y_max=400e3, refs=[(368e3, "compaction ≈ 368k", C.yellow, True), (400e3, "window 400k", C.dim, False)],
                 y_fmt=lambda v: fmt(v / 1e3) + "k", x_label="orchestrator requests")
    self.play(s.intro()); self.play(s.draw(6))      # the pen draws left to right; drop markers pop as it passes
    Sawtooth(x, y, mini=True, width=3.4, height=1.4)   # thumbnail: no ticks, labels or grid

A vkit Plot with: `refs` = horizontal lines [(y, label, colour, dashed)] whose labels sit outside on the right (leave
~2 units; they are packed so they never overlap); a line resampled evenly by length (Create draws at constant speed);
small downward triangles above every drop (auto: a point below `drop_ratio` x the previous one; drops=[i, ...] to
choose; marks=False for none; colour `mark_color`). Default y ticks: nice_ticks(0, y_max) formatted by y_fmt.
Methods: intro(), draw(run_time, rate_func=linear). Parts: .line, .tri, .refs; .c2p(x, y). Not mini: centred in the
content area.

Source: agent-pool film, common/ap.py Saw (2026-10-18); adapted for the catalogue 2026-11-11.
"""
from primitives.chat.context_stack import pack_labels
from vkit.charts import *
from vkit.charts import _dense


class Sawtooth(Plot):
    def __init__(self, x, y, color=C.sky, y_max=None, refs=(), width=9.6, height=4.4, x_ticks=(), y_ticks=None,
                 y_fmt=fmt, x_label=None, y_label=None, drops=None, drop_ratio=0.7, marks=True, mark_color=C.orange,
                 mini=False, stroke=3.5, x_range=None):
        x, y = np.asarray(x, float), np.asarray(y, float)
        y_max = y.max() * 1.08 if y_max is None else y_max
        if y_ticks is None:
            y_ticks = [] if mini else [(v, y_fmt(v)) for v in nice_ticks(0, y_max, 4) if v <= y_max]
        super().__init__(x_range or (x.min(), x.max()), (0, y_max), width, height, x_ticks=x_ticks, y_ticks=y_ticks,
                         x_label=x_label, y_label=y_label, grid=not mini)
        self.refs = VGroup()
        L, B, R, _ = self.box()
        tags = []
        for v, txt, col, dashed in refs:
            a, b = [L, self.y2s(v), 0], [R, self.y2s(v), 0]
            ln = (DashedLine(a, b, dash_length=0.1) if dashed else Line(a, b)).set_stroke(col, 1.5 if mini else 2)
            g = VGroup(ln)
            if txt and not mini:
                tags.append((g, T(txt, FS.tiny, col)))
            self.refs.add(g)
        for (g, t), ty in zip(tags, pack_labels([g[0].get_y() for g, _ in tags], [t.height for _, t in tags], 0.05)):
            g.add(t.move_to([R + 0.15 + t.width / 2, ty, 0]))
        pts = self.c2p(x, y)
        dense = _dense(pts, max(600, 3 * len(pts)))
        self.line = VMobject().set_points_as_corners(dense).set_stroke(color, 2.5 if mini else stroke)
        if drops is None:
            drops = [i for i in range(1, len(y)) if y[i] < drop_ratio * y[i - 1]] if marks else []
        s = 0.1 if mini else 0.16
        self.tri = VGroup(*[Triangle().scale(s / 2).rotate(PI).set_stroke(width=0).set_fill(mark_color, 1)
                            .move_to(pts[i - 1] + (s * 0.9) * UP) for i in drops])
        cum = np.r_[0, np.cumsum(np.linalg.norm(np.diff(dense, axis=0), axis=1))]
        self._fr = [cum[np.argmin(np.linalg.norm(dense - pts[i - 1], axis=1))] / cum[-1] for i in drops]
        self.add(self.refs, self.line, self.tri)
        if not mini:
            self.move_to(CONTENT_CENTER)

    def intro(self, run_time=1.2):
        return AnimationGroup(super().intro(run_time), FadeIn(self.refs, run_time=run_time))

    def draw(self, run_time=4.0, rate_func=linear):
        """The line draws left to right; each drop marker pops as the pen passes its drop."""
        def upd(g, a):
            for t, f in zip(self.tri, self._fr):
                t.set_opacity(float(np.clip((a - f) * 40 + 0.5, 0, 1)))
        return AnimationGroup(Create(self.line, rate_func=rate_func), UpdateFromAlphaFunc(self.tri, upd, rate_func=rate_func),
                              run_time=run_time)

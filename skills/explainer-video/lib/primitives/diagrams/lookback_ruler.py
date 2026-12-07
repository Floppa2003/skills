"""Look-back ruler: a time axis from "now" (right) into the past, with coloured span brackets and runs of cells.

    from primitives.diagrams.lookback_ruler import LookbackRuler
    tr = LookbackRuler(t_max=1800, log=True)                        # 0 .. 30 min back, log-like scale
    self.play(tr.intro())
    self.play(tr.bracket(0, 2, "model sees ≈ 2 s", C.sky))           # grows out of "now"
    self.play(tr.bracket(0, 1200, "features: up to 20 min", C.orange, lane=1))
    self.play(tr.grow(0, 30, "512 events ≈ 30 s"))                 # bracket 0 extends, its text cross-fades
    self.play(tr.cells([0.5, 0.5, 1, 1, 2, 2, 4, 4], C.purple, "summary blocks", lane=2))
    self.play(tr.rescale(log=False))                                # honest linear scale: everything re-maps

Use it to compare how far back different models / features look. Scale: log=True maps t by log(1 + t/t0)
(t0 = 1 s), log=False is linear. ticks: values or (value, "label"); default labels by vkit dur() (1 s, 10 s, 1 min,
10 min, 30 min on a log axis), labels that would collide are dropped (the tick stays). Brackets and cells sit in
lanes above the axis (+0.42, +1.22, ...); side=DOWN lanes start below the tick labels. tr.x(t) = scene x of "t
seconds ago" (for local markers). Parts: .axis, .tip, .dot, .now_t, .ticks, .over; .items[k]["mob"].

Source: transformers film, common/tape.py TimeRuler (2026-11-09); adapted 2026-11-11.
"""
from primitives.story.fades import crossfade_text
from vkit.charts import dur
from vkit.diagrams import *


def tlabel(t):
    """Seconds -> '0.5 s', '6 s', '17 min', '1 h' (vkit dur, one decimal only below 10 s when needed)."""
    return dur(t, 1 if t < 10 and t != int(t) else 0)


class LookbackRuler(VGroup):
    def __init__(self, t_max=1800.0, log=True, t0=1.0, width=11.0, center=DOWN * 0.6, ticks=None, now_label="now"):
        super().__init__()
        self.W, self.t_max, self.log, self.t0, self.user_ticks = width, t_max, log, t0, ticks
        self.pin = VectorizedPoint([center[0] + width / 2, center[1], 0])            # "now" point (moves with us)
        xn, xl = self.pin.get_x(), center[0] - width / 2
        self.axis = Line([xn, self.y, 0], [xl, self.y, 0], color=C.faint, stroke_width=3)
        self.tip = Triangle().set_stroke(width=0).set_fill(C.faint, 1).stretch_to_fit_width(0.16) \
            .stretch_to_fit_height(0.2).rotate(PI / 2).move_to([xl - 0.06, self.y, 0])
        self.dot = Dot([xn, self.y, 0], radius=0.08, color=C.text)
        self.now_t = T(now_label, FS.label, C.text).next_to(self.dot, DOWN, buff=0.22)
        self.ticks = self._ticks()
        self.items, self.over = [], VGroup()
        self.add(self.pin, self.axis, self.tip, self.ticks, self.dot, self.now_t, self.over)

    # ----------------------------------------------------------------------------------- geometry
    @property
    def y(self):
        return self.pin.get_y()

    def f(self, t):
        t = np.clip(t, 0, self.t_max)
        return np.log1p(t / self.t0) / np.log1p(self.t_max / self.t0) if self.log else t / self.t_max

    def x(self, t):
        """Scene x of a moment t seconds before "now"."""
        return self.pin.get_x() - self.W * self.f(t)

    def _ticks(self):
        if self.user_ticks is not None:
            tv = [t if isinstance(t, tuple) else (t, tlabel(t)) for t in self.user_ticks]
        elif self.log:
            tv = [(t, tlabel(t)) for t in (1, 10, 60, 600, 1800, 3600, 7200) if t <= self.t_max * 1.0001]
        else:
            step_ = next(s for s in (1, 2, 5, 10, 30, 60, 120, 300, 600, 900, 1800, 3600) if self.t_max / s <= 6.5)
            tv = [(t, tlabel(t)) for t in np.arange(step_, self.t_max * 1.0001, step_)]
        g, boxes = VGroup(), [(self.now_t.get_left()[0] - 0.1, self.now_t.get_right()[0] + 0.1)]
        for t, s in tv:
            x = self.x(t)
            lab = T(s, FS.small, C.dim).next_to([x, self.y - 0.1, 0], DOWN, buff=0.14)
            l, r = lab.get_left()[0], lab.get_right()[0]
            if any(l < b - 0.12 and a - 0.12 < r for a, b in boxes) or l < -FW / 2 + 0.5:
                g.add(Line([x, self.y, 0], [x, self.y - 0.1, 0], color=C.faint, stroke_width=2))
                continue
            boxes.append((l, r))
            g.add(VGroup(Line([x, self.y, 0], [x, self.y - 0.1, 0], color=C.faint, stroke_width=2), lab))
        return g

    def _lane_y(self, lane, side):
        return self.y + 0.42 + lane * 0.8 if side[1] > 0 else self.y - 1.15 - lane * 0.8

    def _place_label(self, tx, l, r, y, side):
        tx.next_to([0, y, 0], side, buff=0.14 if side[1] > 0 else 0.12)
        cx = np.clip((l + r) / 2, l + tx.width / 2 - 0.3, r - tx.width / 2 + 0.3) if r - l > tx.width else (l + r) / 2
        lo, hi = -FW / 2 + 0.55 + tx.width / 2, min(FW / 2 - 0.55, self.pin.get_x() + 0.4) - tx.width / 2
        tx.set_x(np.clip(cx, lo, hi))
        return tx

    def _mob(self, it):
        y = self._lane_y(it["lane"], it["side"])
        s = 1 if it["side"][1] > 0 else -1
        if it["kind"] == "bracket":
            r, l = self.x(it["t0"]), self.x(it["t1"])
            l = min(l, r - 0.07)
            line = Line([r, y, 0], [l, y, 0], color=it["color"], stroke_width=7)
            ends = VGroup(Line([r, y, 0], [r, y - s * 0.18, 0]), Line([l, y, 0], [l, y - s * 0.18, 0]))
            ends.set_stroke(it["color"], 3)
            body = VGroup(line, ends)
        else:
            cells, t = VGroup(), it["t0"]
            for d in it["durs"]:
                r, l = self.x(t), self.x(t + d)
                w = max(r - l - 0.035, 0.012)
                cells.add(Rectangle(width=w, height=0.34, stroke_width=0, fill_color=it["color"], fill_opacity=0.9)
                          .move_to([(l + r) / 2, y, 0]))
                t += d
            body = cells
            l, r = body.get_left()[0], body.get_right()[0]
            y = y + s * 0.17
        tx = self._place_label(T(it["text"], FS.label, it["color"]), l, r, y, it["side"]) if it["text"] else VGroup()
        return VGroup(body, tx)

    # ---------------------------------------------------------------------------------------- steps
    def intro(self, run_time=1.2):
        return step(self, Create(self.axis), FadeIn(self.tip), FadeIn(self.dot, scale=0.5), FadeIn(self.now_t),
                    FadeIn(self.ticks), lag_ratio=0.12, run_time=run_time)

    def bracket(self, t0, t1, text=None, color=C.sky, lane=0, side=UP, run_time=1.0):
        """Bracket over the span t0..t1 seconds before "now"; it grows from the "now" side. The bracket is
        tr.items[k] (k = order of creation) for grow() / drop()."""
        it = dict(kind="bracket", t0=t0, t1=t1, text=text, color=color, lane=lane, side=side)
        it["mob"] = m = self._mob(it)
        self.items.append(it)
        return step(self, into(self.over, AnimationGroup(Create(m[0][0]), FadeIn(m[0][1]), FadeIn(m[1]),
                                                         lag_ratio=0.25), m), run_time=run_time)

    def cells(self, durs, color=C.purple, text=None, lane=0, side=UP, t0=0.0, run_time=1.6):
        """Contiguous cells of durations `durs` (s), starting t0 s before "now" and going back (e.g. time-bucketed
        tokens). They appear one by one from "now" outward."""
        it = dict(kind="cells", t0=t0, durs=list(durs), text=text, color=color, lane=lane, side=side)
        it["mob"] = m = self._mob(it)
        self.items.append(it)
        cs = [GrowFromEdge(c, RIGHT) for c in m[0]]
        return step(self, into(self.over, AnimationGroup(LaggedStart(*cs, lag_ratio=2.0 / max(len(cs), 2)),
                                                         FadeIn(m[1]), lag_ratio=0.5), m), run_time=run_time)

    def grow(self, k, t1, text=None, run_time=1.2):
        """Bracket k extends (or shrinks) to t1; text (if given) cross-fades to the new label."""
        it = self.items[k]
        it["t1"] = t1
        old_text = it["text"]
        it["text"] = text or old_text
        new = self._mob(it)
        m = it["mob"]
        anims = [Transform(m[0], new[0])]
        if it["text"] == old_text:
            anims.append(m[1].animate.move_to(new[1]))
        else:
            anims.append(crossfade_text(m[1], new[1], parent=m, run_time=run_time))
        return step(self, *anims, run_time=run_time)

    def rescale(self, t_max=None, log=None, ticks=None, run_time=1.6):
        """Re-map the axis (new t_max / log flag / ticks); ticks cross-fade, brackets and cells glide."""
        self.t_max = self.t_max if t_max is None else t_max
        self.log = self.log if log is None else log
        self.user_ticks = ticks if ticks is not None else (self.user_ticks if t_max is None else None)
        old, self.ticks = self.ticks, self._ticks()
        anims = [AnimationGroup(out(self, old, run_time=0.5), into(self, FadeIn(self.ticks, run_time=0.6)),
                                lag_ratio=0.6)]
        for it in self.items:
            anims.append(Transform(it["mob"], self._mob(it)))
        return step(self, *anims, run_time=run_time)

    def drop(self, k, run_time=0.6):
        """Fade bracket / cells k out."""
        return step(self, out(self.over, self.items[k]["mob"]), run_time=run_time)

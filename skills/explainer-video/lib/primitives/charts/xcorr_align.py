"""Lead-lag by cross-correlation: two series slide against each other until they match; the correlation curve peaks
at the lag.

    from primitives.charts.xcorr_align import XcorrAlign
    xa = XcorrAlign(a, b, dt=0.1, names=("exchange A", "exchange B"), lags=(-10, 10), unit="ms")
    self.play(xa.intro())                      # both strips + the empty correlation axis
    self.play(xa.slide(-10, run_time=0.8))     # strip B moves to the first lag
    self.play(xa.slide(10, run_time=4))        # B slides through every lag, the correlation curve is drawn as it goes
    self.play(xa.slide(xa.best, run_time=1)); self.play(xa.peak("B lags A by 6 ms"))

a, b: equal-length samples at step dt (data units, e.g. ms); b(t) is compared with a(t - shift): sliding B by
`shift` right... the strip shows b(t + shift) under a(t) over a fixed window, so at shift = lag the two strips look
alike. The correlation is computed on increments (np.diff) over the window: a sharp peak for random walks and noise.
.best = the lag of the highest correlation. Parts: .strips (A, B as redrawn polylines), .names, .axis (lag axis with
ticks), .curve (correlation drawn so far), .over (peak mark, labels). Colours: colors=(C.orange, C.sky).

Source: new, for the GPS / relativity reference example (two telescopes' noise) and HFT lead-lag (2026-11-12).
"""
from primitives.core.look import *


class XcorrAlign(VGroup):
    def __init__(self, a, b, dt=1.0, names=("A", "B"), colors=(C.orange, C.sky), lags=(-10, 10), window=None,
                 unit="", x=0.3, y=0.0, width=10.0, strip_h=1.0, corr_h=1.4, ticks=None, lag_label="shift"):
        super().__init__()
        self.a, self.b, self.dt, self.cols = np.asarray(a, float), np.asarray(b, float), dt, colors
        self.L0, self.L1, self.W, self.x0 = lags[0], lags[1], width, x - width / 2
        n = len(self.a)
        m = int(round(max(abs(self.L0), abs(self.L1)) / dt)) + 1
        self.i0, self.i1 = (m, n - m) if window is None else (int(window[0] / dt), int(window[1] / dt))
        self.sh = ValueTracker(0.0)
        ya, yb, self.yc = y + 1.6, y + 0.35, y - 1.6 - corr_h / 2
        self.ya, self.yb, self.sH, self.cH = ya, yb, strip_h, corr_h
        sa = self.a[self.i0:self.i1]
        self.sc = (sa.max() - sa.min()) or 1.0
        self.mid = (sa.max() + sa.min()) / 2
        sA = self._strip(self.a, 0, ya, colors[0])
        sB = self._strip(self.b, 0, yb, colors[1])
        self.strips = VGroup(sA, sB)
        self.names = VGroup(*[T(nm, FS.label, c).next_to([self.x0, yy, 0], LEFT, buff=0.3)
                              for nm, c, yy in zip(names, colors, (ya, yb))])
        self.lags = np.arange(self.L0, self.L1 + dt / 2, dt)
        self.corr = np.array([self._corr(s) for s in self.lags])
        self.best = float(self.lags[int(np.argmax(self.corr))])
        ax = Line(self._c2p(self.L0, 0), self._c2p(self.L1, 0)).set_stroke(C.dim, 2)
        tk = VGroup()
        for v in (ticks if ticks is not None else np.linspace(self.L0, self.L1, 5)):
            p = self._c2p(v, 0)
            tk.add(Line(p, p + 0.1 * DOWN).set_stroke(C.dim, 2),
                   T(fmt(v, 0 if float(v).is_integer() else 1) + (f" {unit}" if unit and v == self.L1 else ""),
                     FS.label, C.dim).next_to(p, DOWN, buff=0.15))
        cap = T(lag_label, FS.label, C.dim).next_to(self._c2p(self.L0, 0), LEFT, buff=0.3)
        self.axis = VGroup(ax, tk, cap)
        self.curve = VMobject().set_stroke(C.purple, 3)
        self.curve.set_points_as_corners([self._c2p(self.lags[0], self.corr[0])] * 2)
        self._drawn = self.L0
        self.over = VGroup()
        self.add(self.axis, self.strips, self.names, self.curve, self.over)

    # ------------------------------------------------------------------------------------------- geometry
    def _strip(self, s, shift, yy, col):
        k = int(round(shift / self.dt))
        seg = s[self.i0 + k:self.i1 + k]
        xs = np.linspace(self.x0, self.x0 + self.W, len(seg))
        pts = [np.array([x, yy + (v - self.mid) / self.sc * self.sH, 0]) for x, v in zip(xs, seg)]
        return VMobject().set_points_as_corners(pts).set_stroke(col, 2.5)

    def _corr(self, shift):
        k = int(round(shift / self.dt))
        da, db = np.diff(self.a[self.i0:self.i1]), np.diff(self.b[self.i0 + k:self.i1 + k])
        return float(np.corrcoef(da, db)[0, 1])

    def _c2p(self, lag, c):
        u = (lag - self.L0) / (self.L1 - self.L0) * self.W
        return np.array([self.x0 + u, self.yc + max(c, 0) * self.cH, 0])

    # ------------------------------------------------------------------------------------------- steps
    def intro(self, run_time=1.0):
        return intro_step(self, Create(self.strips[0]), Create(self.strips[1]), FadeIn(self.names),
                          FadeIn(self.axis), lag_ratio=0.15, run_time=run_time)

    def slide(self, to, run_time=2.0):
        """Strip B slides to shift `to`; lags passed on the way (beyond those drawn) extend the correlation curve."""
        s0 = self.sh.get_value()
        lo0 = self._drawn

        def strip_b(m, t):
            m.become(self._strip(self.b, s0 + (to - s0) * t, self.yb, self.cols[1]))

        def upd(m, t):
            s = s0 + (to - s0) * t
            hi = max(lo0, s)
            sel = self.lags[self.lags <= hi + 1e-9]
            if len(sel) > 1:
                m.set_points_as_corners([self._c2p(l, c) for l, c in zip(sel, self.corr[:len(sel)])])
        self._drawn = max(lo0, to)
        return step(self, self.sh.animate(rate_func=linear).set_value(to), UpdateFromAlphaFunc(self.strips[1], strip_b),
                    UpdateFromAlphaFunc(self.curve, upd), run_time=run_time)

    def peak(self, label="", color=C.yellow, run_time=0.8):
        """Dashed mark at the best lag on the correlation axis + label above the peak."""
        p = self._c2p(self.best, max(self.corr))
        ln = DashedLine(self._c2p(self.best, 0), p, dash_length=0.08).set_stroke(color, 2)
        d = Dot(p, 0.08, color=color)
        g = VGroup(ln, d)
        if label:
            g.add(halo(T(label, FS.label, color)).next_to(p, UP, buff=0.15))
        return step(self, into(self.over, AnimationGroup(Create(ln), FadeIn(d), *[FadeIn(m) for m in g[2:]]), *g),
                    run_time=run_time)

"""Data-visualisation helpers on top of vkit/style.py.

Every helper builds a VGroup with named parts and methods that RETURN animations, so the scene keeps control of
timing (self.play_at(mark, ...), run_time=...). Charts are centred in the content area (below CONTENT_TOP, above
CONTENT_BOTTOM) at their default sizes; move them freely, all data->scene mapping follows.

    from vkit.charts import *          # also re-exports manim + vkit.style
    b = bars([0.26, 0.29, 0.16], ["A", "B", "C"], fmt=pct, caption="share of runs")
    self.play_at("count", b.grow())
    self.play_at("volume", b.morph([0.004, 0.014, 0.029], caption="share of cost"))

Cheat-sheet: prompts/library_api.md. Demos: primitives/charts/demos/vkit_*_demo.py, template_project/scenes/.
"""
from vkit.style import *

CONTENT_CENTER = (CONTENT_TOP + CONTENT_BOTTOM) / 2 * UP
NB = NNBSP                                  # no-break space between a number and its unit
_MID = {}


def _mid(size):
    """Half the digit height at `size` (vertical 'optical middle' of a label above its baseline)."""
    return _MID.setdefault(size, T("0", size).height / 2)


def _put(m, p, edge=LEFT, size=FS.small):
    """Shift Text m so its `edge` side (LEFT / RIGHT / ORIGIN = centre) is at p.x and its digit middle at p.y."""
    return m.shift([p[0] - m.get_critical_point(edge)[0], p[1] - baseline(m) - _mid(size), 0])


def nice_ticks(lo, hi, n=5):
    """Round tick values covering [lo, hi] with ~n steps of 1, 2, 2.5 or 5 x 10^k: nice_ticks(-0.21, 0.48)."""
    raw = (hi - lo) / n
    mag = 10 ** np.floor(np.log10(raw))
    step = mag * next(m for m in (1, 2, 2.5, 5, 10) if m * mag >= raw * 0.999)
    return np.arange(np.floor(lo / step + 1e-9), np.ceil(hi / step - 1e-9) + 1) * step


def _nd(step):
    """Decimals needed to print multiples of `step`."""
    nd = max(0, -int(np.floor(np.log10(step) + 1e-9)))
    return nd + int(abs(step * 10 ** nd - round(step * 10 ** nd)) > 1e-6)


ZERO_GAP = 0.75                                  # decades between the fake '0' slot and the first decade


def _u(x, log, u0):
    """Axis coordinate: log10(x) on log axes (x <= 0 -> the fake '0' slot u0), x itself otherwise."""
    x = np.asarray(x, float)
    return np.where(x > 0, np.log10(np.where(x > 0, x, 1)), u0) if log else x


def _ticks(ticks, f=None, log=False):
    """Normalise ticks to (value, label) pairs; bare values get fmt() with the decimals their spacing needs."""
    vals = sorted(t[0] if isinstance(t, tuple) else t for t in ticks)
    if f is None:
        nd = _nd(np.min(np.diff(vals))) if len(vals) > 1 else 0
        f = (lambda v: fmt(v, max(0, -int(np.floor(np.log10(v)))) if v > 0 else 0)) if log else (lambda v: fmt(v, nd))
    return [t if isinstance(t, tuple) else (t, f(t)) for t in ticks]


def dur(s, nd=0):
    """Duration label in the project language: dur(1e-4) -> '100 µs', dur(1.5e-3, 1) -> '1.5 ms', dur(300) -> '5 min'."""
    if s == 0:
        return "0"
    for unit, k in L["units"][:-1]:
        if abs(s) >= k * 0.999:
            return fmt(s / k, nd) + NB + unit
    return fmt(s * 1e9, nd) + NB + L["units"][-1][0]


def hhmm(s, t0="14:00"):
    """Clock-time label for an offset in seconds from t0: hhmm(1800) -> '14:30', hhmm(-1800) -> '13:30'.
    t_ticks=[(s, hhmm(s)) for s in range(-1800, 7201, 1800)]"""
    h, m = map(int, t0.split(":"))
    x = (h * 60 + m) * 60 + int(s)
    return f"{x // 3600 % 24:02d}:{x // 60 % 60:02d}"


def ramp(*colors, n):
    """n colours evenly spread along the path through `colors`: ramp(C.sky, C.yellow, C.orange, n=6)
    (small -> large aggressors: benign green -> informed red)."""
    cs = [ManimColor(c) for c in colors]
    out = []
    for f in np.linspace(0, 1, n) * (len(cs) - 1):
        k = min(int(f), len(cs) - 2)
        out.append(interpolate_color(cs[k], cs[k + 1], f - k).to_hex())
    return out


def _attach(parent, mob, anim):
    """Add `mob` to `parent` only when `anim` starts: play_at() builds animations before waiting for the mark, so
    nothing may change on screen at build time."""
    setup = anim._setup_scene

    def go(scene):
        parent.add(mob)
        setup(scene)
    anim._setup_scene = go
    return anim


def _detach(parent, mobs, anim):
    """Remove `mobs` from `parent` when `anim` has finished (FadeOut of chart extras)."""
    clean = anim.clean_up_from_scene

    def go(scene):
        clean(scene)
        parent.remove(*mobs)
    anim.clean_up_from_scene = go
    return anim


def _ink(c):
    """Colour usable for text: very dark palette colours (e.g. C.faint) fall back to C.dim."""
    return C.dim if ManimColor(c).to_hsl()[2] < 0.38 else c


def _recaption(num, s):
    """In-place cross-fade of a caption Num to string s (fade out, swap, fade in); no submobject swapping."""
    def f(m, a):
        if a >= 0.5:
            m.set(s)
        m.set_opacity(abs(1 - 2 * a))
    return UpdateFromAlphaFunc(num, f)


def _dim_to(mobs, opacity):
    return AnimationGroup(*[m.animate.set_opacity(opacity) for m in mobs])


def _knock(t, buff=0.06):
    """Label on an opaque background patch, drawn above lines: lines added later pass behind it."""
    bg = Rectangle(width=t.width + 2 * buff, height=t.height + 2 * buff, stroke_width=0, fill_color=C.bg,
                   fill_opacity=1).move_to(t)
    return VGroup(bg, t).set_z_index(3)


def _key(label, color, dash, size=FS.small):
    """Legend entry: short dashed sample line + label (label's digit middle on the line)."""
    ln = DashedLine(ORIGIN, 0.5 * RIGHT, dash_length=dash, dashed_ratio=0.6, stroke_width=3, color=color)
    return VGroup(ln, _put(T(label, size, color), [0.64, 0, 0], LEFT, size))


def _hits(m, pts, boxes=(), pad=0.1):
    """Does m's bounding box (grown by pad) contain any of the points (N, 3) or overlap any (l, b, r, t) box?"""
    l, b = m.get_corner(DL)[:2] - pad
    r, t = m.get_corner(UR)[:2] + pad
    return bool(np.any((pts[:, 0] > l) & (pts[:, 0] < r) & (pts[:, 1] > b) & (pts[:, 1] < t))) or any(
        l < R and L < r and b < T_ and B < t for L, B, R, T_ in boxes)


# ------------------------------------------------------------------------------------------- primitives


class Num(VGroup):
    """Re-renderable text for live numbers: n = Num("0 %"); n.set("12,3 %"). The baseline point of `edge`
    (LEFT / RIGHT / ORIGIN = centre) stays pinned, later moves/scales of the group are followed, renders are cached.
    Num("0", FS.huge).add_updater(lambda m: m.set(fmt(tracker.get_value())))"""

    def __init__(self, s, size=FS.small, color=C.text, edge=LEFT, font=SERIF, weight=NORMAL, back=0):
        super().__init__()
        self.kw, self.edge, self.cache, self.s = dict(size=size, color=color, font=font, weight=weight), edge, {}, s
        self.back = back                                  # >0: background-coloured outline hides lines behind glyphs
        self.pin, self.probe = VectorizedPoint(ORIGIN), VectorizedPoint(0.01 * RIGHT)
        self.text = self._render(s)
        self.add(self.pin, self.probe, self.text)

    def k(self):
        """Current scale factor of the group (1 = as created)."""
        return np.linalg.norm(self.probe.get_center() - self.pin.get_center()) / 0.01

    def _render(self, s):
        if s not in self.cache:
            self.cache[s] = T(s, **self.kw).set_stroke(C.bg, self.back, background=True)
        t = self.cache[s].copy().scale(self.k())
        p = self.pin.get_center()
        return t.shift([p[0] - t.get_critical_point(self.edge)[0], p[1] - baseline(t), 0])

    def set(self, s, force=False):
        """Show string s. The glyph mobject is updated in place (become), never swapped."""
        if s == self.s and not force:
            return self
        a = max((m.get_fill_opacity() for m in self.text.family_members_with_points()), default=1)
        self.text.become(self._render(s).set_opacity(a))
        self.s = s
        return self

    def place(self, p, edge=None):
        """Move the pinned baseline point to p (optionally switch the pinned edge)."""
        self.edge = self.edge if edge is None else edge
        d = np.asarray(p, float) - self.pin.get_center()
        self.pin.shift(d)
        self.probe.shift(d)
        return self.set(self.s, force=True)


class GrowBar(Transform):
    """Introduce a bar by stretching it out of its `edge` along one axis only: self.play(GrowBar(rect, DOWN))."""

    def __init__(self, mobject, edge=DOWN, **kw):
        self.edge = edge
        super().__init__(mobject, introducer=True, **kw)

    def create_target(self):
        return self.mobject

    def create_starting_mobject(self):
        return self.mobject.copy().stretch(0, 0 if self.edge[0] else 1, about_edge=self.edge)


def _dense(pts, n=300):
    """Resample a polyline evenly by length (Create then draws it at constant speed, left to right)."""
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    s = np.linspace(0, d[-1], n)
    return np.stack([np.interp(s, d, pts[:, j]) for j in range(3)], axis=1)


def _length(pts):
    return np.linalg.norm(np.diff(np.asarray(pts), axis=0), axis=1).sum()


def _polyline(pts, color, width=4, n=300):
    return VMobject(stroke_color=color, stroke_width=width).set_points_as_corners(_dense(np.asarray(pts), n))


# ----------------------------------------------------------------------------------------------- axes


class Plot(VGroup):
    """Axes frame: thin grey axes, gridlines, locale tick labels and the data->scene map c2p(x, y).
    Ticks are values or (value, "label") pairs. log_x=True maps x by log10; a tick at x = 0 adds a fake '0' slot left
    of the first decade (with an axis break), so zero horizons/latencies sit on a log axis.
    p = Plot((0.1, 300), (-0.25, 0.5), log_x=True, x_ticks=[(0, "0"), (1, dur(1))]); dot = Dot(p.c2p(1, 0.2))"""

    def __init__(self, x_range, y_range, width=9.6, height=4.4, log_x=False, x_ticks=(), y_ticks=None, x_label=None,
                 y_label=None, y_fmt=None, grid=True, zero_line=True, y_axis=True, x_pad=0.03):
        super().__init__()
        xt = _ticks(x_ticks, log=log_x)
        self.log, self.zero = log_x, log_x and any(v == 0 for v, _ in xt)
        lo, hi = x_range
        self.u0 = np.log10(lo) - (ZERO_GAP if self.zero else 0) if log_x else 0
        umin, umax = (self.u0, np.log10(hi)) if log_x else (lo, hi)
        pad = x_pad * (umax - umin)
        self.umin, self.umax = umin - pad, umax + pad
        self.ymin, self.ymax = y_range
        self.W, self.H = width, height
        self.dl, self.ur = VectorizedPoint(ORIGIN), VectorizedPoint([width, height, 0])
        if y_ticks is None:
            yv = nice_ticks(self.ymin, self.ymax)
            y_ticks = list(yv[(yv >= self.ymin - 1e-9) & (yv <= self.ymax + 1e-9)])
        yt = _ticks(y_ticks, y_fmt)
        L, R, B, Tp = 0, width, 0, height
        self.grid = VGroup(*[Line([L, self.y2s(v), 0], [R, self.y2s(v), 0], color=C.grid, stroke_width=1.2)
                             for v, _ in yt if grid and v > self.ymin + 1e-9])
        self.axes = VGroup()
        if self.zero:                                     # x axis with a break between '0' and the first decade
            m = (self.x2s(0) + self.x2s(lo)) / 2
            self.axes.add(Line([L, B, 0], [m - 0.06, B, 0]), Line([m + 0.06, B, 0], [R, B, 0]),
                          *[Line([m + dx - 0.05, B - 0.11, 0], [m + dx + 0.05, B + 0.11, 0]) for dx in (-0.06, 0.06)])
        else:
            self.axes.add(Line([L, B, 0], [R, B, 0]))
        if y_axis:
            self.axes.add(Line([L, B, 0], [L, Tp, 0]))
        self.axes.add(*[Line([self.x2s(v), B, 0], [self.x2s(v), B - 0.08, 0]) for v, _ in xt])
        if zero_line and self.ymin < 0 < self.ymax:
            self.axes.add(Line([L, self.y2s(0), 0], [R, self.y2s(0), 0]))
        self.axes.set_stroke(C.faint, 2)
        self.xl = VGroup(*[T(s, FS.small, C.dim).next_to([self.x2s(v), B - 0.08, 0], DOWN, buff=0.12) for v, s in xt])
        if len(self.xl):
            align_baselines(list(self.xl))
        self.yl = VGroup(*[_put(T(s, FS.small, C.dim), [L - 0.18, self.y2s(v), 0], RIGHT) for v, s in yt])
        if len(self.xl) and len(self.yl):                 # corner: first x label under the lowest y label -> lower x row
            yb, xb = min(self.yl, key=lambda m: m.get_y()), min(self.xl, key=lambda m: m.get_x())
            if xb.get_left()[0] < yb.get_right()[0] + 0.08:
                self.xl.shift(DOWN * max(0, xb.get_top()[1] - yb.get_bottom()[1] + 0.12))
        self.labels = VGroup(self.xl, self.yl)
        if x_label:
            self.x_label = T(x_label, FS.small, C.dim).next_to(self.xl if len(self.xl) else self.axes, DOWN, buff=0.22)
            self.x_label.set_x(width / 2)
            self.labels.add(self.x_label)
        if y_label:
            self.y_label = T(y_label, FS.small, C.dim).next_to([L, Tp, 0], UP, buff=0.28)
            self.y_label.align_to(self.yl if len(self.yl) else self.axes, LEFT)
            self.labels.add(self.y_label)
        self.add(self.dl, self.ur, self.grid, self.axes, self.labels)

    def u(self, x):
        return _u(x, self.log, self.u0)

    def x2s(self, x):
        """Data x -> scene x (works after the chart was moved/scaled)."""
        a, b = self.dl.get_x(), self.ur.get_x()
        return a + (self.u(x) - self.umin) / (self.umax - self.umin) * (b - a)

    def y2s(self, y):
        a, b = self.dl.get_y(), self.ur.get_y()
        return a + (np.asarray(y, float) - self.ymin) / (self.ymax - self.ymin) * (b - a)

    def c2p(self, x, y):
        """Data -> scene point(s); vectorised: c2p(xs, ys) -> (N, 3)."""
        sx, sy = np.broadcast_arrays(self.x2s(x), self.y2s(y))
        return np.stack([sx, sy, np.zeros_like(sx)], axis=-1)

    def box(self):
        """(left, bottom, right, top) of the plot area in scene units."""
        return self.dl.get_x(), self.dl.get_y(), self.ur.get_x(), self.ur.get_y()

    def intro(self, run_time=1.2):
        """Axes draw in, grid and tick labels fade in."""
        return AnimationGroup(Create(self.axes), FadeIn(self.grid), FadeIn(self.labels), lag_ratio=0.15,
                              run_time=run_time)


# ----------------------------------------------------------------------------------------------- bars


class Bars(VGroup):
    """Bar chart (vertical or horizontal), one or several series, value labels in the locale number format.
    values: list (one series) or list of lists (series x categories, grouped bars). signed=True colours by sign
    (C.gain / C.loss = sky / orange) around a zero baseline. Parts: .bars[s][i], .vals[s][i] (Num), .cats[i], .base, .caption,
    .legend. Methods return animations: grow(series=None), morph(values, series=0, caption=None), highlight(i), reset().
        b = bars([0.264, 0.291, 0.165], ["A", "B", "C"], fmt=lambda v: pct(v), caption="share of runs")
        self.play(b.grow()); self.play(b.morph([0.004, 0.014, 0.029], caption="share of cost")); self.play(b.highlight(2))
    """

    def __init__(self, values, labels, horizontal=False, colors=None, fmt=fmt, signed=False, names=None, caption=None,
                 width=None, height=None, vmax=None, thickness=0.62, size=FS.small, value_size=None, x_label=None):
        super().__init__()
        V = np.atleast_2d(np.asarray(values, float))
        S, n = V.shape
        self.V, self.f, self.hz, self.signed, self.vs = V.copy(), fmt, horizontal, signed, value_size or size
        if signed:
            self.colors = [[C.gain if v >= 0 else C.loss for v in row] for row in V]
        elif S > 1:
            self.colors = [[c] * n for c in (colors or SERIES)[:S]]
        else:
            colors = colors or SERIES[0]
            self.colors = [[colors] * n if isinstance(colors, str) else list(colors)]
        lo, hi = min(0, V.min()), max(0, V.max()) if vmax is None else vmax
        if horizontal:
            W, H = width or 6.6, height or min(4.8, 0.62 * n * (1 + 0.6 * (S - 1)) + 0.4)
        else:
            W, H = width or min(11.0, 1.7 * n * (1 + 0.45 * (S - 1))), height or 3.6
        self.span, self.lo, self.hi = (W if horizontal else H), lo, hi
        self.k = self.span / (hi - lo)                          # scene units per value unit
        self.z0 = -self.span / 2 - lo * self.k                  # baseline coordinate (x if horizontal else y)
        thickness = thickness if S == 1 else max(thickness, 0.8)
        slot = (H if horizontal else W) / n
        grp = min(thickness * slot, (0.58 if horizontal else 1.15) * S)
        self.bw = grp / S - (0.06 if S > 1 else 0)
        self.c = [(H / 2 - slot * (i + 0.5)) if horizontal else (-W / 2 + slot * (i + 0.5)) for i in range(n)]
        self.off = [-grp / 2 + grp / S * (s + 0.5) for s in range(S)]
        self.ref = VectorizedPoint(ORIGIN)                     # follows moves: all geometry is relative to it
        self.bars = VGroup(*[VGroup(*[self._rect(s, i, V[s, i]) for i in range(n)]) for s in range(S)])
        self.vals = VGroup(*[VGroup(*[Num(fmt(V[s, i]), self.vs, C.text, ORIGIN) for i in range(n)]) for s in range(S)])
        for s in range(S):
            for i in range(n):
                self._label(self.vals[s][i], s, i, V[s, i])
        if horizontal:
            neg_w = max([self.vals[s][i].width + 0.15 for s in range(S) for i in range(n) if V[s, i] < 0], default=0)
            x = -W / 2 - neg_w - 0.3 * (lo < 0) - 0.25
            self.cats = VGroup(*[_put(T(l, size, C.text), [x, self.c[i], 0], RIGHT, size) for i, l in enumerate(labels)])
            self.base = Line([self.z0, H / 2 + 0.12, 0], [self.z0, -H / 2 - 0.12, 0], stroke_color=C.faint, stroke_width=2)
        else:
            y = self.z0 - 0.2 if lo == 0 else -H / 2 - 0.25 - max(self.vals[0][0].height, 0.3)
            self.cats = VGroup(*[T(l, size, C.dim).next_to([self.c[i], y, 0], DOWN, buff=0) for i, l in enumerate(labels)])
            if all("\n" not in l for l in labels):
                align_baselines(list(self.cats))
            self.base = Line([-W / 2 - 0.2, self.z0, 0], [W / 2 + 0.2, self.z0, 0], stroke_color=C.faint, stroke_width=2)
        self.add(self.ref, self.base, self.bars, self.vals, self.cats)
        self.x_label = T(x_label, size, C.dim).next_to(self.cats, DOWN if not horizontal else LEFT, buff=0.3) \
            if x_label else VGroup()
        if x_label and horizontal:
            self.x_label.next_to(self.base, DOWN, buff=0.3).set_x(self.base.get_x() + W / 2 - lo * self.k / 2)
        self.add(self.x_label)
        top = self.get_top()[1]
        self.legend = legend(list(zip(names, [c[0] for c in self.colors]))) if names else VGroup()
        self.caption = Num(caption, FS.label, C.text, LEFT) if caption else VGroup()
        head = VGroup(*[m for m in (self.caption, self.legend) if len(m.submobjects)]).arrange(RIGHT, buff=0.8)
        head.next_to([self.get_left()[0], top, 0], UP, buff=0.35, aligned_edge=LEFT)
        self.add(self.caption, self.legend)
        self.move_to(CONTENT_CENTER)

    def _p(self, a, b):
        """Point from (along-value, across) coordinates relative to the chart origin."""
        return self.ref.get_center() + (np.array([a, b, 0]) if self.hz else np.array([b, a, 0]))

    def _rect(self, s, i, v):
        L = max(abs(v) * self.k, 1e-3)
        r = Rectangle(width=L if self.hz else self.bw, height=self.bw if self.hz else L, stroke_width=0,
                      fill_color=self.colors[s][i], fill_opacity=1)
        return r.move_to(self._p(self.z0 + np.sign(v or 1) * L / 2, self.c[i] + self.off[s]))

    def _label(self, m, s, i, v, end=None):
        end, pos = self.z0 + v * self.k if end is None else end, v >= 0
        if self.hz:
            m.place(self._p(end + (0.16 if pos else -0.16), self.c[i] + self.off[s]) + DOWN * _mid(self.vs) * m.k(),
                    LEFT if pos else RIGHT)
        else:
            m.place(self._p(end + (0.14 if pos else -0.14 - 2 * _mid(self.vs) * m.k()), self.c[i] + self.off[s]), ORIGIN)
        return m.set(self.f(v))

    def grow(self, series=None, run_time=1.6, lag=0.12):
        """Baseline + labels appear, bars grow from the baseline while their values count up."""
        ss = range(len(self.V)) if series is None else [series]
        edge = (LEFT if self.hz else DOWN)

        def bar(s, i):
            v = self.V[s, i]
            e = -edge if v < 0 else edge
            return AnimationGroup(GrowBar(self.bars[s][i], e), UpdateFromAlphaFunc(
                self.vals[s][i], lambda m, a: self._label(m, s, i, v * a).set_opacity(min(1, 3 * a))))
        frame = [Create(self.base), FadeIn(self.cats), FadeIn(self.caption), FadeIn(self.legend),
                 FadeIn(self.x_label)] if series in (None, 0) else []
        return AnimationGroup(*frame, LaggedStart(*[bar(s, i) for s in ss for i in range(self.V.shape[1])],
                                                  lag_ratio=lag), lag_ratio=0.2, run_time=run_time)

    def morph(self, values, series=0, caption=None, run_time=1.6):
        """Bars change to new values (labels count), the caption cross-fades: b.morph(cost, caption="share of cost").
        If the new values don't fit, the whole chart rescales (pass vmax= at build time to keep one scale)."""
        V = self.V.copy()
        V[series] = np.asarray(values, float)
        k0, z0 = self.k, self.z0
        self.lo, self.hi = min(self.lo, V.min()), max(self.hi, V.max())
        self.k = self.span / (self.hi - self.lo)
        self.z0 = -self.span / 2 - self.lo * self.k
        anims = [self.base.animate.shift(self._p(self.z0 - z0, 0) - self._p(0, 0))] if self.z0 != z0 else []
        for s in range(len(V)):
            for i in range(V.shape[1]) if s == series or self.k != k0 else []:
                v0, v1 = self.V[s, i], V[s, i]
                e0, e1 = z0 + v0 * k0, self.z0 + v1 * self.k
                if self.signed:
                    self.colors[s][i] = C.gain if v1 >= 0 else C.loss
                anims += [Transform(self.bars[s][i], self._rect(s, i, v1)), UpdateFromAlphaFunc(
                    self.vals[s][i], lambda m, a, s=s, i=i, v0=v0, v1=v1, e0=e0, e1=e1:
                    self._label(m, s, i, v0 + (v1 - v0) * a, e0 + (e1 - e0) * a))]
        self.V = V
        if caption:
            anims.append(_recaption(self.caption, caption))
        return AnimationGroup(*anims, run_time=run_time)

    def highlight(self, i, series=0, color=None, dim=0.22):
        """Dim every other bar/value/category; optionally recolour the highlighted bar."""
        others = [m for s in range(len(self.V)) for j in range(self.V.shape[1]) if (s, j) != (series, i)
                  for m in (self.bars[s][j], self.vals[s][j])] + [c for j, c in enumerate(self.cats) if j != i]
        anims = [_dim_to(others, dim), _dim_to([self.bars[series][i], self.vals[series][i], self.cats[i]], 1)]
        if color:
            anims.append(self.bars[series][i].animate.set_fill(color))
        return AnimationGroup(*anims)

    def reset(self):
        """Undo highlight(): full opacity, original colours."""
        return AnimationGroup(*[b.animate.set_fill(self.colors[s][i], 1) for s, row in enumerate(self.bars)
                                for i, b in enumerate(row)], _dim_to([*self.vals, *self.cats], 1))


def bars(values, labels, horizontal=False, colors=None, fmt=fmt, signed=False, **kw):
    """Bar chart -> Bars (see Bars for parts/methods). Horizontal signed example (gain/loss colours):
    b = bars([0.27, 0.15, 0.03, -0.25], ["cache", "retries", "parsing", "timeouts"], horizontal=True,
             signed=True, fmt=lambda v: fmt(v, 2, sign=True)); self.play(b.grow())"""
    return Bars(values, labels, horizontal, colors, fmt, signed, **kw)


def paired_bars(a, b, labels, names, colors=(C.grey, C.orange), fmt=fmt, **kw):
    """Two bars per category with a legend -> Bars with 2 series; grow them together or one after another:
    pb = paired_bars(count_share, lots_share, buckets, ("share of runs", "share of cost"), fmt=pct)
    self.play(pb.grow(0)); self.play(pb.grow(1))"""
    return Bars([a, b], labels, colors=list(colors), fmt=fmt, names=names, **kw)


# ------------------------------------------------------------------------------------- parts of a whole


def _pack(items, xs, lo, hi, gap=0.3):
    """Shift item centres xs (sorted) the least so neighbours don't overlap and all stay within [lo, hi]."""
    w = [m.width for m in items]
    xs = list(xs)
    for j in range(1, len(xs)):
        xs[j] = max(xs[j], xs[j - 1] + (w[j - 1] + w[j]) / 2 + gap)
    xs[-1] = min(xs[-1], hi - w[-1] / 2)
    for j in range(len(xs) - 2, -1, -1):
        xs[j] = min(xs[j], xs[j + 1] - (w[j] + w[j + 1]) / 2 - gap)
    return [x + max(0, lo - (xs[0] - w[0] / 2)) for x in xs]


class StackedBar(VGroup):
    """100% horizontal stacked bar. A label goes inside its segment (name over value, dark text; a long name may
    wrap onto two lines) when it fits; otherwise below the bar as a staircase (one row per label, right-aligned to an
    elbow leader from its segment, so leaders never cross). Parts: .track, .segs[i], .tags[i], .leaders[i].
    Methods: intro() (empty track), fill(i) (segment i grows from its left edge + its label), fill_all().
        sb = stacked_bar([58.5, 22.1, 9.4, 6.1, 2.3, 1.6], ["compute", "network", "disk", "queue",
                         "retries", "unexplained"], [C.blue, C.pink, C.gold, C.grey, C.purple, C.faint])
        self.play(sb.intro()); for i in range(6): self.play_at(f"s{i}", sb.fill(i))"""

    def __init__(self, parts, labels, colors, width=11.6, height=1.1, fmt=lambda v: pct(v, 1), size=FS.small,
                 inside=True, row=0.42):
        super().__init__()
        p = np.asarray(parts, float)
        p = p / p.sum()
        x = -width / 2 + width * np.r_[0, np.cumsum(p)]
        self.track = Rectangle(width=width + 0.1, height=height + 0.1, stroke_color=C.faint, stroke_width=1.5)
        self.segs = VGroup(*[Rectangle(width=max(x[i + 1] - x[i] - 0.025, 1e-3), height=height, stroke_width=0,
                                       fill_color=c, fill_opacity=1).move_to([(x[i] + x[i + 1]) / 2, 0, 0])
                             for i, c in enumerate(colors)])
        self.tags, self.leaders = VGroup(), VGroup()
        outs = []
        for i, (name, c) in enumerate(zip(labels, colors)):
            fits = None
            for nm in ([name, name.replace(" ", "\n", 1)] if " " in name else [name]) if inside else []:
                t = VGroup(T(nm, size, C.bg), T(fmt(p[i]), size, C.bg, weight=BOLD)).arrange(DOWN, buff=0.08)
                if t.width + 0.22 < self.segs[i].width and t.height + 0.1 < height:
                    fits = t.move_to(self.segs[i])
                    break
            if fits is None:
                fits = VGroup(T(name, size, C.text), T(fmt(p[i]), size, _ink(c), weight=BOLD)).arrange(RIGHT, buff=0.14)
                align_baselines(list(fits))
                outs.append(i)
            self.tags.add(fits)
            self.leaders.add(VMobject())
        bottom = -height / 2 - 0.05
        for j, i in enumerate(outs):                     # staircase: left-most segment on the top row
            X = self.segs[i].get_x()
            y = bottom - 0.42 - j * row
            t = self.tags[i]
            _put(t[0], [X - 0.16 - t.width, y, 0], LEFT, size)
            _put(t[1], [t[0].get_right()[0] + 0.14, y, 0], LEFT, size)
            self.leaders.submobjects[i] = VMobject(stroke_color=C.dim, stroke_width=1.5).set_points_as_corners(
                [[X, bottom - 0.04, 0], [X, y, 0], [X - 0.1, y, 0]])
        self.add(self.track, self.segs, self.leaders, self.tags)
        self.move_to(CONTENT_CENTER)

    def intro(self, run_time=0.8):
        return Create(self.track, run_time=run_time)

    def fill(self, i, run_time=1.0):
        """Segment i grows out of its left edge, then its label (and leader) appear."""
        return AnimationGroup(GrowBar(self.segs[i], LEFT, run_time=run_time),
                              Create(self.leaders[i], run_time=0.4 * run_time),
                              FadeIn(self.tags[i], shift=0.08 * RIGHT, run_time=0.5 * run_time), lag_ratio=0.5)

    def fill_all(self, run_time=4.0):
        return LaggedStart(*[self.fill(i) for i in range(len(self.segs))], lag_ratio=0.6, run_time=run_time)


def stacked_bar(parts, labels, colors, **kw):
    """100% stacked bar -> StackedBar (see there). parts may be raw numbers, they are normalised."""
    return StackedBar(parts, labels, colors, **kw)


class Waffle(VGroup):
    """10x10 grid of squares coloured by category (alternative to the stacked bar), legend with shares on the right.
    Cells are filled column by column from the bottom-left. Parts: .cells, .cat (category per cell), .legend[i].
    Methods: intro() (empty grid), fill(i) (category i lights up), fill_all().
        w = waffle([58.5, 22.1, 9.4, 10], ["compute", "network", "disk", "other"],
                   [C.blue, C.pink, C.gold, C.grey]); self.play(w.intro()); self.play(w.fill(0))"""

    def __init__(self, parts, labels, colors, n=10, cell=0.42, gap=0.07, fmt=lambda v: pct(v, 1), size=FS.small,
                 show_legend=True):
        super().__init__()
        p = np.asarray(parts, float)
        p = p / p.sum()
        raw = p * n * n
        cnt = np.floor(raw).astype(int)
        cnt[np.argsort(cnt - raw)[: n * n - cnt.sum()]] += 1      # largest remainder -> exactly n*n cells
        self.cat, self.colors = np.repeat(np.arange(len(p)), cnt), list(colors)
        step = cell + gap
        self.cells = VGroup(*[RoundedRectangle(width=cell, height=cell, corner_radius=0.06, fill_color=C.panel,
                                               fill_opacity=1, stroke_color=C.grid, stroke_width=1.2)
                              .move_to([(k // n) * step, (k % n) * step, 0]) for k in range(n * n)])
        rows = []
        for name, c, v in zip(labels, colors, p):
            sw = RoundedRectangle(width=0.3, height=0.3, corner_radius=0.05, stroke_width=0, fill_color=c, fill_opacity=1)
            t, val = T(name, size, C.text), T(fmt(v), size, _ink(c), weight=BOLD)
            rows.append(VGroup(sw, t, val))
        self.legend = VGroup(*rows)
        if show_legend:
            wn = max(r[1].width for r in rows)
            for j, (sw, t, val) in enumerate(rows):
                y = -j * 0.62
                _put(t, [0.5, y, 0], LEFT, size)
                _put(val, [0.5 + wn + 0.3, y, 0], LEFT, size)
                sw.move_to([0.15, y, 0])
            self.legend.next_to(self.cells, RIGHT, buff=0.8)
            self.add(self.cells, self.legend)
        else:
            self.add(self.cells)
        self.move_to(CONTENT_CENTER)

    def intro(self, run_time=1.0):
        return LaggedStart(*[FadeIn(c, scale=0.6) for c in self.cells], lag_ratio=0.01, run_time=run_time)

    def fill(self, i, run_time=1.2):
        cells = [c for c, k in zip(self.cells, self.cat) if k == i]
        return AnimationGroup(LaggedStart(*[c.animate.set_fill(self.colors[i], 1).set_stroke(self.colors[i], 0)
                                            for c in cells], lag_ratio=min(0.08, 2.5 / len(cells))),
                              FadeIn(self.legend[i], shift=0.1 * RIGHT), lag_ratio=0.15, run_time=run_time)

    def fill_all(self, run_time=4.0):
        return LaggedStart(*[self.fill(i) for i in range(len(self.legend))], lag_ratio=0.5, run_time=run_time)


def waffle(parts, labels, colors, **kw):
    """10x10 waffle -> Waffle (see there)."""
    return Waffle(parts, labels, colors, **kw)


# ----------------------------------------------------------------------------------------------- lines


def _auto_y(vals, n=5, pad=0.06):
    v = np.asarray(vals, float)
    v = v[np.isfinite(v)]
    lo, hi = v.min(), v.max()
    t = nice_ticks(lo - pad * (hi - lo), hi + pad * (hi - lo), n)
    return t[0], t[-1]


class LineChart(Plot):
    """Multi-series line chart on a Plot (lin or log x). series: {name: (x, y)} or {name: (x, y, lo, hi)} for a
    confidence band (NaN where missing). Names go at the line ends (labels="end", de-overlapped) or into a legend
    (labels="legend"). Parts: .lines[name], .dots[name], .bands[name], .tags[name] (+ Plot parts).
    Methods: intro() (axes), draw(*names) (left-to-right, dots pop as the pen passes), focus(*names), unfocus().
        lc = line_chart({"small": (h, m1), "large": (h, m500, lo, hi)}, log_x=True,
                        x_ticks=[(v, dur(v)) for v in (0, 0.1, 1, 60)], y_label="error, %")
        self.play(lc.intro()); self.play(lc.draw("small")); self.play(lc.draw("large")); self.play(lc.focus("large"))"""

    def __init__(self, series, log_x=False, x_ticks=(), y_ticks=None, x_range=None, y_range=None, colors=None,
                 labels="end", zero_line=True, dots=True, width=None, height=4.4, x_label=None, y_label=None, y_fmt=None,
                 stroke=4, size=FS.small, band_opacity=0.16):
        data = {k: [np.asarray(a, float) for a in v] for k, v in series.items()}
        xs = np.concatenate([d[0] for d in data.values()])
        if x_range is None:
            x_range = (xs[xs > 0].min() if log_x else xs.min(), xs.max())
        if y_range is None:
            y_range = _auto_y(np.concatenate([np.concatenate(d[1:]) for d in data.values()]))
        width = width or (9.4 if labels == "end" else 10.6)
        super().__init__(x_range, y_range, width, height, log_x, x_ticks, y_ticks, x_label, y_label, y_fmt,
                         zero_line=zero_line)
        cols = colors or SERIES
        self.colors = dict(zip(data, cols if not isinstance(cols, dict) else [cols[k] for k in data]))
        self.lines, self.dots, self.bands, self.tags, self.band_opacity = {}, {}, {}, {}, band_opacity
        for k, d in data.items():
            o = np.argsort(d[0])
            x, y = d[0][o], d[1][o]
            c = self.colors[k]
            self.lines[k] = _polyline(self.c2p(x, y), c, stroke)
            self.dots[k] = VGroup(*[Dot(p, radius=0.06, color=c) for p in self.c2p(x, y)]) if dots else VGroup()
            self.bands[k] = VGroup()
            if len(d) == 4:
                lo, hi = d[2][o], d[3][o]
                f = np.isfinite(lo) & np.isfinite(hi)
                self.bands[k] = Polygon(*self.c2p(x[f], hi[f]), *self.c2p(x[f], lo[f])[::-1], stroke_width=0,
                                        fill_color=c, fill_opacity=band_opacity)
            self.tags[k] = T(k, size, c)
        if labels == "end":
            self._place_tags(size)
            self.legend = VGroup()
        else:
            self.legend = legend([(k, self.colors[k]) for k in data], line=True) if labels == "legend" else VGroup()
            self.legend.next_to(self.ur.get_center(), UP, buff=0.3).align_to(self.ur.get_center(), RIGHT)
            self.tags = {k: VGroup() for k in data}
        self.add(*self.bands.values(), *self.lines.values(), *self.dots.values(), *self.tags.values(), self.legend)
        self.move_to(CONTENT_CENTER)

    def _place_tags(self, size, gap=0.08):
        ks = sorted(self.tags, key=lambda k: -self.lines[k].get_end()[1])
        ys = [self.lines[k].get_end()[1] for k in ks]
        hs = [2 * _mid(size) + 2 * gap for _ in ks]
        for j in range(1, len(ys)):
            ys[j] = min(ys[j], ys[j - 1] - (hs[j - 1] + hs[j]) / 2)
        lo = self.dl.get_y() + hs[-1] / 2
        if ys[-1] < lo:
            ys[-1] = lo
            for j in range(len(ys) - 2, -1, -1):
                ys[j] = max(ys[j], ys[j + 1] + (hs[j] + hs[j + 1]) / 2)
        for k, y in zip(ks, ys):
            _put(self.tags[k], [self.lines[k].get_end()[0] + 0.22, y, 0], LEFT, size)

    def intro(self, run_time=1.2):
        return AnimationGroup(super().intro(run_time), FadeIn(self.legend, run_time=run_time))

    def draw(self, *names, run_time=2.0, lag=0.15):
        """Lines draw left to right (all, or the named ones, slightly staggered); dots pop as the pen passes,
        the band fades in along, the end label appears on arrival."""
        names = names or list(self.lines)

        def one(k):
            line, dots, band, tag = self.lines[k], self.dots[k], self.bands[k], self.tags[k]
            x0, x1 = line.get_start()[0], line.get_end()[0]
            fr = [(d.get_x() - x0) / (x1 - x0 + 1e-9) for d in dots]

            def upd(g, a):
                for d, f in zip(dots, fr):
                    d.set_opacity(float(np.clip((a - f) * 25 + 0.5, 0, 1)))
                band.set_fill(opacity=self.band_opacity * a)
                tag.set_opacity(float(np.clip((a - 0.9) * 10, 0, 1)))
            return AnimationGroup(Create(line), UpdateFromAlphaFunc(VGroup(dots, band, tag), upd))
        return LaggedStart(*[one(k) for k in names], lag_ratio=lag, run_time=run_time)

    def focus(self, *names, dim=0.18):
        """Fade every other series to `dim`."""
        anims = []
        for k in self.lines:
            a = 1 if k in names else dim
            anims += [self.lines[k].animate.set_stroke(opacity=a), _dim_to([self.dots[k], self.tags[k]], a)]
            if len(self.bands[k].points):
                anims.append(self.bands[k].animate.set_fill(opacity=self.band_opacity * a))
        return AnimationGroup(*anims)

    def unfocus(self):
        return self.focus(*self.lines, dim=1)


def line_chart(series, log_x=False, x_ticks=(), **kw):
    """Multi-series line chart -> LineChart (see there). Markout example (long-format CSV):
    d = pd.read_csv("curves.csv")            # columns: group, horizon_s, value, lo, hi
    series = {g: (q.horizon_s, q.markout_ticks) for g, q in d.groupby("group", sort=False)}
    lc = line_chart(series, log_x=True, x_ticks=[(v, dur(v)) for v in (0, 0.1, 1, 10, 60, 300)], y_label="error, %")"""
    return LineChart(series, log_x, x_ticks, **kw)


# ------------------------------------------------------------------------------------------- histogram


class Histogram(Plot):
    """Pre-binned histogram on a lin or log x axis (log default; an edge at 0 lands on the fake '0' slot when a tick
    at 0 is given). density (default = log_x) divides counts by the bin width in axis units, so wide bins don't
    look tall. No y axis by default (shares go into region labels). Parts: .bins (Rectangles), .extras.
    Methods: grow(), region(x0, x1, color, label), marker(x, label), quantile(q), clear().
        h = histogram(edges_us, races, x_ticks=[(1, dur(1e-6)), (1e3, dur(1e-3)), (1e6, dur(1))], x_range=(1, 1e7),
                      color=C.gold)
        self.play(h.grow()); self.play(h.marker(h.quantile(0.5), "median " + dur(1.5e-3, 1))); self.play(h.region(0, 5, C.yellow))"""

    def __init__(self, edges, counts, log_x=True, x_ticks=(), x_range=None, color=C.blue, density=None, width=10.4,
                 height=3.9, y_axis=False, y_ticks=None, x_label=None, y_label=None, y_fmt=None, headroom=1.45,
                 gap=0.035):
        e, c = np.asarray(edges, float), np.asarray(counts, float)
        if x_range is None:
            fe = e[np.isfinite(e)]
            x_range = (fe[fe > 0].min() if log_x else fe.min(), fe.max())
        lo, hi = np.clip(e[:-1], None, x_range[1]), np.clip(e[1:], None, x_range[1])
        keep = hi > lo
        self.lo, self.hi, self.c = lo[keep], hi[keep], c[keep]
        density = log_x if density is None else density
        self.bin_color = color
        self.edges0, self.counts0 = e, c
        zero = log_x and any(v == 0 for v, _ in _ticks(x_ticks, log=True))
        u0 = np.log10(x_range[0]) - (ZERO_GAP if zero else 0)
        h = self.c / (_u(self.hi, log_x, u0) - _u(self.lo, log_x, u0)) if density else self.c
        super().__init__(x_range, (0, h.max() * headroom), width, height, log_x, x_ticks,
                         y_ticks if y_axis else [], x_label, y_label, y_fmt, grid=y_axis, y_axis=y_axis, x_pad=0)
        self.bins = VGroup(*[Rectangle(width=max(self.x2s(b) - self.x2s(a) - gap, 1e-3), height=max(self.y2s(v) - self.y2s(0), 1e-3),
                                       stroke_width=0, fill_color=color, fill_opacity=1)
                             .move_to([(self.x2s(a) + self.x2s(b)) / 2, self.y2s(0), 0], aligned_edge=DOWN)
                             for a, b, v in zip(self.lo, self.hi, h)])
        self.extras = VGroup()
        self.remove(self.axes)
        self.add(self.bins, self.axes, self.extras)
        self.gap = gap
        self.move_to(CONTENT_CENTER)

    def grow(self, run_time=1.8):
        return AnimationGroup(self.intro(0.8), LaggedStart(*[GrowBar(b) for b in self.bins], lag_ratio=0.06),
                              lag_ratio=0.3, run_time=run_time)

    def quantile(self, q):
        """x at quantile q of the binned counts (interpolated within a bin in axis units: log-linear on log axes)."""
        cum = np.r_[0, np.cumsum(self.counts0)] / self.counts0.sum()
        j = min(np.searchsorted(cum, q, side="right") - 1, len(self.counts0) - 1)
        a, b = self.edges0[j], self.edges0[j + 1]
        f = (q - cum[j]) / (cum[j + 1] - cum[j])
        if self.log and a > 0:
            return 10 ** (np.log10(a) + f * (np.log10(b) - np.log10(a)))
        return a + f * (b - a)

    def region(self, x0, x1, color=C.yellow, label=None, size=FS.small):
        """Recolour the bins inside [x0, x1) and put a bracket + label above them."""
        sel = [b for b, a, z in zip(self.bins, self.lo, self.hi) if a >= x0 - 1e-12 and z <= x1 + 1e-12]
        L, R = min(b.get_left()[0] for b in sel), max(b.get_right()[0] for b in sel)
        y = max(b.get_top()[1] for b in sel) + 0.22
        br = VMobject(stroke_color=color, stroke_width=2).set_points_as_corners(
            [[L, y - 0.1, 0], [L, y, 0], [R, y, 0], [R, y - 0.1, 0]])
        g = VGroup(br)
        if label:
            t = T(label, size, color).next_to(br, UP, buff=0.14)
            bl, _, brr, _ = self.box()
            t.set_x(np.clip(t.get_x(), bl + t.width / 2, brr - t.width / 2))
            under = [b.get_top()[1] for b in self.bins if b.get_right()[0] > t.get_left()[0] - 0.1
                     and b.get_left()[0] < t.get_right()[0] + 0.1]
            t.set_y(max(t.get_y(), max(under) + 0.2 + t.height / 2))
            if t.get_bottom()[1] > br.get_top()[1] + 0.3:
                X = np.clip((L + R) / 2, t.get_left()[0] + 0.1, t.get_right()[0] - 0.1)
                g.add(Line([X, y, 0], [X, t.get_bottom()[1] - 0.08, 0], stroke_color=color, stroke_width=1.5))
            g.add(_knock(t))
        return _attach(self.extras, g, AnimationGroup(*[b.animate.set_fill(color) for b in sel], Create(br),
                                                      FadeIn(g[1:], shift=0.1 * UP), lag_ratio=0.2))

    def marker(self, x, label=None, color=C.text, size=FS.small, height=0.9):
        """Dashed vertical line at x up to `height` of the plot, label on top: h.marker(21, "p10 = 21 µs")."""
        X, B, T_ = self.x2s(x), self.dl.get_y(), self.dl.get_y() + height * (self.ur.get_y() - self.dl.get_y())
        ln = DashedLine([X, B, 0], [X, T_, 0], dash_length=0.08, stroke_width=2.5, color=color)
        g = VGroup(ln)
        if label:
            g.add(_knock(T(label, size, color).next_to(ln, UP, buff=0.12)))
        return _attach(self.extras, g, AnimationGroup(Create(ln), FadeIn(g[1:], shift=0.1 * DOWN), lag_ratio=0.4))

    def clear(self, run_time=0.8):
        """Remove markers/regions, restore the bin colour."""
        ex = VGroup(*self.extras.submobjects)
        return AnimationGroup(_detach(self.extras, ex.submobjects, FadeOut(ex)) if len(ex) else Wait(),
                              *[b.animate.set_fill(self.bin_color) for b in self.bins], run_time=run_time)


def histogram(edges, counts, log_x=True, **kw):
    """Pre-binned histogram -> Histogram (see there). edges: n+1 bin edges, counts: n values."""
    return Histogram(edges, counts, log_x, **kw)


# ---------------------------------------------------------------------------------- profile snapshots


class CurvePlot(VGroup):
    """Profile plot: x = labelled points (e.g. model sizes, months, steps), y = a value per point. values: one profile
    or a list of snapshots (axes fit all of them); morph(k) moves the profile to snapshot k (or to any array).
    change=True adds a lower panel with the change vs `ref` (default: snapshot 0) * chg_scale as bars.
    step=(edges, levels) overlays a dashed step function (e.g. a target / theoretical bound) on the same axes.
    Parts: .top (Plot), .low (Plot or None), .curve, .dots, .chg (bars), .chg_vals (Num), .step, .step_label,
    .caption, .ghosts.
        cp = curve_plot([1, 2, 3, 4], [v_before, v_after], ["1B", "7B", "70B", "400B"], change=True, caption="v1")
        self.play(cp.draw()); self.play(cp.morph(1, caption="v2", ghost=True), run_time=2.5)"""

    def __init__(self, x, rates, labels, ref=None, change=False, step=None, step_label=None, y_range=None,
                 color=C.text, caption=None, width=10.6, height=None, y_label=None, y_fmt=None,
                 change_label=None, chg_fmt=lambda v: fmt(v, 0, sign=True), chg_scale=1.0, step_color=C.dim):
        super().__init__()
        self.x, self.R = np.asarray(x, float), np.atleast_2d(np.asarray(rates, float))
        self.ref = self.R[0] if ref is None else np.asarray(ref, float)
        self.curve_color, self.cf, self.k = color, chg_fmt, chg_scale
        vals = [self.R.ravel()] + ([np.asarray(step[1], float)] if step else [])
        y_range = y_range or _auto_y(np.concatenate(vals), 3)
        yt = nice_ticks(*y_range, 3)
        yt = yt[(yt >= y_range[0] - 1e-9) & (yt <= y_range[1] + 1e-9)]
        nd = _nd(yt[1] - yt[0])
        h = height or (2.75 if change else 4.2)
        self.top = Plot((self.x[0], self.x[-1]), y_range, width, h, x_ticks=list(zip(self.x, labels)), y_ticks=list(yt),
                        y_fmt=y_fmt or (lambda v: fmt(v, nd)), y_label=y_label, x_pad=0.04, zero_line=False)
        self.curve = _polyline(self.top.c2p(self.x, self.R[0]), color, 4)
        self.dots = VGroup(*[Dot(p, radius=0.075, color=color) for p in self.top.c2p(self.x, self.R[0])])
        self.ghosts = VGroup()
        self.add(self.top, self.ghosts, self.curve, self.dots)
        self.step, self.step_label, self.step_xy, self.keys = VGroup(), VGroup(), np.zeros((0, 2)), []
        if step:
            e, lv = np.asarray(step[0], float), np.asarray(step[1], float)
            e = np.clip(e, self.x[0] - 0.3, self.x[-1] + 0.3)
            self.step_xy = np.array([p for j, v in enumerate(lv) for p in ((e[j], v), (e[j + 1], v))])
            P = self.top.c2p(*self.step_xy.T)
            self.step = DashedVMobject(VMobject(stroke_color=step_color, stroke_width=3).set_points_as_corners(P),
                                       num_dashes=90, dashed_ratio=0.6)
            if step_label:
                self.step_label = self._spot(_key(step_label, step_color, 0.6 * _length(P) / 90))
            self.add(self.step, self.step_label)
        self.low, self.chg, self.chg_vals = None, VGroup(), VGroup()
        if change:
            D = (self.R - self.ref) * self.k
            lo, hi = min(0, D.min()), max(0, D.max())
            yt = nice_ticks(lo, hi, 2)
            cr = (min(lo - 0.12 * (hi - lo), yt[0]), yt[-1] + 0.3 * (yt[1] - yt[0]))
            self.low = Plot((self.x[0], self.x[-1]), cr, width, 1.45, y_label=change_label, x_pad=0.04, zero_line=True,
                            y_ticks=list(yt), y_fmt=lambda v: fmt(v, 0))
            self.low.next_to(self.top, DOWN, buff=0.5)
            self.low.shift(RIGHT * (self.top.dl.get_x() - self.low.dl.get_x()))
            self._d = D[0]
            self.bw = 0.42 * width / len(self.x)
            self.chg = VGroup(*[self._bar(j, 0) for j in range(len(self.x))])
            self.chg_vals = VGroup(*[Num(chg_fmt(0), FS.small, C.text, ORIGIN, back=6) for _ in self.x])
            for j, m in enumerate(self.chg_vals):
                self._val(m, j, D[0, j])
            self.add(self.low, self.chg, self.chg_vals)
        self.caption = Num(caption, FS.small, C.text, RIGHT) if caption else VGroup()
        if caption:
            self.caption.place(self.top.ur.get_center() + np.array([0, 0.3, 0]))
        self.add(self.caption)
        self.move_to(CONTENT_CENTER)

    def _spot(self, m, pad=0.15):
        """Place legend key m next to an earlier key or into a corner of the top plot (lower right, upper left, lower
        left, upper right): the first spot clear of every snapshot curve, the step line and earlier keys."""
        l, b, r, t = self.top.box()
        lines = [self.top.c2p(self.x, y) for y in self.R] + ([self.top.c2p(*self.step_xy.T)] if len(self.step_xy) else [])
        pts = np.concatenate([_dense(p, 400) for p in lines])
        boxes = [(*k.get_corner(DL)[:2], *k.get_corner(UR)[:2]) for k in self.keys]
        spots = [m.copy().next_to(k, d, buff=0.1).align_to(k, LEFT) for k in self.keys for d in (DOWN, UP)]
        spots += [m.copy().move_to([r - pad - m.width / 2 if c[0] > 0 else l + pad + m.width / 2,
                                    b + pad + m.height / 2 if c[1] < 0 else t - pad - m.height / 2, 0])
                  for c in (DR, UL, DL, UR)]
        fits = [s for s in spots if s.get_left()[0] > l + 0.1 and s.get_right()[0] < r - 0.1
                and s.get_bottom()[1] > b + 0.1 and s.get_top()[1] < t - 0.05 and not _hits(s, pts, boxes)]
        m.move_to((fits or spots[-4:])[0])
        self.keys.append(m)
        return m

    def _bar(self, j, d):
        L = max(abs(d) * (self.low.y2s(1) - self.low.y2s(0)), 1e-3)
        return Rectangle(width=self.bw, height=L, stroke_width=0, fill_color=self.curve_color, fill_opacity=0.55).move_to(
            self.low.c2p(self.x[j], 0), aligned_edge=DOWN if d >= 0 else UP)

    def _val(self, m, j, d):
        p = self.low.c2p(self.x[j], d)
        m.place(p + (UP * 0.12 if d >= 0 else DOWN * (0.12 + 2 * _mid(FS.small))), ORIGIN)
        return m.set(self.cf(d)).set_opacity(float(np.clip(abs(d) * 2 - 0.5, 0, 1)))

    def draw(self, run_time=2.0):
        """Axes in, the curve draws left to right, dots pop."""
        return AnimationGroup(self.top.intro(), *([self.low.intro()] if self.low else []), FadeIn(self.caption),
                              Create(self.curve), LaggedStart(*[GrowFromCenter(d) for d in self.dots], lag_ratio=0.15),
                              lag_ratio=0.25, run_time=run_time)

    def morph(self, k, caption=None, ghost=False, run_time=2.0, ghost_label=None):
        """Curve (+ change bars) move to snapshot k (int) or to a rates array; ghost=True leaves a dashed copy behind,
        ghost_label="v1" adds a legend key for it in a free corner of the plot."""
        r = self.R[k] if isinstance(k, (int, np.integer)) else np.asarray(k, float)
        anims = []
        if ghost:
            g = DashedVMobject(self.curve.copy().set_stroke(C.dim, 2.5), num_dashes=80, dashed_ratio=0.55)
            if ghost_label:
                g = VGroup(g, self._spot(_key(ghost_label, C.dim, 0.55 * _length(self.curve.get_anchors()) / 80)))
            anims.append(_attach(self.ghosts, g, FadeIn(g, run_time=0.3 * run_time)))
        anims += [Transform(self.curve, _polyline(self.top.c2p(self.x, r), self.curve_color, 4)),
                  *[d.animate.move_to(p) for d, p in zip(self.dots, self.top.c2p(self.x, r))]]
        if self.low:
            d0 = self._d
            d1 = (r - self.ref) * self.k
            anims += [Transform(b, self._bar(j, d1[j])) for j, b in enumerate(self.chg)]
            anims += [UpdateFromAlphaFunc(m, lambda m, a, j=j: self._val(m, j, d0[j] + (d1[j] - d0[j]) * a))
                      for j, m in enumerate(self.chg_vals)]
            self._d = d1
        if caption:
            anims.append(_recaption(self.caption, caption))
        return AnimationGroup(*anims, run_time=run_time)

    def show_step(self, run_time=1.5):
        """Draw the step-function overlay and its label."""
        return AnimationGroup(Create(self.step), FadeIn(self.step_label), lag_ratio=0.6, run_time=run_time)


def curve_plot(x, values, labels, **kw):
    """Profile plot with snapshots -> CurvePlot (see there).
    d = pd.read_csv("snapshots.csv")         # columns: snapshot, x, label, value
    a, b = (d[d.snapshot == s] for s in ("before", "after"))
    cp = curve_plot(a.x, [a.value, b.value], a.label, change=True, y_fmt=lambda v: pct(v))"""
    return CurvePlot(x, values, labels, **kw)


# ---------------------------------------------------------------------------------------- time series


class TimeSeries(Plot):
    """Line over time with event lines (dashed, flag labels above the plot) and a cursor: the line is revealed up
    to the ValueTracker .t (data time), a dot rides on its tip, an optional readout shows the value.
    Parts: .line, .dot, .readout, .events[i] (VGroup(line, label)), .t. Methods: intro(), show_events(*idx),
    reveal(t_end, run_time) (linear time), draw(run_time) (whole line).
        ts = time_series(d.t_s, d.dbp_q3, t_ticks=[(-1800, "13:30"), (0, "14:00"), (1800, "14:30")],
                         events=[(0, "14:00 release"), (1800, "14:30 rollback")], y_label="latency, ms",
                         readout=lambda v: fmt(v, 1) + " ms")
        self.play(ts.intro()); self.play(ts.show_events(0)); self.play(ts.reveal(1800, run_time=6))"""

    def __init__(self, t, y, t_ticks=(), events=(), color=C.text, y_ticks=None, y_range=None, width=10.4, height=4.0,
                 y_label=None, x_label=None, zero_line=True, readout=None, max_points=1200, y_fmt=None, stroke=3.5):
        t, y = np.asarray(t, float), np.asarray(y, float)
        f = np.isfinite(y)
        t, y = t[f], y[f]
        k = max(1, len(t) // max_points)
        self.ts, self.ys = t[::k], y[::k]
        if self.ts[-1] != t[-1]:
            self.ts, self.ys = np.r_[self.ts, t[-1]], np.r_[self.ys, y[-1]]
        y_range = y_range or _auto_y(y)
        super().__init__((t[0], t[-1]), y_range, width, height, False, t_ticks, y_ticks, x_label, y_label, y_fmt,
                         zero_line=zero_line, x_pad=0.0)
        self.t = ValueTracker(t[0])
        self.line = VMobject(stroke_color=color, stroke_width=stroke)
        self.dot = Dot(self.c2p(t[0], y[0]), radius=0.08, color=color)
        self.readout = Num(readout(y[0]), FS.small, color, LEFT, back=6) if readout else VGroup()
        self.rf = readout
        self.events = VGroup()
        X = [self.x2s(te) for te, _ in events]
        tags = [T(lab, FS.small, C.dim) for _, lab in events]
        busy, row = [[(self.y_label.get_left()[0], self.y_label.get_right()[0])] if y_label else []], {}
        for i in sorted(range(len(X)), key=lambda i: -X[i]):     # right to left: a flag row sits above every event
            a, b = X[i] - 0.05, X[i] + 0.32 + tags[i].width       # line its label spans, so no line crosses a label
            r = max([row[j] + 1 for j in row if a < X[j] < b], default=0)
            while r < len(busy) and any(a < e and b > s for s, e in busy[r]):
                r += 1
            busy += [[] for _ in range(r + 1 - len(busy))]
            busy[r].append((a, b))
            row[i] = r
        for i, x in enumerate(X):
            y_tag = self.ur.get_y() + 0.4 + row[i] * 0.42
            ln = DashedLine([x, self.dl.get_y(), 0], [x, y_tag + 0.1, 0], dash_length=0.08, stroke_width=2, color=C.dim)
            self.events.add(VGroup(ln, _put(tags[i], [x + 0.14, y_tag, 0], LEFT)))
        self.add(self.events, self.line, self.dot, self.readout)
        self.move_to(CONTENT_CENTER)
        self.line.add_updater(lambda m: m.set_points_as_corners(self._path()))
        self.dot.add_updater(lambda m: m.move_to(self._tip()))
        if readout:
            self.readout.add_updater(lambda m: self._read(m))
        self.line.update()

    def _read(self, m):
        """Readout right of the cursor dot while it fits in the frame; else left of it, above the line drawn there."""
        m.set(self.rf(np.interp(self.t.get_value(), self.ts, self.ys)))
        p, w = self._tip(), m.text.width
        if p[0] + 0.18 + w < FW / 2 - MARGIN:
            return m.place(p + np.array([0.18, 0.2, 0]), LEFT)
        q = self._path()
        return m.place([p[0] - 0.18, max(p[1], q[q[:, 0] > p[0] - w - 0.3, 1].max()) + 0.2, 0], RIGHT)

    def _path(self):
        v = np.clip(self.t.get_value(), self.ts[0], self.ts[-1])
        k = np.searchsorted(self.ts, v, side="right")
        return self.c2p(np.r_[self.ts[:k], v], np.r_[self.ys[:k], np.interp(v, self.ts, self.ys)])

    def _tip(self):
        v = np.clip(self.t.get_value(), self.ts[0], self.ts[-1])
        return self.c2p(v, np.interp(v, self.ts, self.ys))

    def intro(self, run_time=1.2):
        """Axes + the cursor dot at the start (events stay hidden until show_events)."""
        return AnimationGroup(super().intro(run_time), FadeIn(VGroup(self.line, self.dot, self.readout)), lag_ratio=0.5)

    def show_events(self, *idx, run_time=1.0):
        idx = idx or range(len(self.events))
        return LaggedStart(*[AnimationGroup(Create(self.events[i][0]), FadeIn(self.events[i][1], shift=0.1 * DOWN))
                             for i in idx], lag_ratio=0.4, run_time=run_time)

    def reveal(self, t_end, run_time=3.0, rate_func=linear):
        """Cursor runs to data time t_end (linear time by default, so it can be synced with a clock)."""
        return self.t.animate(run_time=run_time, rate_func=rate_func).set_value(t_end)

    def draw(self, run_time=3.0, rate_func=smooth):
        return self.reveal(self.ts[-1], run_time, rate_func)


def time_series(t, y, t_ticks=(), events=(), **kw):
    """Line over time with event lines and a moving cursor -> TimeSeries (see there)."""
    return TimeSeries(t, y, t_ticks, events, **kw)


# ------------------------------------------------------------------------------------- counter & clock


class Counter(VGroup):
    """Number counting up from `start` to `value`, with static prefix/suffix on the same baseline (final layout
    centred). Driven by .tracker (ValueTracker; pass tracker= to share one, e.g. a clock with a raster).
    Methods: count(to=None, run_time, rate_func) (number changes; fades in if not shown yet).
        c = counter(218516, suffix="tests per day"); self.play(c.count(run_time=2.5))
        c = counter(-840e3, fmt=kusd, color=C.loss)"""

    def __init__(self, value, fmt=fmt, prefix="", suffix="", start=0.0, size=FS.huge, color=C.text, font=SERIF,
                 unit_size=None, unit_color=None, tracker=None):
        super().__init__()
        self.value, self.f, self.shown = value, fmt, False
        self.tracker = ValueTracker(start) if tracker is None else tracker     # a ValueTracker is falsy (no submobjects)
        us, uc = unit_size or size, unit_color or color
        self.buff = T("0 0", size, font=font).width - T("00", size, font=font).width
        self.prefix = T(prefix, us, uc, font=font) if prefix else VGroup()
        self.suffix = T(suffix, us, uc, font=font) if suffix else VGroup()
        self.num = Num(fmt(value), size, color, LEFT, font)
        w = self.num.text.width
        if prefix:
            self.prefix.shift(-self.prefix.get_left() * RIGHT - baseline(self.prefix) * UP)
            self.num.place([self.prefix.get_right()[0] + self.buff, 0, 0])
        if suffix:
            self.suffix.shift((self.num.pin.get_x() + w + self.buff - self.suffix.get_left()[0]) * RIGHT
                              - baseline(self.suffix) * UP)
        self.add(self.prefix, self.num, self.suffix)
        self.move_to(CONTENT_CENTER)
        self.num.set(fmt(self.tracker.get_value()))
        self.num.add_updater(lambda m: m.set(self.f(self.tracker.get_value())))
        if suffix:
            self.suffix.add_updater(lambda m: m.shift(RIGHT * (self.num.text.get_right()[0] + self.buff * self.num.k()
                                                               - m.get_left()[0])))
        self.suffix.update()

    def count(self, to=None, run_time=2.0, rate_func=rate_functions.ease_out_cubic):
        """Animate the tracker to `to` (default: the constructor value); the counter fades in on first use."""
        to = self.value if to is None else to
        v0, fade, self.shown = [None], not self.shown, True

        def upd(m, a):
            v0[0] = self.tracker.get_value() if v0[0] is None else v0[0]
            self.tracker.set_value(v0[0] + (to - v0[0]) * a)
            m.update()
            if fade:
                m.set_opacity(min(1, 4 * a))
        return UpdateFromAlphaFunc(self, upd, run_time=run_time, rate_func=rate_func)


def counter(value, fmt=fmt, prefix="", suffix="", **kw):
    """Counting number -> Counter (see there)."""
    return Counter(value, fmt, prefix, suffix, **kw)


def clock(t0="14:00:00.000", tz="ET", date=None, tracker=None, size=FS.body, color=C.text, ms=True):
    """Digital clock 'dd.mm.yyyy · 14:00:00.000 ET' (JetBrains Mono, no jitter) = t0 + tracker seconds -> Counter.
    Run it with ck.count(1.0, run_time=10, rate_func=linear) or share a tracker: clock(tracker=raster.t).
        ck = clock("13:59:59.500", date="03.03.2031").to_corner(UR); self.play(FadeIn(ck), FadeIn(slowmo(100)))"""
    h, m, s = t0.split(":")
    base = int(h) * 3600 + int(m) * 60 + float(s)

    def f(v):
        x = int(round((base + v) * 1000))
        hh, x = divmod(x, 3_600_000)
        mm, x = divmod(x, 60_000)
        ss, mss = divmod(x, 1000)
        return f"{hh:02d}:{mm:02d}:{ss:02d}" + (f".{mss:03d}" if ms else "")
    return Counter(0.0, f, f"{date} ·" if date else "", tz, start=0.0, size=size, color=color, font=MONO,
                   unit_color=C.dim, tracker=tracker)


def slowmo(factor=100, size=FS.small, color=C.dim):
    """Badge 'slow motion ×100' with a stopwatch icon (put it under the clock)."""
    t = T(f"{L['slowmo']} ×{fmt(factor, 1 if factor % 1 else 0)}", size, color)
    g = VGroup(icon("timer", t.height * 1.35, color), t).arrange(RIGHT, buff=0.14)
    h = g.height + 0.22
    r = RoundedRectangle(width=g.width + 0.4, height=h, corner_radius=h / 2, stroke_color=C.faint, stroke_width=1.5,
                         fill_color=C.panel, fill_opacity=1)
    return VGroup(r, g.move_to(r))


# ---------------------------------------------------------------------------------------------- raster


class Raster(Plot):
    """Event 'rain': one row per entity, each event a dot (area ~ size; colors[0] = buy/True, colors[1] = sell/False)
    that pops in when the cursor (ValueTracker .t, data seconds) passes its time.
    order: row keys top to bottom (None = spacer); labels: display names (default = keys).
    Parts: .dots (time-sorted), .rows (labels), .guides, .cursor, .t. Methods: intro(), reveal(t_end, run_time).
        d = pd.read_csv("events.csv")            # columns: t_s, worker, size, ok
        r = raster(d.t_s, d.worker, d["size"], d.ok, order=["w1", "w2", None, "db"],
                   labels=["worker 1", "worker 2", None, "database"], t_range=(-0.5, 3), t_ticks=[(0, "0"), (1, dur(1))])
        ck = clock("13:59:59.500", tracker=r.t); self.play(r.intro()); self.play(r.reveal(3, run_time=30))"""

    def __init__(self, t, rows, sizes, buy, order, labels=None, t_range=None, t_ticks=(), width=10.4, row_h=0.36,
                 r_min=0.035, r_max=0.15, pop=None, x_label=None, size_ref=None, opacity=0.8,
                 colors=(C.gain, C.loss)):
        t, rows, sz, buy = (np.asarray(a) for a in (t, rows, sizes, buy))
        t_range = t_range or (t.min(), t.max())
        idx = {k: j for j, k in enumerate(order) if k is not None}
        keep = np.array([k in idx for k in rows]) & (t >= t_range[0]) & (t <= t_range[1])
        t, rows, sz, buy = t[keep], rows[keep], sz[keep].astype(float), buy[keep].astype(bool)
        o = np.argsort(t, kind="stable")
        t, rows, sz, buy = t[o], rows[o], sz[o], buy[o]
        n = len(order)
        super().__init__(t_range, (-0.3, n + 0.1), width, row_h * (n + 0.4), False, t_ticks, [], x_label, None,
                         grid=False, y_axis=False, zero_line=False, x_pad=0)
        yc = {k: n - j - 0.5 for k, j in idx.items()}
        L, R = self.dl.get_x(), self.ur.get_x()
        self.guides = VGroup(*[Line([L, self.y2s(yc[k]), 0], [R, self.y2s(yc[k]), 0], color=C.grid, stroke_width=1.2)
                               for k in idx])
        labels = labels or order
        self.rows = VGroup(*[_put(T(lab, FS.small, C.dim), [L - 0.22, self.y2s(n - j - 0.5), 0], RIGHT)
                             for j, lab in enumerate(labels) if lab is not None])
        ref = size_ref or sz.max()
        self.rad = r_min + (r_max - r_min) * np.sqrt(np.clip(sz / ref, 0, 1))
        self.tt, self.op = t, opacity
        self.dots = VGroup(*[Circle(radius=r, stroke_color=C.bg, stroke_width=1.2, fill_color=colors[0] if b else colors[1],
                                    fill_opacity=0, stroke_opacity=0).move_to(self.c2p(x, yc[k]))
                             for x, k, r, b in zip(t, rows, self.rad, buy)])
        self.a = np.zeros(len(t))                         # current appearance state 0..1 per dot
        self.sc = np.ones(len(t))                         # current scale per dot
        self.pop = pop or 0.012 * (t_range[1] - t_range[0])
        self.t = ValueTracker(t_range[0])
        top = self.ur.get_y()
        self.cursor = Line([0, self.dl.get_y(), 0], [0, top + 0.1, 0], stroke_color=C.text, stroke_width=2,
                           stroke_opacity=0.55)
        self.add(self.guides, self.rows, self.dots, self.cursor)
        self.move_to(CONTENT_CENTER)
        self.cursor.add_updater(lambda m: m.set_x(self.x2s(self.t.get_value())))
        self.dots.add_updater(lambda m: self._update_dots())
        self.cursor.update()

    def _update_dots(self):
        a = np.clip((self.t.get_value() - self.tt) / self.pop, 0, 1)
        for j in np.nonzero(np.abs(a - self.a) > 1e-4)[0]:
            d, s = self.dots[j], 0.35 + 0.65 * rate_functions.ease_out_back(a[j])
            d.scale(s / self.sc[j])
            d.set_fill(opacity=self.op * min(1, 2 * a[j])).set_stroke(opacity=min(1, 2 * a[j]))
            self.sc[j], self.a[j] = s, a[j]

    def intro(self, run_time=1.2):
        return AnimationGroup(Plot.intro(self, run_time), FadeIn(self.guides), FadeIn(self.rows), FadeIn(self.cursor),
                              FadeIn(self.dots), lag_ratio=0.1)

    def reveal(self, t_end, run_time=3.0, rate_func=linear):
        """Cursor (and every clock sharing .t) runs to data time t_end; dots pop as it passes."""
        return self.t.animate(run_time=run_time, rate_func=rate_func).set_value(t_end)


def raster(t, rows, sizes, buy, order, **kw):
    """Event raster -> Raster (see there). t in seconds, rows = row key per event, buy = bool per event (colour)."""
    return Raster(t, rows, sizes, buy, order, **kw)

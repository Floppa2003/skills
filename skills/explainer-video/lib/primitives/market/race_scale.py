"""Latency race on one ms axis (e.g. orders arriving at exchange B after a move on exchange A): marks, bands,
histograms, a value curve, a slow-motion cursor dropping event pips.

    from primitives.market.race_scale import RaceScale, rebin
    rs = RaceScale(y=-1.6, height=1.6, x_range=(25, 60), title="ms after the move on A")
    self.play(rs.intro())
    self.play(rs.mark("mw", 40, "microwave route", kind="hidden", side="left")); self.play(rs.mark("tr", 50, "a fibre trader", kind="us"))
    self.play(rs.hist(*rebin(lo, lots, 1.0), label="aggressive orders"))              # grows left -> right
    self.play(rs.band("w2", 47, 54, "fibre wave")); self.play(rs.untag("mw"))
    self.play(rs.run(40, ms_per_s=20))                                                # cursor, slow motion x50 (rs.factor)
    self.play(rs.run(42, ms_per_s=4 / 3, events=[dict(lo=40, ms=42, label="microwave wave", kind="hidden")]))

y = the axis line; height = the plot area above it (bands, histograms, the curve). Texts (FS.label) find their own
place: lanes above the plot area (0.14 over it, 0.44 per lane, <= 5 lanes, never above top= scene y, never outside
|x| <= 6.55; lane-mates keep 0.4 sideways, one baseline per lane); curve numbers next to their points. No free place
-> ValueError (never a silent overprint: untag() / clear() something, a shorter text, side=). Under the axis: numbers
at the multiples of `tick` + title right-aligned under them (tick=None / title="": none).
Kinds = colour + line style, never colour alone (KINDS; kinds={name: (colour, dashed, width)} adds / overrides):
"us" white (the trader the story follows; C.bg halo over fills), "us_dashed", "hidden" purple dashed, "accent" / "accent_dashed" orange, "other"
grey, "late" grey (bands: faint + hatch), "thin" thin grey (a physical bound), "other_dashed", "window" thin dim
bracket (spans). Pips: a dot for solid kinds, a ring for dashed ones.
Steps (return animations; nothing is visible before they play; keys are one namespace over all parts):
  intro()  mark(key, ms, label="", kind, side)  band(key, lo, hi, label="", kind)
  hist(lo, values, key="all", color, vmax, style="bars"|"outline", label, at)   bracket(a, b, label)
  run(to_ms, ms_per_s=10, events=[dict(ms=, label=, kind=, lo=, key=, side=, back=)])   the cursor + readout moves
      linearly (run_time = span / ms_per_s, .factor = 1000 / ms_per_s); a pip lands when the cursor reaches it, a span
      (lo=) grows with the cursor (and goes on in the next run)
  pip(ms, label, kind, lo)  span(lo, hi, label, kind, back=False)  span_to(key, hi, label)  rewind()
  curve(xs, ys, label, at)  curve_text(x, text)  curve_bracket(x0, x1, text)   value curve (curve_color dashed + rings)
  highlight(*keys)  fade(*keys, factor)  reset()  untag(*keys)  clear(*keys) ("cursor", "curve" too)
Parts: .bands[k] .marks[k] .hists[k] .events[k] .value: each VGroup(graphics, VGroup(texts)); .axis .cursor .t .factor.
x2s(ms) -> scene x. RouteMap coupling: route_map.pulse(..., race=rs, events={route: dict(label=, kind=)}) drops a pip
when the pulse reaches its last node. rebin(lo, values, width) -> (left edges, sums).
GOTCHAS: texts are wide (~1 ms a letter on a 0-60 axis 11.6 wide): 2-3 labels per lane, untag() what the narration
left behind; an event under a standing label needs that label untagged first (or side=). Render with
--disable_caching when you grab frames by time.

Source: an explainer film's race scale, FROZEN v1 (2026-10-18); presets (waves, marks) and colours made arguments
2026-11-11.
"""
from primitives.core.look import *

__all__ = ["RaceScale", "rebin"]

KINDS = {"us": (C.text, False, 3.0), "us_dashed": (C.text, True, DASH_W), "hidden": (C.purple, True, DASH_W),
         "accent": (C.orange, False, 3.0), "accent_dashed": (C.orange, True, DASH_W), "other": (C.grey, False, 3.0),
         "late": (C.grey, False, 3.0), "thin": (C.grey, False, 2.0), "other_dashed": (C.grey, True, DASH_W),
         "window": (C.dim, False, 2.0)}                # kind: (colour, dashed, line width); RaceScale(kinds=) adds more
FILL = {"late": 0.10}                           # solid band fill per kind (default 0.28); "late" also gets a hatch
LANE, LANES, BASE, TEXT_DIM = 0.44, 5, 0.14, 0.12   # label lanes: step, count, gap over the plot area; dimmed texts
PIP, SPAN_H, EDGE, GAP = 0.17, 0.2, 6.55, 0.4   # pip diameter, span bar height, frame margin, text gap sideways


class RaceScale(VGroup):
    """The ms scale. Steps return animations (nothing shows up before they play); parts appear in the dicts when
    their step is BUILT, each as VGroup(graphics, VGroup(texts)): .bands[k], .marks[k] (also brackets), .hists[k],
    .events[k] (pips / spans), .value (the curve, key "curve"); .axis, .cursor. Keys are one namespace over all
    parts. .t = ValueTracker of the cursor (data ms, for a clock badge); .factor = slow-motion factor of the last
    run (1000 / ms_per_s). .x2s(ms) -> scene x."""

    def __init__(self, x=0.0, y=-1.2, width=11.6, height=1.2, x_range=(0, 60), tick=10, title="", top=CONTENT_TOP,
                 kinds=None, curve_color=C.purple):
        super().__init__()
        self.kinds, self.cc = {**KINDS, **(kinds or {})}, curve_color
        self.F, self.W, self.H, (self.lo, self.hi) = Frame([x, y, 0]), width, height, x_range
        self.tick, self.title, self.top, self._nh = tick, title, top, T("0", FS.label).height
        self.bands, self.marks, self.hists, self.events = {}, {}, {}, {}
        self.value = self.axis = self.cursor = None
        self._nums = []                                     # tick numbers (the cursor readout hides the ones it nears)
        self.t, self.factor, self._tp = ValueTracker(float(self.lo)), 1.0, float(self.lo)
        self._labels, self._lines, self._shapes, self._specs, self._spans, self._pending = {}, {}, {}, {}, {}, []
        self.back_g, self.hist_g, self.front_g, self.ev_g, self.cursor_g, self.fx_g = (VGroup() for _ in range(6))
        self.add(self.F.o, self.F.u, self.back_g, self.hist_g, self.front_g, self.ev_g, self.cursor_g, self.fx_g)

    # ------------------------------------------------------------------------------------------- steps
    def intro(self, run_time=1.0):
        """Axis, ticks at the multiples of `tick` with numbers (tick=None: neither) and the title right-aligned under
        them (title=None: none)."""
        ax = Line(self._p(self.lo, 0), self._p(self.hi, 0)).set_stroke(C.dim, 2)
        vals = np.arange(np.ceil(self.lo / self.tick) * self.tick, self.hi + 1e-9, self.tick) if self.tick else []
        self._nums = [T(fmt(v), FS.label, C.dim).move_to(self._p(v, -0.18 - self._nh / 2)) for v in vals]
        rest = VGroup(*[Line(self._p(v, 0), self._p(v, -0.09)).set_stroke(C.dim, 2) for v in vals], *self._nums)
        if self.title:
            t = T(self.title, FS.label, C.dim)
            y = -0.18 - (self._nh + 0.2 if self.tick else 0.0)
            rest.add(t.move_to(self._q(self.W / 2 - t.width / 2, y - t.height / 2)))
        self.axis = VGroup(ax, rest)
        return step(self, into(self.front_g, AnimationGroup(Create(ax), FadeIn(rest), lag_ratio=0.3), self.axis),
                    run_time=run_time)

    def mark(self, key, ms, label="", kind="other", side="centre", run_time=0.8):
        """Vertical mark at `ms` from the axis up to its label in a free lane: mark("tr", 50, "a fibre trader", kind="us").
        label="" = a bare line up to the plot top; side="left" | "right" (a flag hanging off the line) | "centre" =
        preferred label side, the others are tried next."""
        line, lab = self._flag(key, ms, label, kind, side, 0.0, self.kinds[kind][2], bare=True)
        self.marks[key], self._specs[key] = VGroup(VGroup(line), lab), dict(ms=ms, kind=kind)
        return step(self, into(self.front_g, Succession(GrowFromEdge(line, DOWN), FadeIn(lab, shift=0.06 * DOWN)),
                               self.marks[key]), run_time=run_time)

    def band(self, key, lo, hi, label="", kind="other", run_time=0.8):
        """Band lo..hi over the plot area (behind histograms and marks), its label centred over it (a lane up if
        taken). Dashed kinds ("hidden"): dashed outline + faint fill; solid kinds: fill 0.28 ("late": 0.10 + a fine
        diagonal hatch). label="" = none."""
        w = (hi - lo) * self._k()
        col, dash, _ = self.kinds[kind]
        if dash:
            body = dashed_box(w, self.H, col, fill=FILL_BT)
        else:
            body = VGroup(Rectangle(width=w, height=self.H).set_stroke(width=0).set_fill(col, FILL.get(kind, 0.28)))
            if kind == "late":
                body.add(hatch(w, self.H, col))
        body.move_to(self._p((lo + hi) / 2, self.H / 2))
        lab = self._label(key, label, self._x((lo + hi) / 2), "fixed")
        self.bands[key] = VGroup(body, lab)
        return step(self, into(self.back_g, AnimationGroup(FadeIn(body), FadeIn(lab)), self.bands[key]),
                    run_time=run_time)

    def hist(self, lo, values, key="all", color=C.grey, vmax=None, style="bars", label="", at=None, run_time=1.5):
        """Histogram over the plot area. lo = left bin edges (ms, equal width; bins outside the axis are dropped),
        values (<= 0 not drawn). style="bars" (filled, grow left -> right) | "outline" (white step line: one trader's
        own orders, key="ours", color=C.text). vmax maps to 0.92 of the plot height (default: the largest shown value; give each
        histogram its own). label= in a free lane over the peak (at= ms: over that time instead, to keep the peak
        free for a mark)."""
        lo, values = np.asarray(lo, float), np.asarray(values, float)
        wb = lo[1] - lo[0]
        ok = (lo >= self.lo - 1e-9) & (lo + wb <= self.hi + 1e-9)
        lo, hs = lo[ok], np.clip(values[ok] / (vmax or values[ok].max()), 0, 1) * 0.92 * self.H
        if style == "bars":
            g = VGroup(*[Rectangle(width=0.82 * wb * self._k(), height=h).set_stroke(width=0).set_fill(color, 0.8)
                         .move_to(self._p(l + wb / 2, h / 2)) for l, h in zip(lo, hs) if h > 0.01])
            anim = LaggedStart(*[GrowFromEdge(b, DOWN) for b in g], lag_ratio=0.03)
        else:
            pts = [self._p(lo[0], 0)] + [self._p(l + d, h) for l, h in zip(lo, hs) for d in (0, wb)]
            g = VMobject().set_points_as_corners(pts + [self._p(lo[-1] + wb, 0)]).set_stroke(color, 2.5)
            anim = Create(g)
        lab = self._label(key, label, self._x(lo[np.argmax(hs)] + wb / 2 if at is None else at))
        self.hists[key] = VGroup(VGroup(g), lab)
        return step(self, into(self.hist_g, AnimationGroup(anim, FadeIn(lab), lag_ratio=0.6), self.hists[key]),
                    run_time=run_time)

    def bracket(self, a, b, label="", key="bracket", run_time=0.8):
        """Thin bracket a..b ms (C.dim) in the first free lane above the plot area, its label over it (label="":
        none). e.g. bracket(50, 56, "+6 ms exposed"). Lives in .marks[key]."""
        self.marks[key] = self._bracket(a, b, label, self.H + BASE - 0.1, key)
        return step(self, into(self.front_g, FadeIn(self.marks[key]), self.marks[key]), run_time=run_time)

    def pip(self, ms, label="", kind="us", lo=None, key=None, side="centre", back=False, run_time=0.6):
        """One event without the cursor: a marker drops onto the axis at ms (with lo=: a span lo..ms grows), its label
        in a free lane with a thin leader. key= names it for span_to() / highlight() / clear() (default
        "<kind>@<ms>")."""
        ev = dict(ms=ms, label=label, kind=kind, lo=lo, key=key, side=side, back=back)
        t0, t1 = (ms - 1.0, ms) if lo is None else (lo, ms)
        mobs, drive, done = self._driver([ev], fade=1.0 if lo is None else 0.4 * (ms - lo))
        anim = UpdateFromAlphaFunc(VGroup(*mobs), lambda m, a: drive(t0 + a * (t1 - t0)), run_time=run_time)
        return step(self, transient(self.fx_g, anim, *mobs, then=done))

    def span(self, lo, hi, label="", kind="hidden", key="span", side="centre", back=False, run_time=0.8):
        """A bar lo..hi on the axis (SPAN_H tall; over another span it goes one track up), grows lo -> hi (back=True:
        hi -> lo, a look-back). kind "window" = a thin dim bracket: span(12, 42, "no move for 30 ms",
        kind="window", back=True)."""
        return self.pip(hi, label, kind, lo=lo, key=key, side=side, back=back, run_time=run_time)

    def span_to(self, key, hi, label=None, run_time=0.8):
        """The end of span `key` (grown lo -> hi) moves to hi (a pause 42 -> 62 cut short at 50); label= swaps its label
        (leader and label re-placed)."""
        sp, mob = self._specs[key], self.events[key]
        h0, lo = sp["ms"], sp["lo"]
        self._forget(key)
        sp.update(ms=hi, label=sp["label"] if label is None else label)
        self._track(key, lo, hi, self._spans[key][2])
        line, lab = self._flag(key, self._anchor(key, lo, hi), sp["label"], sp["kind"], sp["side"], sp["y0"], 1.5)
        return step(self, UpdateFromAlphaFunc(mob[0][0], lambda m, a: sp["grow"](h0 + a * (hi - h0))),
                    out(mob[0], *mob[0][1:]), out(mob[1], *mob[1]), into(mob[0], FadeIn(line), line),
                    into(mob[1], FadeIn(lab), *lab), run_time=run_time)

    def run(self, to_ms, ms_per_s=10.0, events=None):
        """The cursor (thin white line + readout «42.0 ms» over the tick numbers) moves LINEARLY from where the last
        run left it to to_ms: run_time = |to_ms - t| / ms_per_s; .factor = 1000 / ms_per_s (x50 at 20, x750 at 4/3).
        events (dicts: ms=, label=, kind=, lo=, key=, side=, back=): a pip lands on the axis exactly when the cursor
        reaches it; a span grows with the cursor (and goes on growing in the next run if this one stops inside it)."""
        t0, self._tp, self.factor = self._tp, to_ms, 1000 / ms_per_s
        mobs, drive, done = self._driver(events or [], cursor=True, ms_per_s=ms_per_s, until=to_ms)
        anim = UpdateFromAlphaFunc(VGroup(*mobs), lambda m, a: drive(t0 + a * (to_ms - t0)), rate_func=linear,
                                   run_time=max(abs(to_ms - t0) / ms_per_s, 0.1))
        return step(self, transient(self.fx_g, anim, *mobs, then=done))

    def rewind(self, run_time=0.8):
        """The cursor goes back to the axis start; all pips / spans fade out (axis, bands, marks, curve stay)."""
        keys, t0 = list(self.events), self._tp
        gone = [self.events.pop(k) for k in keys]
        for k in keys:
            self._forget(k)
        self._pending, self._tp, self._spans = [], float(self.lo), {}
        anims = [out(self.ev_g, *gone)] if gone else []
        if self.cursor is not None:
            anims.append(UpdateFromAlphaFunc(self.cursor, lambda m, a: self._move_cursor(t0 + a * (self.lo - t0))))
        return step(self, *anims, run_time=run_time)

    def curve(self, xs, ys, y_range=None, label="", at=None, run_time=1.5):
        """Value curve over the plot area on its own vertical scale (default min(ys, 0)..max(ys)): purple dashed line +
        ring dots (a hypothetical, upper-bound estimate); with negative values a thin zero line marked «0» at the
        left. label= in a free lane over at= ms (default: 3/4 into the curve, where it is low). Then curve_text(x, text)
        one point at a time and curve_bracket(x0, x1, text).
        Clear the histograms first (one plot area)."""
        neg = min(ys) < 0
        y0, y1 = y_range or (min(min(ys), 0.0), max(ys))
        b = 0.12 + (self._nh + 0.2 if neg else 0.0)             # room for a negative number under its point
        cy = lambda v: b + (v - y0) / (y1 - y0) * (self.H - b - 0.12)
        self._cpts = {float(x): (self._x(x), cy(v), v) for x, v in zip(xs, ys)}
        pts = list(self._cpts.values())
        line = dashed(VMobject().set_points_as_corners([self._q(px, py) for px, py, _ in pts]), self.cc, DASH_W)
        dots = VGroup(*[Circle(0.065).set_stroke(self.cc, 2.5).set_fill(C.bg, 1).move_to(self._q(px, py))
                        for px, py, _ in pts])
        zero, ztext = VGroup(), VGroup()
        if neg:
            zero.add(Line(self._q(-self.W / 2, cy(0)), self._q(self.W / 2, cy(0))).set_stroke(C.faint, 1.5))
            ztext = T("0", FS.label, C.dim)
            zb = (-self.W / 2 - 0.12 - ztext.width, -self.W / 2 - 0.12, cy(0) - self._nh / 2, cy(0) + self._nh / 2)
            self._labels.setdefault("curve", []).append(zb)
            ztext.move_to(self._q(zb[0] + ztext.width / 2, cy(0)))
        for (ax_, ay, _), (bx, by, _) in zip(pts[:-1], pts[1:]):        # the line is an obstacle for texts
            for f in np.linspace(0, 1, max(2, int(np.hypot(bx - ax_, by - ay) / 0.08) + 1)):
                px, py = ax_ + f * (bx - ax_), ay + f * (by - ay)
                self._lines.setdefault("curve", []).append((px - 0.04, px + 0.04, py - 0.04, py + 0.04))
        lab = self._label("curve", label, self._x(xs[0] + 0.75 * (xs[-1] - xs[0]) if at is None else at))
        self.value = VGroup(VGroup(zero, line, dots), VGroup(ztext, lab))
        return step(self, into(self.front_g, AnimationGroup(FadeIn(VGroup(zero, ztext)), Create(line), LaggedStart(
            *[FadeIn(d, scale=0.5) for d in dots], lag_ratio=0.1), FadeIn(lab), lag_ratio=0.3), self.value),
                    run_time=run_time)

    def curve_text(self, x, text, run_time=0.5):
        """Number at the curve point nearest to x: just over the curve there (under it for a negative value), centred
        on the point, else left / right of it, else one or two steps further out; never on another text or a line."""
        px, py, v = self._cpts[min(self._cpts, key=lambda k: abs(k - x))]
        lab = approx_text(text, FS.label, C.text)
        w, h = lab.width, lab.height
        cx, cy = np.array([p[:2] for p in self._cpts.values()]).T
        env = lambda a, b: np.interp(np.linspace(a - 0.15, b + 0.15, 24), cx, cy)     # the curve under a box
        for k, dx in [(k, dx) for k in range(3) for dx in (-w / 2, -0.12 - w, 0.12)]:
            x0 = px + dx
            y0 = env(x0, x0 + w).max() + 0.12 + 0.28 * k if v >= 0 else env(x0, x0 + w).min() - 0.12 - h - 0.28 * k
            if y0 > 0.05 and self._ok((x0, x0 + w, y0, y0 + h)):
                break
        else:
            raise ValueError(f"RaceScale: no free place for {text!r} at the curve point {x} ms: blocked by "
                             f"{', '.join(sorted(set(self._why((px - w / 2, px + w / 2, py + 0.12, py + 0.12 + h)))))}")
        self._labels.setdefault("curve", []).append((x0, x0 + w, y0, y0 + h))
        lab.move_to(self._q(x0 + w / 2, y0 + h / 2))
        return step(self, into(self.value[1], FadeIn(lab, shift=0.05 * UP), lab), run_time=run_time)

    def curve_bracket(self, x0, x1, text, run_time=0.8):
        """Bracket over the curve between x0 and x1 ms with its text (e.g. 40 -> 50 «≈ −80%»)."""
        top = max(py for x, (_, py, _) in self._cpts.items() if x0 - 1e-6 <= x <= x1 + 1e-6)
        br = self._bracket(x0, x1, text, top + 0.12, "curve")
        return step(self, into(self.value[1], FadeIn(br), br), run_time=run_time)

    def highlight(self, *keys, factor=0.25, run_time=0.8):
        """Everything dims except `keys` (band / mark / bracket / hist / event keys, "curve"): graphics to `factor`,
        texts to <= TEXT_DIM; `keys` go back to full opacity."""
        return step(self, *self._dim(lambda k: 1.0 if k in keys else factor), run_time=run_time)

    def fade(self, *keys, factor=0.25, run_time=0.8):
        """Only `keys` dim (graphics to `factor`, texts to <= TEXT_DIM), e.g. fade("all", factor=0.3).
        Numeric args = manim's own Mobject.fade(darkness, family): FadeIn / FadeOut of this or of a group with it."""
        if keys and not isinstance(keys[0], str):
            return super().fade(*keys)
        return step(self, *self._dim(lambda k: factor if k in keys else None), run_time=run_time)

    def reset(self, run_time=0.8):
        """Undo highlight() / fade()."""
        return step(self, *self._dim(lambda k: 1.0), run_time=run_time)

    def untag(self, *keys, run_time=0.5):
        """Texts of `keys` (mark / band / hist / event keys) fade out and free their space; the graphics stay (an
        event's leader goes with its text, a mark's line shrinks to the plot top)."""
        parts, anims = dict(self._parts()), []
        for k in keys:
            m = parts[k]
            anims.append(out(m[1], *m[1]))
            self._labels.pop(k, None)
            if k in self.events:
                self._lines.pop(k, None)
                anims.append(out(m[0], *m[0][1:]))
            elif k in self.marks and k in self._specs:
                self._lines.pop(k, None)
                sp = self._specs[k]
                bare, _ = self._flag(k, sp["ms"], "", sp["kind"], "centre", 0.0, self.kinds[sp["kind"]][2], bare=True)
                anims.append(Transform(m[0][0], bare))
        return step(self, *anims, run_time=run_time)

    def clear(self, *keys, run_time=0.6):
        """Parts `keys` fade out and leave the scale; their text space is freed (e.g. clear("all", "ours") before
        the curve; "cursor": the cursor, the next run starts from the axis start)."""
        anims = []
        if "cursor" in keys and self.cursor is not None:
            anims += [out(self.cursor_g, self.cursor), *[n.animate.set_opacity(1) for n in self._nums]]
            self.cursor, self._tp, self._pending = None, float(self.lo), []
        homes = ((self.bands, self.back_g), (self.hists, self.hist_g), (self.marks, self.front_g),
                 (self.events, self.ev_g), ({"curve": self.value} if self.value is not None else {}, self.front_g))
        for k in keys:
            anims += [out(g, d.pop(k)) for d, g in homes if k in d]
            self._forget(k)
            self._spans.pop(k, None)
        self.value = None if "curve" in keys else self.value
        return step(self, *anims, run_time=run_time)

    def x2s(self, ms):
        """Scene x of a time on the axis."""
        return self._p(ms, 0)[0]

    # ------------------------------------------------------------------------------------------ pieces
    def _k(self):
        return self.W / (self.hi - self.lo)

    def _x(self, ms):
        return -self.W / 2 + (ms - self.lo) * self._k()

    def _q(self, lx, ly):
        return self.F.p(lx, ly)

    def _p(self, ms, h):
        return self._q(self._x(ms), h)

    def _ok(self, box, line=None, shape=False):
        """box (local x0, x1, y0, y1) fits the frame (|x| <= EDGE, y <= .top) and keeps clear of texts (GAP sideways:
        neighbours on one baseline must not read as one phrase) and lines; shape=True: a bracket (closer to texts,
        clear of other brackets, may cross lines); line = a vertical leader that may not cross a text."""
        xs, yt = (self._q(box[0], 0)[0], self._q(box[1], 0)[0]), self._q(0, box[3])[1]
        if max(abs(xs[0]), abs(xs[1])) > EDGE or yt > self.top:
            return False
        texts, lines, shapes = (sum(r.values(), []) for r in (self._labels, self._lines, self._shapes))
        if shape:
            return not any(hits(box, b, 0.1, 0.04) for b in texts) and not any(hits(box, b, 0.0, 0.0) for b in shapes)
        return (not any(hits(box, b, GAP, 0.05) for b in texts)
                and not any(hits(box, b, 0.1, 0.06) for b in lines + shapes)
                and (line is None or not any(hits(line, b, 0.06, 0.0) for b in texts)))

    def _place(self, w, h, x, side, line_from=None, text=""):
        """Free slot for a w x h text anchored at local x: the preferred side first, lanes going up from the plot top
        ("centre" slides: the anchor at 1/2, 0.3, 0.7, 0.15, 0.85 of the width; "fixed": centred or a lane up, no
        other side). line_from = local y where the text's vertical line starts (it may not cross a text).
        -> (box, side). The error names the text, its anchor (ms) and the parts that block it most often."""
        sides = [side] if side == "fixed" else [side] + [s for s in ("centre", "left", "right") if s != side]
        why = {}
        for sd in sides:
            for lane in range(LANES):
                y0 = self.H + BASE + lane * LANE
                xs = {"fixed": [x - w / 2], "centre": [x - f * w for f in (0.5, 0.3, 0.7, 0.15, 0.85)],
                      "left": [x - 0.12 - w], "right": [x + 0.12]}[sd]
                top = y0 + h if sd in ("left", "right") else y0 - 0.06
                for x0 in xs:
                    box = (x0, x0 + w, y0, y0 + h)
                    line = None if line_from is None else (x - 0.02, x + 0.02, line_from, top)
                    if self._ok(box, line):
                        return box, sd
                    for r in self._why(box, line):
                        why[r] = why.get(r, 0) + 1
        top3 = ", ".join(sorted(why, key=why.get, reverse=True)[:3])
        ms = self.lo + (x + self.W / 2) / self._k()
        raise ValueError(f"RaceScale: no free place for {text!r} ({w:.2f} x {h:.2f}) at {ms:g} ms: sides {sides}, "
                         f"lanes 0-{LANES - 1} blocked mostly by {top3} (untag() / clear() a key, a shorter text, "
                         "side=)")

    def _why(self, box, line=None):
        """What makes _ok(box, line) fail: 'frame edge', 'top of the area' or "text 'key'" / "line 'key'" / ..."""
        xs, yt = (self._q(box[0], 0)[0], self._q(box[1], 0)[0]), self._q(0, box[3])[1]
        out = ["frame edge"] if max(abs(xs[0]), abs(xs[1])) > EDGE else []
        out += ["top of the area"] if yt > self.top else []
        for what, reg, gx, gy in (("text", self._labels, GAP, 0.05), ("line", self._lines, 0.1, 0.06),
                                  ("bracket", self._shapes, 0.1, 0.06)):
            out += [f"{what} {k!r}" for k, bs in reg.items() if any(hits(box, b, gx, gy) for b in bs)]
        if line is not None:
            out += [f"own line through text {k!r}" for k, bs in self._labels.items()
                    if any(hits(line, b, 0.06, 0.0) for b in bs)]
        return out

    def _label(self, key, text, x, side="centre"):
        """VGroup(text over local x in a free lane) (no line); VGroup() for an empty text."""
        if not text:
            return VGroup()
        lab = text_block(text)
        box, _ = self._place(lab.width, lab.height, x, side, text=text)
        self._labels.setdefault(key, []).append(box)
        return VGroup(self._put(lab, box))

    def _flag(self, key, ms, text, kind, side, y0, width, bare=False):
        """VGroup(text) in a free lane + a vertical line at ms from local height y0 up to it (centre: to its bottom; a
        flag: to its top). No text: bare=True -> a line up to the plot top, else nothing."""
        x = self._x(ms)
        if not text:
            if not bare:
                return VGroup(), VGroup()
            self._lines.setdefault(key, []).append((x - 0.02, x + 0.02, y0, self.H + 0.05))
            return self._vline(x, y0, self.H + 0.05, kind, width), VGroup()
        lab = text_block(text, FS.label, C.dim if kind == "window" else C.text)
        box, sd = self._place(lab.width, lab.height, x, side, y0, text=text)
        top = box[2] - 0.06 if sd == "centre" else box[3]
        self._labels.setdefault(key, []).append(box)
        self._lines.setdefault(key, []).append((x - 0.02, x + 0.02, y0, top))
        return self._vline(x, y0, top, kind, width), VGroup(self._put(lab, box))

    def _vline(self, x, y0, y1, kind, width):
        col, dash, _ = self.kinds[kind]
        ln = Line(self._q(x, y0), self._q(x, y1)).set_stroke(col, width)
        body = dashed(ln, col, width) if dash else ln
        if kind == "us" and width >= 3:             # the white mark over grey fills / bars: a C.bg halo copy behind
            return VGroup(ln.copy().set_stroke(C.bg, width + 6), body)
        return body

    def _put(self, lab, box):
        """text_block() text into its local box: centred, the last line's descent on the box bottom (one lane = one
        baseline, whatever the letters)."""
        return lab.shift(self._q((box[0] + box[1]) / 2, box[2]) - lab[-1].get_center())

    def _bracket(self, a, b, text, base, key):
        """C.dim bracket a..b (ends inset 0.04: neighbours never touch) with its line at local y `base` + 0.1, lifted
        (0.02 steps) until it and its text fit; it owns 0.25 under its line (no text box closer under its span).
        -> VGroup(shape, text)."""
        x0, x1 = self._x(a) + 0.04, self._x(b) - 0.04
        lab = text_block(text) if text else VGroup()
        w, h = (lab.width, lab.height) if text else (0.0, 0.0)
        for y in base + 0.1 + np.arange(0.0, LANES * LANE, 0.02):
            br, lb = (x0, x1, y - 0.25, y), ((x0 + x1 - w) / 2, (x0 + x1 + w) / 2, y + 0.1, y + 0.1 + h)
            if self._ok(br, shape=True) and (not text or self._ok(lb)):
                break
        else:
            raise ValueError(f"RaceScale: no free place for the bracket {a}..{b} {text!r} (under .top, 0.25 over the "
                             f"texts): blocked by {', '.join(sorted(set(self._why(br) + self._why(lb))))}")
        if text:
            self._labels.setdefault(key, []).append(lb)
            self._put(lab, lb)
        self._shapes.setdefault(key, []).append(br)
        q = self._q
        shape = VMobject().set_points_as_corners([q(x0, y - 0.1), q(x0, y), q(x1, y), q(x1, y - 0.1)])
        return VGroup(VGroup(shape.set_stroke(C.dim, 2)), VGroup(lab))

    def _driver(self, events, cursor=False, ms_per_s=10.0, fade=None, until=None):
        """Pieces of `events` (+ the cursor) and drive(t) for one linear run (+ spans still growing from earlier
        runs); done() parents the pieces into the scale. RouteMap.pulse(race=...) runs them inside its own (moving)
        group, then calls done()."""
        fade = fade or 0.25 * ms_per_s
        new = [self._event(ev, fade) for ev in events]
        live = (self._pending if cursor else []) + [(d, end) for _, d, end in new]
        if cursor and until is not None:
            self._pending = [(d, end) for d, end in live if end > until + 1e-6]
        mobs = [m for m, _, _ in new] + (self._borrow_cursor() if cursor else [])

        def drive(t):
            if cursor:
                self._move_cursor(t)
            for d, _ in live:
                d(t)

        def done():
            self.ev_g.add(*[m for m, _, _ in new])
            if cursor:
                self.cursor_g.add(self.cursor)
                self._tp = self._tp if until is not None else self.t.get_value()
        return mobs, drive, done

    def _event(self, ev, fade):
        """Pip (marker landing on the axis at t = ms) or span (bar lo..ms on the lowest free track) + leader + label;
        the body is fully in when t reaches its start, the leader and label when t reaches their x (fade = data ms).
        -> (mob, drive(t), end ms)."""
        ms, lo, kind, back = ev["ms"], ev.get("lo"), ev.get("kind", "us"), ev.get("back", False)
        key, label, side = ev.get("key") or f"{kind}@{ms:g}", ev.get("label", ""), ev.get("side") or "centre"
        if lo is None:
            body, grow, y0, xa, ta = self._marker(kind), None, PIP + 0.04, ms, ms
        else:
            yb = self._track(key, lo, ms) * (SPAN_H + 0.06)
            body, grow = self._bar(lo, ms, kind, back, yb)
            y0, xa, ta = yb + SPAN_H + 0.04, self._anchor(key, lo, ms), lo
        line, lab = self._flag(key, xa, label, kind, side, y0, 1.5)
        mob = VGroup(VGroup(body, line), lab)
        ops = [[(m, m.get_fill_opacity(), m.get_stroke_opacity()) for m in g.family_members_with_points()]
               for g in (body, VGroup(line, lab))]
        self.events[key] = mob
        self._specs[key] = dict(lo=lo, ms=ms, kind=kind, side=side, label=label, grow=grow, y0=y0)
        land = lambda t, t1: float(np.clip((t - t1) / fade + 1, 0, 1))

        def drive(t):
            for parts, t1 in zip(ops, (ta, xa)):
                a = land(t, t1)
                for m, f, s in parts:
                    m.set_fill(opacity=f * a, family=False).set_stroke(opacity=s * a, family=False)
            if grow is None:
                body.move_to(self._p(ms, PIP / 2 + 0.3 * (1 - land(t, ta))))
            else:
                grow(min(max(t, lo), ms))
        drive(ta - fade - 1.0)
        return mob, drive, ms

    def _anchor(self, key, lo, hi):
        """Leader x of span `key`: the middle of the widest part of lo..hi under no span of a higher track."""
        k, free, x = self._spans[key][2], [], lo
        for a, b in sorted((max(a, lo), min(b, hi)) for a, b, t in self._spans.values() if t > k and a < hi and lo < b):
            free += [(x, a)] if a > x else []
            x = max(x, b)
        a, b = max(free + ([(x, hi)] if hi > x else []), key=lambda f: f[1] - f[0], default=(lo, hi))
        return (a + b) / 2

    def _track(self, key, lo, hi, k=None):
        """Lowest span track (0 = on the axis) with no span overlapping lo..hi (k=: keep this one); registered under
        key, the bar also as a shape (texts and brackets keep off it, also when it reaches over the plot area)."""
        busy = lambda j: any(t == j and a < hi and lo < b for a, b, t in self._spans.values())
        k = next(j for j in range(LANES) if not busy(j)) if k is None else k
        self._spans[key], y = (lo, hi, k), k * (SPAN_H + 0.06)
        self._shapes[key] = [(self._x(lo), self._x(hi), y, y + SPAN_H)]
        return k

    def _marker(self, kind):
        """Pip sitting on the axis: a dot for solid kinds, a ring (C.bg inside) for dashed ones (▲▼ = our trades)."""
        col, dash, _ = self.kinds[kind]
        dot = Circle(PIP / 2)
        return dot.set_stroke(col, 2.5).set_fill(C.bg, 1) if dash else dot.set_stroke(width=0).set_fill(col, 1)

    def _bar(self, lo, hi, kind, back, yb):
        """Span body (bottom at local height yb) and grow(t): its moving end at t (back=True: at lo + hi - t, the bar
        grows from hi back to lo). Dashed kinds: faint fill + dashes laid from the fixed end to the axis end once
        (they never crawl; span_to() may grow it); solid kinds: fill only; "window": a thin bracket."""
        col, dash, _ = self.kinds[kind]
        q, xa, sgn = (lambda x, y: self._q(x, yb + y)), self._x(hi if back else lo), -1.0 if back else 1.0
        end = lambda t: self._x(lo + hi - t if back else t)
        if kind == "window":
            g = VMobject().set_points_as_corners([q(xa, 0.04), q(xa, SPAN_H), q(xa, SPAN_H), q(xa, 0.04)])
            g.set_stroke(col, 2)

            def grow(t):
                xm = xa + sgn * max(sgn * (end(t) - xa), 0.01)
                g.set_points_as_corners([q(xa, 0.04), q(xa, SPAN_H), q(xm, SPAN_H), q(xm, 0.04)])
            return g, grow
        poly = lambda xm: [q(xa, 0), q(xm, 0), q(xm, SPAN_H), q(xa, SPAN_H), q(xa, 0)]
        fill = VMobject().set_points_as_corners(poly(xa + sgn * 0.002)).set_stroke(width=0)
        fill.set_fill(col, FILL_BT if dash else 0.55)
        if not dash:
            return fill, lambda t: fill.set_points_as_corners(poly(xa + sgn * max(sgn * (end(t) - xa), 0.002)))
        far = self._x(self.lo if back else max(hi, self.hi))
        starts = xa + sgn * np.arange(0, abs(far - xa), DASH_LEN / DASH_RATIO)
        segs = [(VMobject().set_points_as_corners([q(s, y), q(s + sgn * DASH_LEN, y)]), s, y)
                for y in (0.0, SPAN_H) for s in starts]
        ends = [VMobject().set_points_as_corners([q(xa, 0), q(xa, SPAN_H)]) for _ in range(2)]
        body = VGroup(fill, *ends, *[s for s, _, _ in segs]).set_stroke(col, DASH_W)
        fill.set_stroke(width=0)

        def grow(t):
            xm = xa + sgn * max(sgn * (end(t) - xa), 0.002)
            fill.set_points_as_corners(poly(xm))
            ends[1].set_points_as_corners([q(xm, 0), q(xm, SPAN_H)])
            for m, s, y in segs:
                if sgn * (s - xm) >= -0.002:
                    m.set_stroke(opacity=0)
                else:
                    e = s + sgn * DASH_LEN
                    m.set_points_as_corners([q(s, y), q(min(e, xm) if sgn > 0 else max(e, xm), y)])
        return body, grow

    def _borrow_cursor(self):
        """The cursor (thin line over the plot area + readout on a plate over the tick numbers), made on first use; it
        leaves cursor_g for the run (the caller moves it) and comes back in done()."""
        if self.cursor is None:
            self.cursor = VGroup(Line(ORIGIN, UP).set_stroke(C.text, 2),
                                 HNum(ms(self.lo), FS.label, C.text, ORIGIN, plate=PAD))
            self._move_cursor(self.t.get_value())
        else:
            self.cursor_g.remove(self.cursor)
        return [self.cursor]

    def _move_cursor(self, t):
        line, num = self.cursor
        x = self._x(t)
        line.put_start_and_end_on(self._q(x, 0), self._q(x, self.H))
        num.set(ms(t)).place(self._q(x, -0.18 - self._nh))
        a, b = num.get_left()[0], num.get_right()[0]
        for n in self._nums:                                # gone within 0.1 of the readout, whole from 0.25 on
            n.set_opacity(float(np.clip((max(n.get_left()[0] - b, a - n.get_right()[0]) - 0.1) / 0.15, 0, 1)))
        self.t.set_value(t)

    def _dim(self, level):
        anims = []
        for k, m in self._parts():
            f = level(k)
            if f is not None:
                anims += [dim_to(m[0], f), dim_to(m[1], f if f >= 1 else min(f, TEXT_DIM))]
        return anims

    def _parts(self):
        parts = [(k, m) for d in (self.bands, self.marks, self.hists, self.events) for k, m in d.items()]
        return parts + ([("curve", self.value)] if self.value is not None else [])

    def _forget(self, key):
        for r in (self._labels, self._lines, self._shapes):
            r.pop(key, None)


def rebin(lo, values, width=1.0):
    """(left edges, sums) of a binned series re-binned to `width` ms: rebin(h.bin_lo_ms, h.lots, 1.0)."""
    k = np.floor(np.asarray(lo, float) / width + 1e-9) * width
    edges = np.unique(k)
    return edges, np.array([np.asarray(values, float)[k == e].sum() for e in edges])

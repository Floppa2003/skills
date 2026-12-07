"""Smartphone running a map app: modern phone silhouette, light street map, search bar, blue location dot.

    from primitives.story.phone_map import PhoneMap
    ph = PhoneMap(height=4.0, label=None, time="9:41", dot_at=(0.0, -0.1), seed=3).move_to(LEFT * 3)
    self.play(FadeIn(ph))
    self.play(ph.move_dot((0.6, 0.7)))                 # a screen fraction (x, y) of the half-size from the centre ...
    self.play(ph.move_dot(ph.dot_point() + 2 * UP))    # ... or a scene point (np.array)
    self.play(ph.set_time("9:42"))                     # the clock changes in place

Parts (draw order): .buttons < .body (rounded rect, light rim) < .screen (the clip shape, land colour) < .map
(VGroup: buildings, side streets, park, water, main-road casings, main roads; all clipped to the screen) < .search
(shadow, bar, magnifier, label or a grey placeholder) < .status (.clock, signal, wifi, battery) < .island < .home
(home indicator) < .dot = VGroup(halo, ring, core). Methods: dot_point() -> np.array, move_dot(point_or_frac)
-> animation, set_time(text) -> animation. Built centred at ORIGIN; place it with move_to / next_to.
Size: construct at the target `height` (body aspect 1 : 2.09, width = height / 2.09). Every size is proportional to
the height; text is FS.tiny at height 6.5 and proportionally smaller below (decorative at height ~2.3: pass a label
only to a large phone). Strokes (rim, dot ring) also follow ph.scale() (scale_stroke on by default), but not
.scale() of a part. The map is constructor-only geometry, deterministic in `seed` (grid angle, spacing, river,
park, avenue). Colours: map tints mixed from C (white / sand / grey land, blue water, a pale green park: plain
decoration, no meaning); no logos, no brand pin. A FadeIn shows the layers through each other mid-fade (manim fades
every shape on its own): hold the faded-in frame, not the fade.

Source: new (GPS film), written for the catalogue 2026-11-13.
"""
from primitives.core.look import *


def _mix(a, b, t):
    return interpolate_color(ManimColor(a), ManimColor(b), t)


LAND = _mix(_mix(C.white, C.grey, 0.14), C.sand, 0.1)
BUILDING = _mix(LAND, C.grey, 0.3)
PARK = _mix(C.white, C.green, 0.45)
WATER = _mix(C.white, C.blue, 0.5)
CASING = _mix(C.white, C.grey, 0.55)
INK = _mix(C.bg, C.grey, 0.15)                   # status-bar glyphs and label text on the light map
HINT = _mix(C.white, C.grey, 0.7)                # placeholder bar
RIM = _mix(C.dim, C.text, 0.5)
ASPECT = 2.09                                    # body height / width
FS_REF = 6.5                                     # text is FS.tiny at this height


def _band(pts, w):
    """Filled polygon of width w (scalar or one per point) around the polyline pts (n x 2)."""
    pts = np.asarray(pts, float)
    d = np.gradient(pts, axis=0)
    n = np.c_[-d[:, 1], d[:, 0]] / np.linalg.norm(d, axis=1)[:, None] * np.reshape(w, (-1, 1)) / 2
    ring = np.r_[pts + n, (pts - n)[::-1]]
    return Polygon(*np.c_[ring, np.zeros(len(ring))])


def _rr(w, h, r, color, opacity=1.0):
    return RoundedRectangle(width=w, height=h, corner_radius=r).set_stroke(width=0).set_fill(color, opacity)


class PhoneMap(VGroup):
    """Phone with a map app. dot_at: the dot as a fraction (x, y) of the screen half-size from the screen centre;
    label: search-bar text (None: magnifier + grey placeholder); time: the status-bar clock."""

    def __init__(self, height=4.0, label=None, time="9:41", dot_at=(0.0, -0.1), seed=3):
        super().__init__()
        W = height / ASPECT
        b = 0.035 * W                                          # bezel
        ws, hs = W - 2 * b, height - 2 * b
        pt = ws / 393                                          # one iOS point (the screen is 393 pt wide)
        self._fs, self._ws0 = FS.tiny * height / FS_REF, ws
        self.body = RoundedRectangle(width=W, height=height, corner_radius=0.165 * W).set_fill(C.panel, 1) \
            .set_stroke(RIM, 100 * 0.009 * W)
        self.buttons = VGroup(*[_rr(0.03 * W, l * height, 0.012 * W, RIM).move_to([s * W / 2, y * height, 0])
                                for s, y, l in [(-1, 0.3, 0.05), (-1, 0.19, 0.09), (-1, 0.07, 0.09), (1, 0.16, 0.14)]])
        self.screen = _rr(ws, hs, 0.165 * W - b, LAND)
        self.map = self._map(ws / 2, hs / 2, np.random.default_rng(seed))
        top = hs / 2
        self.island = _rr(126 * pt, 37 * pt, 18.5 * pt, C.bg).move_to([0, top - 29.5 * pt, 0])
        self.home = _rr(134 * pt, 5 * pt, 2.5 * pt, INK).move_to([0, -hs / 2 + 10.5 * pt, 0])
        self.clock = self._clock_text(time).move_to([-ws / 2 + 72 * pt, self.island.get_y(), 0])
        self.status = VGroup(self.clock, self._glyphs(0.7 * self.clock.height)
                             .move_to([ws / 2 - 70 * pt, self.island.get_y(), 0]))
        self.search = self._search(label, ws - 32 * pt, self.island.get_bottom()[1] - 12 * pt)
        self.dot = VGroup(Circle(44 * pt).set_fill(_mix(C.white, C.blue, 0.6), 0.35).set_stroke(width=0),
                          Circle(17 * pt).set_fill(C.white, 1).set_stroke(CASING, 100 * 0.6 * pt),
                          Circle(12 * pt).set_fill(C.blue, 1).set_stroke(width=0))
        self.add(self.buttons, self.body, self.screen, self.map, self.search, self.status, self.island, self.home,
                 self.dot)
        self.dot.move_to(self._frac(dot_at))

    # ------------------------------------------------------------------------------------------- build
    def _map(self, hw, hh, rng):
        """Rotated, slightly skewed street grid with uneven spacing, buildings, a park, a river, two main roads and a
        bowed avenue: every layer is one shape clipped to the screen."""
        ws = 2 * hw
        a, k = rng.uniform(0.2, 0.4) * rng.choice([-1, 1]), np.tan(rng.uniform(-0.08, 0.08))
        ca, sa, L = np.cos(a), np.sin(a), 1.15 * np.hypot(hw, hh)
        P = lambda u, v: ((u + k * v) * ca - v * sa, (u + k * v) * sa + v * ca)      # grid (u, v) -> screen (x, y)
        lines = lambda sp: np.cumsum(np.r_[-L, sp * rng.uniform(0.75, 1.3, int(2.6 * L / sp))])
        uu, vv = lines(0.25 * ws), lines(0.36 * ws)
        uu, vv = uu[uu < L], vv[vv < L]
        w_side, w_mid, w_main, gap = 0.021 * ws, 0.04 * ws, 0.056 * ws, 0.014 * ws
        quad = lambda u0, u1, v0, v1: Polygon(*[[*P(u, v), 0] for u, v in [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]])
        m = w_side / 2 + gap
        buildings = []
        for i in range(len(uu) - 1):
            for j in range(len(vv) - 1):
                u0, u1, v0, v1 = uu[i] + m, uu[i + 1] - m, vv[j] + m, vv[j + 1] - m
                n = rng.choice(3, p=[0.35, 0.4, 0.25])                                         # an empty lot, one or two buildings
                um = u0 + (u1 - u0) * rng.uniform(0.35, 0.65)
                buildings += [[], [quad(u0, u1, v0, v1)], [quad(u0, um - gap / 2, v0, v1), quad(um + gap / 2, u1, v0, v1)]][n]
        side = [_band([P(u, -L), P(u, L)], w_side) for u in uu] + [_band([P(-L, v), P(L, v)], w_side) for v in vv]
        pu, pv = rng.uniform(-0.5, 0.5) * hw, rng.choice([-1, 1]) * rng.uniform(0.15, 0.35) * hh
        i0, j0 = np.abs(uu - pu).argmin(), np.abs(vv - pv).argmin()
        park = quad(uu[i0] + m, uu[min(i0 + 2, len(uu) - 1)] - m, vv[j0] + m, vv[j0 + 1] - m)
        x = np.linspace(-L, L, 80)
        y = rng.choice([-1, 1]) * rng.uniform(0.45, 0.6) * hh + rng.uniform(-0.3, 0.3) * x \
            + 0.07 * hh * np.sin(2 * PI * x / (1.4 * ws) + rng.uniform(0, 2 * PI))
        river = _band(np.c_[x, y], 0.13 * ws * (1 + 0.2 * np.sin(2 * PI * x / (0.9 * ws) + rng.uniform(0, 2 * PI))))
        jm = np.abs(vv - rng.choice([-1, 1]) * rng.uniform(0.1, 0.3) * hh).argmin()
        im = np.abs(uu - rng.uniform(-0.3, 0.3) * hw).argmin()
        t = np.linspace(-L, L, 40)
        d = a + rng.choice([-1, 1]) * rng.uniform(0.6, 0.9)
        c0 = np.array([rng.uniform(-0.3, 0.3) * hw, rng.uniform(-0.25, 0.25) * hh])
        bow = 0.12 * ws * rng.choice([-1, 1]) * (1 - (t / L) ** 2)
        avenue = c0 + np.outer(t, [np.cos(d), np.sin(d)]) + np.outer(bow, [-np.sin(d), np.cos(d)])
        roads = [([P(-L, vv[jm]), P(L, vv[jm])], w_main), ([P(uu[im], -L), P(uu[im], L)], w_mid), (avenue, w_mid)]
        layers = [(buildings, BUILDING), (side, C.white), ([park], PARK), ([river], WATER),
                  ([_band(p, w + 0.012 * ws) for p, w in roads], CASING), ([_band(p, w) for p, w in roads], C.white)]
        return VGroup(*[Intersection(s[0] if len(s) == 1 else Union(*s), self.screen).set_stroke(width=0)
                        .set_fill(c, 1) for s, c in layers])

    def _clock_text(self, text):
        return T(text, 0.9 * self._fs, INK, weight=MEDIUM, font=UI)

    def _glyphs(self, h):
        """Signal bars, wifi fan, battery: generic shapes h tall (the clock's digit height)."""
        bars = VGroup(*[_rr(0.2 * h, f * h, 0.05 * h, INK) for f in (0.4, 0.6, 0.8, 1.0)]) \
            .arrange(RIGHT, buff=0.1 * h, aligned_edge=DOWN)
        wifi = VGroup(*[AnnularSector(inner_radius=r0 * h, outer_radius=r1 * h, angle=PI / 2, start_angle=PI / 4)
                        .set_stroke(width=0).set_fill(INK, 1) for r0, r1 in [(0, 0.32), (0.5, 0.74), (0.92, 1.16)]])
        batt = VGroup(_rr(2.0 * h, 0.95 * h, 0.28 * h, INK, 0.35), _rr(1.55 * h, 0.67 * h, 0.17 * h, INK),
                      _rr(0.12 * h, 0.36 * h, 0.06 * h, INK, 0.4))
        batt[1].align_to(batt[0], LEFT).shift(0.14 * h * RIGHT)
        batt[2].next_to(batt[0], RIGHT, buff=0.06 * h)
        return VGroup(bars, wifi, batt).arrange(RIGHT, buff=0.3 * h)

    def _search(self, label, w, top):
        hcap = T("H", self._fs, font=UI).height
        h, y = 2.4 * hcap, top - 1.2 * hcap
        bar = _rr(w, h, h / 2, C.white).move_to([0, y, 0])
        shadow = VGroup(*[_rr(w + e * hcap, h + e * hcap, (h + e * hcap) / 2, C.bg, o).move_to(bar).shift(0.08 * hcap * DOWN)
                          for e, o in [(0.35, 0.06), (0.15, 0.1)]])
        x0 = bar.get_left()[0] + 0.85 * h / 2
        glass = VGroup(Annulus(inner_radius=0.29 * hcap, outer_radius=0.43 * hcap).set_stroke(width=0),
                       _rr(0.15 * hcap, 0.42 * hcap, 0.07 * hcap, INK).rotate(PI / 4).move_to([0.42 * hcap, -0.42 * hcap, 0]))
        glass.set_fill(_mix(INK, C.white, 0.35), 1).move_to([x0, y, 0])
        if label is None:
            text = _rr(0.42 * w, 0.42 * hcap, 0.21 * hcap, HINT).next_to(glass, RIGHT, buff=0.55 * hcap).set_y(y)
        else:
            text = T(label, self._fs, INK, font=UI).next_to(glass, RIGHT, buff=0.55 * hcap)
            text.shift(UP * (y - hcap / 2 - baseline(text)))
        return VGroup(shadow, bar, glass, text)

    # ------------------------------------------------------------------------------------------- steps
    def scale(self, factor, scale_stroke=True, **kw):
        """Strokes (rim, dot ring) scale with the phone."""
        return super().scale(factor, scale_stroke=scale_stroke, **kw)

    def _frac(self, f):
        return self.screen.get_center() + np.array([f[0] * self.screen.width / 2, f[1] * self.screen.height / 2, 0])

    def dot_point(self):
        """The location: the dot's centre."""
        return self.dot[2].get_center()

    def move_dot(self, p, run_time=1.0, **kw):
        """The dot (with ring and halo) moves to a scene point (np.array) or a screen fraction (x, y); kw: rate_func,
        path_arc, ..."""
        return self.dot.animate(run_time=run_time, **kw).move_to(self._frac(p) if len(p) == 2 else p).build()

    def set_time(self, text, run_time=0.4):
        """The clock shows `text` (morph in place, centred where the old one was)."""
        new = self._clock_text(text).scale(self.screen.width / self._ws0).move_to(self.clock)
        return Transform(self.clock, new, run_time=run_time)

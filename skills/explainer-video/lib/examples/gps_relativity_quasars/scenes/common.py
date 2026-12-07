"""Pieces shared by the scenes of this film (local to the example): glyphs and the ladder of the two effects."""
from primitives.core.look import *
from primitives.charts.money_ladder import MoneyLadder
from primitives.story.phone_map import PhoneMap


def sat_glyph(color=C.orange, s=1.0):
    """Satellite: a solid body and two half-filled wings (the look of physics/orbit_globe satellites)."""
    body = Square(0.2 * s).set_stroke(color, 2).set_fill(color, 1)
    wings = VGroup(*[Rectangle(width=0.26 * s, height=0.1 * s).set_stroke(color, 1.5).set_fill(color, 0.35)
                     .next_to(body, d, buff=0.04 * s) for d in (LEFT, RIGHT)])
    return VGroup(body, wings)


def quasar(size=0.5, color=C.purple):
    """Quasar: a bright core with a soft glow and two thin jets."""
    glow = VGroup(*[Circle(size * k, stroke_width=0).set_fill(color, 0.12) for k in (0.55, 0.85)])
    core = Dot(radius=0.11 * size / 0.5, color=color)
    jets = VGroup(*[Line(ORIGIN, d * size * 1.3, color=color, stroke_width=2.5) for d in (UR, DL)])
    return VGroup(glow, jets, core)


def ladder(**kw):
    """The two effects and their sum in µs per day (sign by direction and outline, never by colour)."""
    rungs = [dict(label="скорость", value=-7.2), dict(label="гравитация", value=45.8),
             dict(label="итог", value=38.6, sep=True)]
    return MoneyLadder(rungs, fmt=lambda v: fmt(v, 1, sign=True), caption="мкс в сутки", loss_outline=True, **kw)


CORNER = dict(x=3.6, width=6.0, top=0.4, bottom=-3.4, label_size=FS.small)   # the ladder at the bottom right in s2 / s3


# ----------------------------------------------------------------------------------------------- hook tokens (s0, s7)
# The five problems of the hook as small glyphs (~0.85 tall): s0 shrinks each shot into one, s7 answers them in order.
EPS = np.radians(23.4)                                                      # the Earth's axial tilt


def clock_face(r=0.25, color=C.sky, hand=90.0, ghost=None):
    """Analog clock: ring, ticks, one hand at angle `hand` (degrees, 90 = 12 o'clock); ghost=angle adds a faint sky hand
    (where the other clock points) and a yellow wedge between the two. -> VGroup(ring, ticks, wedge, ghost, hand, hub)."""
    w = max(1.5, 4.0 * r)
    ring = Circle(r, color=color, stroke_width=w).set_fill(C.bg, 1)
    n = 12 if r >= 0.5 else 4
    ticks = VGroup(*[Line(0.82 * r * d, 0.95 * r * d, color=color, stroke_width=0.6 * w)
                     for d in (np.array([np.cos(a), np.sin(a), 0]) for a in np.arange(n) * TAU / n)])
    ray = lambda a, col, op=1.0: Line(ORIGIN, 0.72 * r * np.array([np.cos(np.radians(a)), np.sin(np.radians(a)), 0]),
                                      color=col, stroke_width=w, stroke_opacity=op)
    wedge, gh = VGroup(), VGroup()
    if ghost is not None:
        wedge = AnnularSector(0, 0.62 * r, np.radians(hand - ghost), np.radians(ghost), color=C.yellow,
                              fill_opacity=0.45, stroke_width=0)
        gh = ray(ghost, C.sky, 0.45)
    return VGroup(ring, ticks, wedge, gh, ray(hand, color), Dot(radius=0.12 * r, color=color))


def qbadge(r=0.24, size=FS.body):
    """Yellow «?» badge: a filled background circle (whatever is behind stays hidden) + «?»."""
    q = VGroup(Circle(r).set_fill(C.bg, 1).set_stroke(C.yellow, 2), T("?", size, C.yellow))
    q[1].move_to(q[0])
    return q


def _axis_token():
    globe = VGroup(Circle(0.29, color=C.sky, stroke_width=2.5).set_fill(C.sky, 0.15),
                   Ellipse(0.58, 0.15, color=C.sky, stroke_width=1.5).rotate(-EPS))
    L, d = 0.5, np.array([np.sin(EPS), np.cos(EPS), 0])
    top = L * np.cos(EPS) * UP
    cone = Ellipse(2 * L * np.sin(EPS), 0.12).move_to(top)
    axis = Line(-0.4 * d, L * d, color=C.text, stroke_width=2.5)
    return VGroup(globe, dashed(cone, C.dim, 1.5), axis, Dot(L * d, 0.05, color=C.yellow))


def _lod_token(w=1.0, h=0.5):
    from vkit.config import PROJECT
    x, y = np.loadtxt(PROJECT / "data/lod_monthly.csv", delimiter=",", skiprows=1, unpack=True)
    yrs = np.unique(np.floor(x))
    ym = np.array([y[np.floor(x) == v].mean() for v in yrs])
    pts = [[w * (a - yrs[0]) / (yrs[-1] - yrs[0]) - w / 2, h * (b - ym.min()) / (ym.max() - ym.min()) - h / 2, 0]
           for a, b in zip(yrs, ym)]
    line = VMobject().set_points_smoothly(pts).set_stroke(C.sky, 3)
    frame = VGroup(Line([-w / 2 - 0.06, -h / 2 - 0.1, 0], [w / 2 + 0.06, -h / 2 - 0.1, 0]),
                   Line([-w / 2 - 0.06, -h / 2 - 0.1, 0], [-w / 2 - 0.06, h / 2 + 0.08, 0])).set_stroke(C.faint, 2)
    return VGroup(frame, line)


def _clocks_token():
    return VGroup(clock_face(0.25, C.sky, 90), clock_face(0.25, C.orange, 35, ghost=90)).arrange(RIGHT, buff=0.14)


def _sat_token():
    s = sat_glyph(C.orange, 1.45)
    return VGroup(s, qbadge(0.2, FS.label).next_to(s, UP, buff=0.06).shift(0.32 * RIGHT))


def _plates_token():
    p = VGroup(*[RoundedRectangle(corner_radius=0.06, width=0.44, height=0.3, color=C.sky, stroke_width=2)
                 .set_fill(C.sky, 0.25) for _ in range(2)]).arrange(RIGHT, buff=0.12)
    ar = VGroup(*[Arrow(b.get_top() + 0.1 * UP - 0.12 * d, b.get_top() + 0.1 * UP + 0.22 * d, buff=0, color=C.text,
                        stroke_width=2.5, tip_length=0.1, max_tip_length_to_length_ratio=1)
                  for b, d in zip(p, (LEFT, RIGHT))])
    ar.next_to(p, UP, buff=0.1)
    return VGroup(p, ar)


def hook_tokens():
    """The hook's five problems in its order: axis + precession cone, length of day (mini curve of the real data), two
    clocks drifting apart, a satellite with «?», two plates moving apart. Each centred at ORIGIN; place them yourself."""
    return VGroup(*[f().move_to(ORIGIN) for f in (_axis_token, _lod_token, _clocks_token, _sat_token, _plates_token)])


# ------------------------------------------------------------------------------------- the two pillars (intro, s0, s7)
# «где» (where the satellites are) and «когда» (the exact time) hold GPS up. The hook's facts crack them in order
# (axis, day, satellites, continents crack «где»; the clocks crack «когда»); s7 mends the cracks in the same order.
STONE = interpolate_color(ManimColor(C.grey), ManimColor(C.bg), 0.2)
PILLAR_X, BAND_Y = 5.95, 2.62                       # the pillars stand at x = ±PILLAR_X; band tokens are centred at BAND_Y
WHERE_TOK_X = [-4.85, -3.85, -2.85, -1.85]          # tokens next to «где»: axis, day, satellites, continents
WHEN_TOK_X = 4.85                                   # the clocks token next to «когда»
CRACKS = [[(-1, 0.55), (-0.45, 0.42), (-0.2, 0.62), (0.15, 0.36)],     # shaft fractions (x of the half-width, y of the
          [(1, 0.05), (0.5, 0.18), (0.25, -0.02), (-0.15, 0.12)],     # half-height); each starts at an edge
          [(-1, -0.35), (-0.4, -0.22), (-0.1, -0.42), (0.3, -0.3)],
          [(1, -0.62), (0.55, -0.5), (0.2, -0.72), (-0.05, -0.58)]]


class Pillar(VGroup):
    """A stone pillar with an icon standing on it and its label under the base. crack() -> animation that adds the
    next crack; mend() -> animation that removes the oldest one (s7 mends in the hook's order)."""

    def __init__(self, label, icon, w=0.6, h=0.95):
        self.shaft = Rectangle(width=w, height=h, stroke_width=0).set_fill(STONE, 1)
        flutes = VGroup(*[Line([x * w / 2, 0.06 - h / 2, 0], [x * w / 2, h / 2 - 0.06, 0]) for x in (-0.5, 0, 0.5)]) \
            .set_stroke(C.bg, 1.5, 0.3)
        cap = Rectangle(width=w + 0.24, height=0.13, stroke_width=0).set_fill(STONE, 1).next_to(self.shaft, UP, buff=0)
        base = cap.copy().next_to(self.shaft, DOWN, buff=0)
        self.icon = icon.next_to(cap, UP, buff=0.08)
        self.label = T(label, FS.label, C.text).next_to(base, DOWN, buff=0.12)
        super().__init__(self.shaft, flutes, cap, base, self.icon, self.label)
        self.stone = VGroup(self.shaft, flutes, cap, base)
        self.cracks = []

    def crack(self):
        w, h = self.shaft.width / 2, self.shaft.height / 2
        c = VMobject().set_points_as_corners([self.shaft.get_center() + np.array([x * w, y * h, 0])
                                              for x, y in CRACKS[len(self.cracks)]]).set_stroke(C.bg, 3.5)
        self.cracks.append(c)
        self.add(c)
        return AnimationGroup(Create(c, run_time=0.4), flash(self.stone, buff=0.08, run_time=0.8))

    def mend(self):
        c = self.cracks.pop(0)
        self.remove(c)
        return AnimationGroup(Uncreate(c, run_time=0.5), flash(self.stone, C.sky, buff=0.08, run_time=0.8))


def pillars():
    """The two pillars at their place at the top: (где, когда)."""
    where = Pillar("где", sat_glyph(C.orange, 1.5))
    when = Pillar("когда", clock_face(0.3, C.orange, 60))
    for p, x in ((where, -PILLAR_X), (when, PILLAR_X)):
        p.move_to([x, BAND_Y - p.shaft.get_center()[1] + p.get_center()[1], 0])
    align_baselines([where.label, when.label])
    return where, when


def band_tokens():
    """The hook tokens at their band places next to the pillars (hook order: axis, day, clocks, satellites, plates)."""
    tk = hook_tokens()
    for t in tk:
        t.scale_to_fit_width(min(t.width, 0.85))
        if t.height > 0.7:
            t.scale_to_fit_height(0.7)
    for t, x in zip(tk, [WHERE_TOK_X[0], WHERE_TOK_X[1], WHEN_TOK_X, WHERE_TOK_X[2], WHERE_TOK_X[3]]):
        t.move_to([x, BAND_Y, 0])
    return tk


PHONE_AT, PHONE_H = np.array([0, -1.25, 0]), 3.3    # the phone of the intro's GPS shot; the hook starts with it here


def gps_phone(height=PHONE_H):
    return PhoneMap(height=height).move_to(PHONE_AT)


def big_pillars():
    """The pillars as the intro leaves them (and the hook takes them): twice the band size, beside the phone."""
    ps = pillars()
    for p, x in zip(ps, (-3.6, 3.6)):
        p.scale(2.0, about_point=p.shaft.get_center()).shift([x, -0.7, 0] - p.shaft.get_center())
    return ps

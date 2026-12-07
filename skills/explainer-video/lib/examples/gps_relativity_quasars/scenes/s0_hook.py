"""The hook: five reasons GPS should not work (the axis, the length of day, the clocks, the satellites, the plates).
Starts from the intro's last frame (the phone between the two big pillars); the pillars go to the top. Each shot
shrinks into a token next to its pillar and cracks it (axis, day, satellites, plates: «где»; clocks: «когда»); at the
end all tokens fly into the blue dot on the phone."""
from vkit.sync import SyncScene
from primitives.physics.orbit_globe import OrbitGlobe
from common import *

TILT = np.radians(18)                                # the precession cone leans towards the viewer
GC, GR, AX = np.array([-3.0, -1.0, 0]), 1.55, 1.6    # precession globe: centre, radius, axis length / radius


def pole(phi):
    """The Earth's axis (3D unit vector, z towards the viewer) at precession phase phi."""
    x, y, z = np.sin(EPS) * np.cos(phi), np.cos(EPS), np.sin(EPS) * np.sin(phi)
    return np.array([x, y * np.cos(TILT) - z * np.sin(TILT), y * np.sin(TILT) + z * np.cos(TILT)])


def globe_grid(n, spin):
    """Parallels and meridians of a sphere with pole n, near side only (orthographic, viewer at +z)."""
    e1 = normalize(np.cross(OUT, n))
    e2 = np.cross(n, e1)
    ts, out = np.linspace(0, TAU, 73), VGroup()

    def add(P, w, op):
        vis = np.r_[0, (P[:, 2] > 0).astype(int), 0]
        cut = np.flatnonzero(np.diff(vis))
        for a, b in zip(cut[::2], cut[1::2]):
            if b - a >= 2:
                out.add(VMobject().set_points_smoothly(GC + GR * np.c_[P[a:b, :2], np.zeros(b - a)])
                        .set_stroke(C.sky, w, op))

    for lat in np.radians([-60, -30, 0, 30, 60]):
        add(np.array([np.cos(lat) * (np.cos(t) * e1 + np.sin(t) * e2) + np.sin(lat) * n for t in ts]),
            2.2 if lat == 0 else 1.3, 0.8 if lat == 0 else 0.45)
    for k in range(6):
        lo = spin + k * PI / 6
        add(np.array([np.cos(t) * (np.cos(lo) * e1 + np.sin(lo) * e2) + np.sin(t) * n for t in ts]), 1.3, 0.45)
    return out


class S0Hook(SyncScene):
    SCENE_ID = "s0_hook"

    def construct(self):
        self.opening()
        self.axis()
        self.day()
        self.clocks()
        self.sats()
        self.plates()
        self.finale()
        self.end()

    def into_slot(self, i, key, rest, mark):
        """Shot -> token: the key object shrinks into token i next to its pillar (aspect kept) right before the next
        mark and cracks the pillar; the rest fades."""
        tok, pil = self.tokens[i], self.owner[i]
        self.wait_until(mark, -0.6)
        self.play(FadeTransform(key, tok, stretch=False), *[FadeOut(m) for m in rest], pil.crack(),
                  run_time=self.until(mark))

    # ------------------------------------------------------------------------------------------- [cant]
    def opening(self):
        self.tokens = band_tokens()
        self.where, self.when = pillars()
        self.owner = [self.where, self.where, self.when, self.where, self.where]
        big = big_pillars()
        self.ph = gps_phone()
        self.add(self.ph, *big)                                       # the intro's last frame
        self.play(Transform(big[0], self.where), Transform(big[1], self.when), run_time=1.2)
        self.remove(*big)
        self.add(self.where, self.when)
        ring = Circle(0.25, color=C.blue, stroke_width=3).move_to(self.ph.dot_point())
        self.q = T("?", FS.huge, C.yellow).next_to(self.ph, RIGHT, buff=0.6)
        self.play(ring.animate.scale(4).set_stroke(opacity=0), FadeIn(self.q, scale=0.6), run_time=0.9)
        self.remove(ring)

    # ------------------------------------------------------------------------------------------- [axis] [year50] [km]
    def axis(self):
        phi, spin = ValueTracker(0.0), ValueTracker(0.0)
        earth = Circle(GR, color=C.sky, stroke_width=3).set_fill(C.sky, 0.12).move_to(GC)
        grid = always_redraw(lambda: globe_grid(pole(phi.get_value()), spin.get_value()))
        tip = lambda: GC + AX * GR * np.r_[pole(phi.get_value())[:2], 0]
        axis = always_redraw(lambda: Line(GC - 0.8 * (tip() - GC), tip(), color=C.text, stroke_width=3))
        knob = always_redraw(lambda: Dot(tip(), 0.08, color=C.yellow))
        rim = [GC + AX * GR * np.r_[pole(p)[:2], 0] for p in np.linspace(0, TAU, 90)]
        ell = VMobject().set_points_smoothly(rim + rim[:1])
        ends = [rim[0], rim[45]]
        cone = dashed(VGroup(ell, *[Line(GC + GR * normalize(e - GC), e) for e in ends]), C.dim)
        globe = VGroup(earth, grid, cone, axis, knob)
        n50 = counter(50, fmt=lambda v: f"{v:.0f}″", suffix="за год", color=C.yellow).move_to([2.7, 0.35, 0])
        km = approx_text("≈ 1,5 км на поверхности", FS.body).move_to([2.7, -0.75, 0])

        self.wait_until("axis")
        self.play(FadeOut(self.ph, scale=0.3), FadeOut(self.q), FadeIn(VGroup(earth, grid), scale=0.9), run_time=0.7)
        self.play(Create(cone), GrowFromPoint(axis, GC), FadeIn(knob), run_time=0.6)
        for tr, rate in ((phi, 0.9), (spin, 1.2)):                     # rad / s: precession (slow), spin
            tr.add_updater(lambda m, dt, r=rate: m.increment_value(r * dt))
            self.add(tr)
        self.wait_until("year50")
        self.play(n50.count(run_time=1.4))
        self.play_at("km", FadeIn(km, shift=0.1 * UP), run_time=0.6)
        self.wait_until("lod", -0.6)
        for m in (phi, spin, grid, axis, knob):
            m.clear_updaters()
        self.into_slot(0, globe, [n50, km], "lod")

    # ------------------------------------------------------------------------------------------- [lod] [half] [sum]
    def day(self):
        from vkit.config import PROJECT
        x, y = np.loadtxt(PROJECT / "data/lod_monthly.csv", delimiter=",", skiprows=1, unpack=True)
        lc = line_chart({"lod": (x, y)}, x_ticks=list(range(1970, 2021, 10)), y_ticks=list(range(-1, 5)),
                        x_range=(1962, 2026.7), y_range=(-1.5, 4), colors=[C.sky], dots=False, stroke=2.5,
                        width=8.0, height=3.4, y_label="длина суток − 86 400 с, мс")
        lc.remove(*lc.tags.values())                                     # one series: no end tag
        lc.tags = {"lod": VGroup()}
        lc.shift(np.array([-5.4, -2.65, 0]) - lc.dl.get_center())
        xr = lc.ur.get_x() + 0.35
        ms = DoubleArrow([xr, lc.y2s(0), 0], [xr, lc.y2s(1), 0], buff=0, color=C.yellow, stroke_width=3,
                         tip_length=0.14)
        half = text_block("1 мс ≈ 0,5 м\nна экваторе", FS.body, C.text, edge=LEFT).next_to(ms, RIGHT, buff=0.25)
        year = text_block("за год:\nдесятки–сотни\nметров", FS.body, C.yellow, edge=LEFT)
        year.next_to(half, UP, buff=0.55).align_to(half, LEFT)
        src = T("данные IERS", FS.tiny, C.dim).next_to(lc.ur.get_center() * RIGHT + lc.dl.get_center() * UP, RIGHT,
                                                       buff=0.35).shift(0.05 * DOWN)

        self.wait_until("lod")
        self.play(lc.intro(run_time=0.6), FadeIn(src))
        self.play(lc.draw(run_time=self.until("half", -0.1)))
        self.wait_until("half")
        self.play(GrowFromCenter(ms), FadeIn(half, shift=0.1 * LEFT), run_time=0.7)
        self.play_at("sum", FadeIn(year, shift=0.1 * UP), run_time=0.7)
        key = VGroup(lc.axes, lc.lines["lod"])
        lc.remove(*key)
        self.into_slot(1, key, [lc, ms, half, year, src], "clocks")

    # ------------------------------------------------------------------------------------------- [clocks] [little] [light]
    def clocks(self):
        spin, op = ValueTracker(0.0), ValueTracker(1.0)
        n14 = counter(14.1, fmt=lambda v: fmt(v, 1, sign=True), suffix="мс", color=C.yellow).move_to([0, 0.55, 0])
        per = T("за год", FS.body, C.dim).next_to(n14, DOWN, buff=0.3)
        gain = lambda: 5.0 * n14.tracker.get_value()                     # degrees the satellite clock is ahead

        def face(x, col, ahead):
            a = 90 - spin.get_value()
            g = clock_face(0.95, col, a - gain(), ghost=a) if ahead and gain() > 1 else clock_face(0.95, col, a)
            return g.move_to([x, 0.4, 0]).fade(1 - op.get_value())

        faces = [always_redraw(lambda x=x, col=col, k=k: face(x, col, k))
                 for x, col, k in ((-3.4, C.sky, False), (3.4, C.orange, True))]
        names = VGroup(T("на Земле", FS.body, C.sky).move_to([-3.4, 1.75, 0]),
                       T("на спутнике", FS.body, C.orange).move_to([3.4, 1.75, 0]))
        align_baselines(list(names))
        clocks = VGroup(*faces, names)

        self.wait_until("clocks")
        self.play(FadeIn(VGroup(*faces), scale=0.9), FadeIn(names, shift=0.1 * DOWN), FadeIn(per), run_time=0.7)
        spin.add_updater(lambda m, dt: m.increment_value(240 * dt))
        self.add(spin)
        self.play(n14.count(run_time=self.until("little"), rate_func=linear))
        self.play(op.animate.set_value(0.35), names.animate.set_opacity(0.35), n14.animate.scale(0.6).shift(0.25 * UP),
                  per.animate.scale(0.75).shift(0.6 * UP), run_time=0.45)

        x0, y0, k = -5.0, -2.4, 10.0 / 4500                              # bar: 0 .. 4 500 km over 10 units
        X = lambda v: x0 + k * v
        bar = Line([X(0), y0, 0], [X(4500), y0, 0], color=C.faint, stroke_width=3)
        ticks = VGroup(*[VGroup(Line([X(v), y0 - 0.1, 0], [X(v), y0 + 0.1, 0], color=C.faint, stroke_width=2),
                                T(f"{v // 1000} 000" if v else "0", FS.small, C.dim).move_to([X(v), y0 - 0.42, 0])) for v in range(0, 4001, 1000)])
        unit = T("км", FS.small, C.dim).next_to(bar, RIGHT, buff=0.2)
        d = ValueTracker(0.0)
        beam = always_redraw(lambda: Line([X(0), y0, 0], [X(d.get_value()) + 1e-3, y0, 0], color=C.yellow,
                                          stroke_width=7))
        head = always_redraw(lambda: Dot([X(d.get_value()), y0, 0], 0.12, color=C.yellow))
        far = T("> 4 000 км", FS.title, C.yellow).next_to([X(4224), y0, 0], UP, buff=0.4).shift(0.5 * LEFT)
        self.wait_until("light")
        self.play(Create(bar), FadeIn(ticks), FadeIn(unit), run_time=0.5)
        self.add(beam, head)
        self.play(d.animate.set_value(4224), run_time=self.until(self.word("четыре", after="light"), 0.4),
                  rate_func=linear)
        beam.clear_updaters()
        head.clear_updaters()
        self.play(FadeIn(far, shift=0.1 * UP), Flash(head, color=C.yellow, line_length=0.18, flash_radius=0.25),
                  run_time=0.6)
        self.wait_until("sats", -0.6)
        spin.clear_updaters()
        for f in faces:
            f.clear_updaters()
        self.into_slot(2, clocks, [n14, per, bar, ticks, unit, beam, head, far], "sats")

    # ------------------------------------------------------------------------------------------- [sats] [where]
    def sats(self):
        g = OrbitGlobe(radius=0.62, orbit=2.58, center=[-0.9, -0.8, 0])     # to scale: 6 378 km : 26 560 km
        deg = ValueTracker(28.0)
        sat = sat_glyph(C.orange, 1.6).move_to(g.at(28))
        sat.add_updater(lambda m: m.move_to(g.at(deg.get_value())))
        alt = DoubleArrow(g.at(150, g.R), g.at(150), buff=0, color=C.text, stroke_width=2.5, tip_length=0.16)
        num = T("20 000 км", FS.title, C.text).move_to([4.0, 0.55, 0])
        up = T("над нами", FS.body, C.dim).next_to(num, DOWN, buff=0.25)
        q = qbadge(0.3, FS.title)

        self.wait_until("sats")
        self.play(g.intro(run_time=0.8), FadeIn(sat, scale=0.6), run_time=0.8)
        self.play(GrowFromCenter(alt), FadeIn(num, shift=0.1 * UP), FadeIn(up, shift=0.1 * UP), run_time=0.6)
        self.play(deg.animate.set_value(52), run_time=self.until("where", -0.05), rate_func=linear)
        sat.clear_updaters()
        q.next_to(sat, UP, buff=0.12)
        self.play(FadeIn(q, scale=0.5), run_time=0.5)
        self.play(Indicate(q, color=C.yellow, scale_factor=1.15), run_time=0.7)
        self.into_slot(3, VGroup(sat, q), [g, alt, num, up], "plates")

    # ------------------------------------------------------------------------------------------- [plates]
    def plates(self):
        jag = [(0.6, -0.5), (0.25, -0.25), (-0.1, -0.6), (-0.5, -0.3), (-0.9, -0.55), (-1.3, -0.35)]
        y0, y1 = 0.6, -1.3
        left = Polygon([-5.2, y0, 0], *[[x, y, 0] for y, x in jag], [-0.35, y1, 0], [-5.2, y1, 0])
        right = Polygon([5.2, y0, 0], *[[x + 0.25, y, 0] for y, x in jag], [-0.1, y1, 0], [5.2, y1, 0])
        pl = VGroup(left, right).set_stroke(C.sky, 2.5).set_fill(C.sky, 0.18)
        ar = VGroup(Arrow([-2.0, -0.35, 0], [-3.6, -0.35, 0], buff=0, color=C.text, stroke_width=6),
                    Arrow([2.0, -0.35, 0], [3.6, -0.35, 0], buff=0, color=C.text, stroke_width=6))
        lab = T("до 10 см в год", FS.title, C.text).move_to([0, 1.5, 0])
        key = VGroup(pl, ar)

        self.wait_until("plates")
        self.play(FadeIn(pl), run_time=0.5)
        self.play(GrowArrow(ar[0]), GrowArrow(ar[1]), FadeIn(lab, shift=0.1 * UP), run_time=0.6)
        self.play(left.animate.shift(0.45 * LEFT), ar[0].animate.shift(0.45 * LEFT), right.animate.shift(0.45 * RIGHT),
                  ar[1].animate.shift(0.45 * RIGHT), run_time=self.until("all", -0.6), rate_func=linear)
        self.into_slot(4, key, [lab], "all")

    # ------------------------------------------------------------------------------------------- [all] [dot] [go]
    def finale(self):
        tk = self.tokens
        self.wait_until("all")
        self.play(LaggedStart(*[Wiggle(m, scale_value=1.12, rotation_angle=0.04 * TAU)
                                for m in (self.where, tk[0], tk[1], tk[3], tk[4], tk[2], self.when)], lag_ratio=0.1),
                  run_time=1.8)

        ph = gps_phone()
        dot = ph.dot
        self.wait_until("dot")
        self.play(FadeIn(ph, scale=0.92), run_time=0.6)
        self.play(LaggedStart(*[FadeOut(t, target_position=ph.dot_point(), scale=0.05) for t in tk], lag_ratio=0.15),
                  run_time=1.2)
        self.play(Flash(dot, color=C.blue, line_length=0.2, flash_radius=0.45), run_time=0.6)
        acc = T("± несколько метров", FS.body, C.sky).next_to(ph, DOWN, buff=0.25)
        q = T("?", FS.huge, C.yellow).next_to(ph, RIGHT, buff=0.6)
        self.play_at(self.word("точностью", after="dot"), FadeIn(acc, shift=0.1 * UP), FadeIn(q, scale=0.6),
                     run_time=0.6)
        ring = Circle(0.25, color=C.blue, stroke_width=3).move_to(ph.dot_point())
        self.wait_until("go")
        self.play(ring.animate.scale(4).set_stroke(opacity=0), run_time=1.0)
        self.remove(ring)

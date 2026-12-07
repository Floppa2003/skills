"""Intro before the hook: «GPS»; a phone with a map app; zoom out to the spinning globe with satellites (3,87 км/с,
20 200 км); the thunderstorm (count the seconds, the sound reaches you: ≈ 1 км); GPS works the same: the satellites
call out where and when, the ranges meet at the phone's dot; the two pillars «где» / «когда» rise beside the
phone (no fade-out at the end: the hook starts from this frame and moves the pillars to the top)."""
from vkit.sync import SyncScene
from primitives.physics.orbit_globe import OrbitGlobe
from common import *

GC = np.array([-2.3, -0.35, 0])                             # globe shot: centre (to scale: 6 378 : 26 560 km)
STRIKE, MAN = np.array([-3.9, -2.3, 0]), np.array([2.9, -2.3, 0])   # thunderstorm: where the bolt hits, the listener
SATS = [np.array(p) for p in ([-4.7, 2.25, 0], [-0.4, 2.95, 0], [4.4, 2.15, 0])]


class S0Intro(SyncScene):
    SCENE_ID = "s0_intro"

    def construct(self):
        self.title()
        self.globe()
        self.storm()
        self.ranging()
        self.two_pillars()
        self.finish()

    # ------------------------------------------------------------------------------------------- [gps] [phone] [how]
    def title(self):
        gps = T("GPS", 150, C.text)
        self.play(FadeIn(gps, scale=0.85), run_time=0.6)
        self.ph = ph = PhoneMap(height=6.4).move_to(0.1 * DOWN)
        self.wait_until("phone")
        self.play(FadeOut(gps, scale=1.3), run_time=0.4)
        self.play(FadeIn(ph, scale=0.92), run_time=0.7)
        ring = Circle(0.25, color=C.blue, stroke_width=4).move_to(ph.dot_point())
        self.play_at(self.word("точно", after="phone"), ring.animate.scale(4).set_stroke(opacity=0), run_time=1.0)
        self.remove(ring)
        q = T("?", FS.huge, C.yellow).next_to(ph, RIGHT, buff=0.8)
        self.play_at("how", FadeIn(q, scale=0.6), run_time=0.5)
        self.q = q

    # ------------------------------------------------------------------------------------------- [globe] [speed] [alt] [spin]
    def globe(self):
        g = OrbitGlobe(radius=0.8, orbit=3.33, center=GC, grid=True)
        paths = [Ellipse(6.66, 2.1).rotate(a).move_to(GC) for a in (np.radians(35), np.radians(-35))]
        planes = VGroup(*[dashed(e.copy(), C.orange, 1.5).set_opacity(0.45) for e in paths])
        orbits = [lambda d: g.at(d)] + [lambda d, e=e: e.point_from_proportion((d / 360) % 1) for e in paths]
        deg = ValueTracker(0.0)
        sats = VGroup()
        for i, (f, d0) in enumerate((f, d0) for f in orbits for d0 in (20, 200)):
            s = sat_glyph(C.orange, 1.1)
            s.add_updater(lambda m, f=f, d0=d0, k=1 + 0.15 * i: m.move_to(f(d0 + k * deg.get_value())))
            sats.add(s)
        top = g.at(90, g.R)
        self.wait_until("globe")
        self.play(FadeOut(self.q), self.ph.animate.scale(0.03).move_to(top), g.intro(run_time=1.4), run_time=1.4)
        self.remove(self.ph)
        deg.add_updater(lambda m, dt: m.increment_value(14 * dt))
        self.add(deg)
        self.play(g.receiver(90), Create(planes), FadeIn(sats), run_time=0.8)

        sp = counter(3.87, fmt=lambda v: fmt(v, 2), suffix="км/с", color=C.orange, size=FS.title).move_to([4.3, 1.2, 0])
        sp_l = T("скорость спутника", FS.label, C.dim).next_to(sp, DOWN, buff=0.25)
        alt = DoubleArrow(g.at(150, g.R), g.at(150), buff=0, color=C.text, stroke_width=2.5, tip_length=0.16)
        hi = counter(20200, fmt=lambda v: fmt(v, 0), suffix="км", color=C.text, size=FS.title).move_to([4.3, -0.6, 0])
        hi_l = T("высота орбиты", FS.label, C.dim).next_to(hi, DOWN, buff=0.25)
        self.wait_until("speed")
        self.play(FadeIn(sp_l), sp.count(run_time=1.2))
        self.wait_until("alt")
        self.play(GrowFromCenter(alt), FadeIn(hi_l), hi.count(run_time=1.2))
        self.wait_until("spin")
        self.play(g.spin(120, run_time=self.until("idea", -0.5)))
        self.play(FadeOut(VGroup(g, planes, sats, alt, sp, sp_l, hi, hi_l)), run_time=0.5)
        deg.clear_updaters()
        for s in sats:
            s.clear_updaters()

    # ------------------------------------------------------------------------------------------- [idea] .. [delay]
    def storm(self):
        ground = Line([-6.4, STRIKE[1], 0], [6.4, STRIKE[1], 0], color=C.faint, stroke_width=3)
        cloud = VGroup(*[Ellipse(w, h).move_to(STRIKE + np.array([x, y, 0])) for w, h, x, y in
                         ((2.6, 1.1, 0, 4.1), (1.8, 1.0, -0.9, 4.45), (2.0, 1.2, 0.7, 4.5), (1.6, 0.8, 1.2, 4.05))]) \
            .set_stroke(width=0).set_fill(C.grey, 0.55)
        house = VGroup(Square(1.1).set_stroke(C.sand, 3).move_to(MAN + np.array([1.5, 0.55, 0])))
        house.add(Polygon(house[0].get_corner(UL) + 0.15 * LEFT, house[0].get_corner(UR) + 0.15 * RIGHT,
                          house[0].get_top() + 0.65 * UP).set_stroke(C.sand, 3))
        head = Circle(0.17, color=C.text, stroke_width=3).move_to(MAN + 1.35 * UP)
        man = VGroup(head, Line(MAN + 1.18 * UP, MAN + 0.55 * UP), Line(MAN + 0.55 * UP, MAN + 0.25 * LEFT),
                     Line(MAN + 0.55 * UP, MAN + 0.25 * RIGHT), Line(MAN + 0.95 * UP, MAN + [0.35, 0.75, 0]),
                     Line(MAN + 0.95 * UP, MAN + [-0.35, 0.75, 0])).set_stroke(C.text, 3)
        bolt = VMobject().set_points_as_corners([STRIKE + np.array(p) for p in
                                                 ((0.1, 3.6, 0), (-0.35, 2.5, 0), (0.25, 2.3, 0), (-0.2, 1.1, 0),
                                                  (0.3, 0.95, 0), (0, 0, 0))]).set_stroke(C.yellow, 6)
        self.wait_until("idea")
        self.play(Create(ground), FadeIn(house), FadeIn(man), run_time=0.8)
        self.play_at("storm", FadeIn(cloud, shift=0.2 * DOWN), run_time=0.8)

        r = ValueTracker(0.01)
        dist = MAN[0] - STRIKE[0]
        wave = always_redraw(lambda: VGroup(*[Arc(max(r.get_value() - k * 0.35, 0.01), 0, PI, arc_center=STRIKE,
                                                  color=C.sky, stroke_width=3,
                                                  stroke_opacity=(1 - k / 3) * min(1, r.get_value() / 0.5))
                                              for k in range(3)]))
        nums = VGroup(*[T(t, FS.title, C.yellow) for t in ("1…", "2…", "3")]).arrange(RIGHT, buff=0.35) \
            .move_to([3.7, 1.7, 0])                          # beyond the wave's reach
        unit = T("секунды", FS.label, C.dim).next_to(nums, DOWN, buff=0.2)
        self.wait_until("flash")
        self.play(Create(bolt), cloud.animate.set_fill(C.white, 0.85), run_time=0.2)
        v = dist / self.until("thunder")                   # the sound arrives on «грянул гром»
        r.add_updater(lambda m, dt: m.increment_value(v * dt))
        self.add(r, wave)
        self.play(bolt.animate.set_stroke(opacity=0.35), cloud.animate.set_fill(C.grey, 0.55), run_time=0.8)
        for n, w in zip(nums, ("раз", "два", "три")):
            self.wait_until(self.word(w, after="count"))
            self.play(FadeIn(n, scale=0.7), *([FadeIn(unit)] if w == "раз" else []),
                      run_time=max(0.1, min(0.35, self.until("thunder"))))
        self.wait_until("thunder")
        r.clear_updaters()
        wave.clear_updaters()

        span = DoubleArrow(STRIKE + 0.45 * DOWN, MAN + 0.45 * DOWN, buff=0, color=C.text, stroke_width=3,
                           tip_length=0.18)
        km = approx_text("≈ 1 км", FS.title, C.text).next_to(span, DOWN, buff=0.15)
        calc = approx_text("3 с × 343 м/с ≈ 1 км", FS.body, C.dim).move_to([-0.9, -1.2, 0])
        self.play(Flash(head, color=C.sky, line_length=0.2, flash_radius=0.35), FadeOut(wave), run_time=0.6)
        self.play_at("km", GrowFromCenter(span), FadeIn(km, shift=0.1 * UP), run_time=0.6)
        self.play_at("delay", FadeIn(calc, shift=0.1 * UP), run_time=0.6)
        self.wait_until("same", -0.5)
        self.play(FadeOut(VGroup(ground, cloud, house, man, bolt, nums, unit, span, km, calc)), run_time=0.5)

    # ------------------------------------------------------------------------------------------- [same] .. [meet]
    def ranging(self):
        ph = gps_phone()
        dot = ph.dot_point()
        sats = VGroup(*[sat_glyph(C.orange, 1.6).move_to(p) for p in SATS])
        self.wait_until("same")
        self.play(FadeIn(ph, scale=0.92), LaggedStart(*[FadeIn(s, shift=0.2 * DOWN) for s in sats], lag_ratio=0.2),
                  run_time=0.9)

        say = plate(T("«я здесь, и сейчас t₁»", FS.label, C.orange)).next_to(sats[0], UP, buff=0.2).shift(0.6 * RIGHT)
        stamps = VGroup(*[plate(T(f"t{'₁₂₃'[i]}", FS.label, C.orange)).next_to(sats[i], RIGHT, buff=0.15) for i in (1, 2)])
        clock = ValueTracker(0.0)
        dists = [np.linalg.norm(p - dot) for p in SATS]
        rim = [p + (dot - p) * (p[1] - ph.get_top()[1]) / (p[1] - dot[1]) for p in SATS]   # where a line meets the phone
        period, reach = 0.9, [np.linalg.norm(p - q) for p, q in zip(SATS, rim)]

        def ring(c, i, k):                              # pulse k of satellite i: leaves every 3·period s, dies at the phone
            t = clock.get_value() - k * period
            r = (t % (3 * period)) * reach[i] / 2.4
            on = t >= 0 and 0.15 < r < reach[i]
            c.become(Circle(r if on else 0.15, color=C.orange, stroke_width=2.5).move_to(SATS[i])
                     .set_stroke(opacity=0.8 * (1 - r / reach[i]) if on else 0))

        wv = VGroup(*[Circle(0.15, stroke_width=2.5).move_to(SATS[i]).set_stroke(C.orange, opacity=0)
                      .add_updater(lambda c, i=i, k=k: ring(c, i, k)) for i in range(3) for k in range(3)])
        clock.add_updater(lambda m, dt: m.increment_value(dt))
        self.wait_until("repeat")
        self.add(clock, wv)
        self.play(FadeIn(say, shift=0.1 * DOWN), FadeIn(stamps), run_time=0.6)

        lines = VGroup(*[DashedLine(p, q, dash_length=0.12, color=C.text, stroke_width=2, buff=0.35)
                         for p, q in zip(SATS, rim)])
        names = VGroup(*[M(f"d_{i + 1}", size=FS.label).move_to((p + q) / 2 + 0.3 * normalize(np.cross(q - p, OUT)))
                         for i, (p, q) in enumerate(zip(SATS, rim))])
        self.wait_until("light")
        self.play(LaggedStart(*[Create(l) for l in lines], lag_ratio=0.2), run_time=1.2)
        self.play_at(self.word("расстояние", after="light"), FadeIn(names), run_time=0.6)

        arcs = VGroup()
        for p, d in zip(SATS, dists):
            a0 = np.arctan2(*(dot - p)[1::-1])
            arcs.add(Arc(d, a0 - 0.22, 0.44, arc_center=p, color=C.orange, stroke_width=3.5))
        here = T("ты здесь", FS.label, C.blue).next_to(dot, RIGHT, buff=0.95)
        self.wait_until("meet")
        clock.clear_updaters()
        for c in wv:
            c.clear_updaters()
        self.play(FadeOut(wv), FadeOut(say), lines.animate.set_opacity(0.3), run_time=0.4)
        self.remove(clock)
        self.play(LaggedStart(*[Create(a) for a in arcs], lag_ratio=0.25), run_time=1.4)
        self.play_at(self.word("там", after="meet"), Flash(dot, color=C.blue, line_length=0.2, flash_radius=0.4),
                     FadeIn(here, shift=0.1 * LEFT), run_time=0.7)
        self.ph, self.rest = ph, VGroup(sats, stamps, lines, names, arcs, here)

    # ------------------------------------------------------------------------------------------- [pillars] [where] [when]
    def two_pillars(self):
        where, when = big_pillars()
        self.wait_until("pillars")
        self.play(FadeOut(self.rest), run_time=0.5)
        self.play(*[FadeIn(p, shift=0.6 * UP) for p in (where, when)], run_time=0.9)
        self.play_at("where", flash(where.stone, buff=0.12), Indicate(where.icon, color=C.yellow), run_time=0.9)
        self.play_at("when", flash(when.stone, buff=0.12), Indicate(when.icon, color=C.yellow), run_time=0.9)

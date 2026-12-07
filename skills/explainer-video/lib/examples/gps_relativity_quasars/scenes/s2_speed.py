"""First, time: the «когда» pillar with its crack; the satellite's atomic clock drifts 14 ms a year from the ground
clock: time on orbit really flows differently, two reasons, both Einstein's. Contribution 1, speed: the GPS orbit to
scale, v = 3,87 km/s, Δt/t = −v²/2c², the first rung −7,2 µs a day."""
from vkit.sync import SyncScene
from primitives.physics.orbit_globe import OrbitGlobe
from common import *


class S2Speed(SyncScene):
    SCENE_ID = "s2_speed"

    def construct(self):
        self.chapter(2, "Сначала время", card=False)
        self.opening()
        self.orbit()
        self.formula()
        self.rung()
        self.end()

    # ------------------------------------------------------------------------------- [time] .. [einstein]
    def opening(self):
        when = big_pillars()[1]
        when.crack()
        when.shift(8.4 * LEFT)                                # the «когда» pillar at the left (x −4.8)
        n14 = counter(14.1, fmt=lambda v: fmt(v, 1, sign=True), suffix="мс", color=C.yellow, size=FS.title) \
            .move_to([1.5, -0.1, 0])
        per = T("за год", FS.body, C.dim).next_to(n14, DOWN, buff=0.25)
        gain = lambda: 5.0 * n14.tracker.get_value()          # degrees the satellite clock runs ahead
        ground = clock_face(0.85, C.sky, 90).move_to([-1.6, -0.1, 0])
        sat = always_redraw(lambda: clock_face(0.85, C.orange, 90 - gain(), ghost=90 if gain() > 1 else None)
                            .move_to([4.6, -0.1, 0]))
        names = VGroup(T("на Земле", FS.body, C.sky).next_to(ground, UP, buff=0.3),
                       T("на спутнике", FS.body, C.orange).move_to([4.6, 1.2, 0]))
        align_baselines(list(names))
        ein = T("Эйнштейн ×2", FS.subtitle, C.orange).move_to([1.5, -2.2, 0])
        why = VGroup(pill("скорость", C.orange, FS.label), pill("гравитация", C.orange, FS.label)) \
            .arrange(RIGHT, buff=0.4).next_to(ein, DOWN, buff=0.35)
        self.play_at("time", FadeIn(when, shift=0.3 * UP), run_time=0.6)
        self.wait_until("atomic")
        self.play(FadeIn(ground), FadeIn(sat), FadeIn(names), FadeIn(per), flash(when.stone, buff=0.12), run_time=0.8)
        self.play(n14.count(run_time=self.until("real", -0.2)))
        sat.clear_updaters()
        self.play_at("real", flash(sat, buff=0.12), Indicate(sat[2], color=C.yellow), run_time=1.0)
        self.wait_until("einstein")
        self.play(FadeIn(ein, shift=0.1 * UP), run_time=0.6)
        self.play(LaggedStart(*[FadeIn(p, scale=0.8) for p in why], lag_ratio=0.3), run_time=0.8)
        self.opening_grp, self.why = VGroup(when, ground, sat, names, n14, per, ein), why

    # ------------------------------------------------------------------------------- [orbit] [speed]
    def orbit(self):
        self.g = g = OrbitGlobe(radius=0.62, orbit=2.58, center=[-3.7, -0.55, 0])     # 6 378 km : 26 560 km
        period = T("виток: 11 ч 58 мин", FS.label, C.orange).move_to([-3.7, -3.55, 0])
        self.play_at("orbit", flash(self.why[0], buff=0.08), run_time=0.7)
        self.play(FadeOut(self.opening_grp), FadeOut(self.why), self.headline("Вклад первый: скорость"), run_time=0.6)
        self.play(g.intro(), run_time=0.8)
        self.play(g.satellite("s", -45), g.altitude(180, "20 200 км"), run_time=0.7)
        self.play_at(self.word("полсуток", after="speed"), FadeIn(period, shift=0.1 * UP), run_time=0.5)
        self.play(g.orbit_move("s", 60), run_time=self.until(self.word("четыре", after="speed"), -0.1))
        self.play(g.velocity("s", "3,87 км/с", length=1.1), run_time=0.8)

    def formula(self):
        self.play_at("sr", self.headline("Движущиеся часы идут медленнее"), run_time=0.8)
        fb = formula_box(r"\frac{\Delta t}{t} = -\frac{v^2}{2c^2}", size=FS.body).move_to([2.4, 1.55, 0])
        self.play_at("formula", FadeIn(fb, shift=0.15 * UP), run_time=0.8)
        tiny = M(r"\approx -8{,}3\cdot 10^{-11}", size=FS.body, color=C.dim).next_to(fb, RIGHT, buff=0.25)
        self.play_at("tiny", FadeIn(tiny, shift=0.1 * UP), run_time=0.6)
        self.fb = VGroup(fb, tiny)

    def rung(self):
        self.wait_until("minus")
        ml = ladder(**CORNER)
        self.play(ml.intro(), ml.skeleton(), run_time=0.5)
        self.play(ml.show(0), run_time=1.0)

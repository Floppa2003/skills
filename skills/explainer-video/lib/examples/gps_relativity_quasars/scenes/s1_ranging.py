"""The system of equations and the phone's clock: d_i(x, y, z) = c·(t − t_i), three unknowns = three satellites; the
phone's quartz clock is off by ±10 ms -> the dot jumps 3 000 km on the continent; the clock
offset becomes the 4th unknown, a 4th satellite gives the 4th equation (4 = 4), the dot snaps back; the satellites
themselves may not err: 1 нс ≈ 30 см, atomic clocks. So the phone needs two things from the satellites: the exact
time and the exact position: the two cracked pillars of the intro come back."""
from vkit.sync import SyncScene
from common import *

ROW_Y = [1.75, 1.0, 0.25, -0.5]                      # one equation per satellite
SAT_X, EQ_X = -3.0, -2.35
LAND_C = np.array([2.1, -2.5, 0])                    # the continent panel (bottom right)
KM = 1.0 / 1000                                      # scene units per km on the continent
HOME = LAND_C + np.array([-1.9, 0.05, 0])            # where the phone really is


def eq(i, dt=False):
    """d_i(x, y, z) = c·(t [− Δt] − t_i): unknowns yellow, the phone's clock sky, the satellite's stamp orange."""
    parts = [f"d_{i}(", "x, y, z", r") = c\,(", "t", "-", *([r"\Delta t", "-"] if dt else []), f"t_{i}", ")"]
    m = M(*parts, size=FS.subtitle)
    for k, col in ((1, C.yellow), (3, C.sky), (len(parts) - 2, C.orange), *([(5, C.yellow)] if dt else [])):
        m[k].set_color(col)
    return m.move_to([EQ_X, 0, 0], aligned_edge=LEFT)


def continent():
    """A generic landmass: a wobbly closed curve, ~8 000 km across."""
    a = np.linspace(0, TAU, 60, endpoint=False)
    r = 1 + 0.08 * np.sin(3 * a + 0.5) + 0.06 * np.sin(5 * a + 1.3) + 0.04 * np.sin(9 * a)
    pts = [LAND_C + np.array([4.0 * k * np.cos(t), 1.05 * k * np.sin(t), 0]) for k, t in zip(r, a)]
    return VMobject().set_points_smoothly(pts + pts[:1]).set_stroke(C.sky, 2).set_fill(C.sky, 0.12)


class S1Ranging(SyncScene):
    SCENE_ID = "s1_ranging"

    def construct(self):
        self.chapter(1, "Система уравнений и часы телефона", card=False)
        self.equations()
        self.clock()
        self.fourth()
        self.atomic()
        self.two_pillars()
        self.end()

    def count_row(self, label, n, color):
        row = VGroup(T(label, FS.body, C.dim), T(str(n), FS.body, color)).arrange(RIGHT, buff=0.2)
        return row

    # ------------------------------------------------------------------------------------------- [task] .. [need3]
    def equations(self):
        self.ph = ph = PhoneMap(height=3.6).move_to([-5.3, -0.25, 0])
        self.sats = VGroup(*[sat_glyph(C.orange, 1.4).move_to([SAT_X, y, 0]) for y in ROW_Y])
        self.eqs = [eq(i + 1).set_y(y) for i, y in enumerate(ROW_Y)]
        self.play_at("task", FadeIn(ph, scale=0.95), run_time=0.6)
        self.wait_until("eq")
        self.play(FadeIn(self.sats[0], shift=0.2 * RIGHT), Write(self.eqs[0]), run_time=1.2)
        self.play_at("known", flash(self.sats[0], buff=0.1), run_time=0.9)
        un = self.count_row("неизвестных:", 3, C.yellow)
        neq = self.count_row("уравнений:", 1, C.orange)
        self.cnt = VGroup(un, neq).arrange(DOWN, buff=0.3, aligned_edge=LEFT).move_to([4.8, 1.35, 0])
        self.play_at("three", Indicate(self.eqs[0][1], color=C.yellow), FadeIn(un, shift=0.1 * LEFT), run_time=0.8)
        self.wait_until("need3")
        self.play(FadeIn(neq, shift=0.1 * LEFT), run_time=0.4)
        for k in (1, 2):
            n = self.count_row("уравнений:", k + 1, C.orange).move_to(neq, aligned_edge=LEFT)
            self.play(FadeIn(self.sats[k], shift=0.2 * RIGHT), FadeIn(self.eqs[k], shift=0.2 * RIGHT),
                      Transform(neq[1], n[1]), run_time=0.7)

    # ------------------------------------------------------------------------------------------- [catch] .. [jump]
    def clock(self):
        e1 = self.eqs[0]
        legend = VGroup(T("t — часы телефона", FS.label, C.sky), T("tᵢ — метка спутника", FS.label, C.orange)) \
            .arrange(DOWN, buff=0.18, aligned_edge=LEFT).move_to([5.0, 0.05, 0], aligned_edge=UP).align_to(self.cnt, LEFT)
        self.play_at("catch", Indicate(VGroup(*e1[3:]), color=C.yellow, scale_factor=1.1), run_time=0.8)
        self.wait_until("dt")
        self.play(flash(e1[3], C.sky, buff=0.06), FadeIn(legend[0], shift=0.1 * LEFT), run_time=0.8)
        self.play(flash(e1[-2], C.orange, buff=0.06), FadeIn(legend[1], shift=0.1 * LEFT), run_time=0.8)
        quartz = T("кварцевые часы", FS.small, C.sky).next_to(self.ph, UP, buff=0.15)
        self.play_at("quartz", flash(self.ph.clock, C.sky, buff=0.05), FadeIn(quartz, shift=0.1 * DOWN), run_time=0.8)
        sync = T("±10 мс", FS.subtitle, C.yellow).next_to(self.ph, DOWN, buff=0.3)
        self.play_at("ntp", FadeIn(sync, shift=0.1 * UP), run_time=0.7)

        land = continent()
        bar = VGroup(Line(ORIGIN, 1000 * KM * RIGHT, color=C.dim, stroke_width=3),
                     T("1 000 км", FS.tiny, C.dim)).arrange(DOWN, buff=0.1).move_to(LAND_C + [3.0, -1.0, 0])
        dot = VGroup(Circle(0.22, stroke_width=0).set_fill(C.blue, 0.25), Dot(radius=0.09, color=C.blue)).move_to(HOME)
        light = T("1 мс → 300 км", FS.label, C.text).next_to(legend, DOWN, buff=0.25, aligned_edge=LEFT)
        self.wait_until("ms")
        self.play(DrawBorderThenFill(land), FadeIn(bar), GrowFromCenter(dot), run_time=0.9)
        self.play(FadeIn(light, shift=0.1 * UP), run_time=0.5)
        far = HOME + 3000 * KM * RIGHT
        ghost = Circle(0.12, color=C.blue, stroke_width=2).move_to(HOME)
        arc = DashedLine(HOME, far, dash_length=0.1, color=C.yellow, stroke_width=2.5, buff=0.2)
        err = T("±3 000 км", FS.body, C.yellow).next_to(arc, UP, buff=0.15)
        self.wait_until("jump")
        self.add(ghost)
        self.play(dot.animate.move_to(far), Create(arc), run_time=0.8)
        self.play(FadeIn(err, shift=0.1 * UP), Wiggle(dot, scale_value=1.3), run_time=0.8)
        self.legend, self.quartz, self.sync = legend, quartz, sync
        self.land, self.bar, self.dot, self.light, self.ghost, self.arc, self.err = land, bar, dot, light, ghost, arc, err

    # ------------------------------------------------------------------------------------------- [trick] .. [solve]
    def fourth(self):
        un, neq = self.cnt
        self.play_at("trick", Indicate(self.cnt, color=C.yellow, scale_factor=1.05), run_time=0.8)
        new = [eq(i + 1, dt=True).set_y(y) for i, y in enumerate(ROW_Y)]
        self.wait_until("unknown")
        self.play(*[TransformMatchingTex(self.eqs[i], new[i]) for i in range(3)],
                  Transform(un[1], self.count_row("неизвестных:", 4, C.yellow).move_to(un, aligned_edge=LEFT)[1]),
                  run_time=1.0)
        self.eqs = new
        self.play_at("four", *[flash(VGroup(e[1], e[5]), buff=0.06) for e in new[:3]], run_time=1.0)
        self.wait_until("sat4")
        self.play(FadeIn(self.sats[3], shift=0.2 * RIGHT), FadeIn(new[3], shift=0.2 * RIGHT),
                  Transform(neq[1], self.count_row("уравнений:", 4, C.orange).move_to(neq, aligned_edge=LEFT)[1]),
                  run_time=0.8)
        eqn = M("4", "=", "4", size=FS.title, color=C.yellow).move_to(self.cnt)
        self.play(ReplacementTransform(VGroup(un[1], neq[1]), VGroup(eqn[0], eqn[2])), FadeOut(un[0]), FadeOut(neq[0]),
                  FadeIn(eqn[1]), run_time=0.8)
        self.wait_until("solve")
        back = M(r"< 1\ \text{мкс}", size=FS.subtitle, color=C.sky).move_to(self.sync)
        self.play(self.dot.animate.move_to(HOME), FadeOut(self.arc), FadeOut(self.err), FadeOut(self.ghost), run_time=0.8)
        self.play(Flash(self.dot, color=C.blue, line_length=0.15, flash_radius=0.35), FadeTransform(self.sync, back),
                  run_time=0.8)
        self.eqn = eqn

    # ------------------------------------------------------------------------------------------- [sats] [ns] [atomic]
    def atomic(self):
        self.wait_until("sats")
        self.play(FadeOut(VGroup(self.land, self.bar, self.dot, self.light)),
                  LaggedStart(*[flash(s, buff=0.08) for s in self.sats], lag_ratio=0.15), run_time=1.0)
        ns = approx_text("1 нс ≈ 30 см", FS.title, C.yellow).move_to(LAND_C + [0, 0.35, 0])
        self.play_at("ns", FadeIn(ns, shift=0.1 * UP), run_time=0.6)
        at = pill("атомные часы", C.orange, FS.body).next_to(ns, DOWN, buff=0.45)
        self.play_at("atomic", FadeIn(at, scale=0.8), *[Indicate(s, color=C.orange) for s in self.sats], run_time=0.8)

    # ------------------------------------------------------------------------------------------- [two] .. [order]
    def two_pillars(self):
        where, when = big_pillars()
        for _ in range(4):
            where.crack()                                    # as the hook left them
        when.crack()
        self.wait_until("two")
        self.play(*[FadeOut(m) for m in self.mobjects if m is not self.head], run_time=0.6)
        self.play(FadeIn(where, shift=0.4 * UP), FadeIn(when, shift=0.4 * UP), run_time=0.8)
        self.play_at(self.word("время", after="two"), flash(when.stone, buff=0.12), run_time=0.8)
        self.play_at(self.word("положение", after="two"), flash(where.stone, buff=0.12), run_time=0.8)
        self.play_at("pillars", Indicate(VGroup(where.icon, when.icon), color=C.yellow), run_time=0.8)
        self.play_at("shaky", *[Wiggle(p, scale_value=1.05, rotation_angle=0.03 * TAU) for p in (where, when)],
                     run_time=1.2)
        self.play_at("order", VGroup(where.icon, where.label).animate.set_opacity(0.4), flash(when.stone, buff=0.12),
                     run_time=0.8)

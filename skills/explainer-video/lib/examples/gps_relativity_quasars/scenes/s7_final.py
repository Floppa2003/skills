"""Finale «Ответ»: the two cracked pillars and the hook's tokens return at the top; each problem, in the hook's
order, flies down into a row and gets its fix (quasars, Einstein + the tuned oscillator, ground stations, the Earth's
frame with station velocities, the 4th satellite), and its crack in the pillar is mended; all of it collapses into
the blue dot on the phone. Punch line: the phone shrinks into a corner under a night sky; a sailing ship takes a sight on
three white stars with a sextant; the stars turn into quasars and the sight lines now come from the phone."""
from vkit.sync import SyncScene
from common import *

ROW_Y = [1.1 - 0.9 * i for i in range(5)]            # five answer rows under the band (row 5: the receiver's clock)
TOK_X, PAIR_DX, ARR_X, ICON_X, TEXT_X = -4.6, 0.45, (-3.55, -2.95), -2.45, -1.9
PHONE0, PHONE_H0 = np.array([0, -0.7, 0]), 4.0       # the phone of [dot]
NIGHT = [interpolate_color(ManimColor(C.bg), ManimColor(C.blue), k) for k in (0.05, 0.2)]   # night sky, top -> horizon
NAV = [np.array(p) for p in ([-2.4, 2.35, 0], [0.4, 2.85, 0], [2.7, 2.2, 0])]   # the three stars of the sight
PHONE_AT, PHONE_K = np.array([4.4, -1.55, 0]), 0.52   # where the phone ends up and its scale


def osc_icon():
    """The satellite's oscillator: a short orange sine wave."""
    return FunctionGraph(lambda x: 0.18 * np.sin(2 * TAU * x / 0.7), x_range=[-0.35, 0.35], color=C.orange,
                         stroke_width=3)


def stations_icon():
    """A small arc of the ground with three sky station dots."""
    arc = Arc(1.2, PI / 2 - 0.3, 0.6, color=C.sky, stroke_width=2.5).move_arc_center_to(1.2 * DOWN)
    return VGroup(arc, *[Dot(arc.point_from_proportion(p), 0.06, color=C.sky).shift(0.06 * UP)
                         for p in (0.15, 0.5, 0.85)]).move_to(ORIGIN)


def frame_icon():
    """The Earth's coordinate frame: a small sky globe with a grid."""
    return VGroup(Circle(0.3, color=C.sky, stroke_width=2.5).set_fill(C.sky, 0.15),
                  Ellipse(0.6, 0.2, color=C.sky, stroke_width=1.5), Ellipse(0.24, 0.6, color=C.sky, stroke_width=1.5))


class S7Final(SyncScene):
    SCENE_ID = "s7_final"

    def construct(self):
        self.chapter(7, "Ответ", card=False)
        self.answers()
        self.dot()
        self.sky()
        self.sailors()
        self.phone()
        self.end()

    def answer(self, y, icon, text, t2c=None):
        """Arrow + icon + label of one answer at height y (pieces, not shown yet)."""
        ar = Arrow([ARR_X[0], y, 0], [ARR_X[1], y, 0], buff=0, color=C.dim, stroke_width=3, tip_length=0.16,
                   max_tip_length_to_length_ratio=1)
        lab = T(text, FS.label, C.text, t2c=t2c or {})
        lab.move_to([TEXT_X, y, 0], aligned_edge=LEFT)
        return ar, VGroup(icon.move_to([ICON_X, y, 0]), lab)

    def ask(self, mark, toks, rows, ar, ans, word, mends):
        """On the mark: the band token(s) flash and fly down into the row, the arrow grows; on `word`: the answer
        fades in and the pillars' cracks are mended (the oldest first: the hook's order)."""
        self.wait_until(mark)
        self.play(*[flash(t, buff=0.08) for t in toks], *[ReplacementTransform(t.copy(), r) for t, r in zip(toks, rows)],
                  GrowArrow(ar), run_time=0.8)
        self.play_at(self.word(word, after=mark), FadeIn(ans, shift=0.15 * RIGHT), *[p.mend() for p in mends],
                     run_time=0.8)

    def answers(self):
        where, when = pillars()
        for _ in range(4):
            where.crack()                                    # the hook's cracks, already there
        when.crack()
        band = band_tokens()
        self.wait_until("back")
        self.play(FadeIn(VGroup(where, when)), LaggedStart(*[FadeIn(t, scale=0.8) for t in band], lag_ratio=0.12),
                  run_time=1.0)

        rows = band.copy()
        for r in rows:
            r.scale(0.6 / r.height if r.height > 0.6 else 1.0)
        for r, x, y in zip(rows, (TOK_X - PAIR_DX, TOK_X + PAIR_DX, TOK_X, TOK_X, TOK_X),
                           (ROW_Y[0], ROW_Y[0], ROW_Y[1], ROW_Y[2], ROW_Y[3])):
            r.move_to([x, y, 0])
        rx = clock_face(0.3, C.sky, 60).move_to([TOK_X, ROW_Y[4], 0])
        a1 = self.answer(ROW_Y[0], quasar(0.32), "квазары", {"квазары": C.purple})
        a2 = self.answer(ROW_Y[1], osc_icon(), "Эйнштейн ×2: генератор подкручен на Земле", {"Эйнштейн ×2": C.orange})
        a3 = self.answer(ROW_Y[2], stations_icon(), "наземные станции следят")
        a4 = self.answer(ROW_Y[3], frame_icon(), "сетка координат Земли + скорости станций")
        a5 = self.answer(ROW_Y[4], sat_glyph(C.orange, 0.85), "4-й спутник")
        self.ask("axis", band[:2], rows[:2], *a1, "поворот", [where, where])
        self.ask("clocks", [band[2]], [rows[2]], *a2, "это", [when])
        self.ask("sats", [band[3]], [rows[3]], *a3, "за", [where])
        self.ask("plates", [band[4]], [rows[4]], *a4, "сетку", [where])
        self.wait_until("cheap", -0.5)
        self.play(FadeIn(rx, shift=0.15 * RIGHT), run_time=0.5)
        self.ask("cheap", [rx], [], *a5, "поправляет", [])
        self.flying = [VGroup(rows[0], rows[1], *a1), *[VGroup(r, *a) for r, a in zip([rows[2], rows[3], rows[4], rx],
                                                                                         (a2, a3, a4, a5))], band]
        self.pillars = VGroup(where, when)

    def dot(self):
        self.ph = ph = PhoneMap(height=PHONE_H0).move_to(PHONE0)
        for m in self.flying:
            m.set_z_index(20)                                # they fly over the phone into its dot
        self.wait_until("dot")
        self.play(FadeIn(ph, scale=0.92, run_time=0.6),
                  LaggedStart(*[FadeOut(r, target_position=ph.dot_point(), scale=0.05) for r in self.flying],
                              lag_ratio=0.12, run_time=1.1))
        acc = T("± несколько метров", FS.body, C.sky).next_to(ph, DOWN, buff=0.25)
        self.play_at(self.word("точностью", after="dot"), Flash(ph.dot, color=C.blue, line_length=0.2, flash_radius=0.45),
                     *[flash(p.stone, C.sky, buff=0.08) for p in self.pillars], FadeIn(acc, shift=0.1 * UP), run_time=0.7)
        self.acc = acc

    # ------------------------------------------------------------------------------- punch line: sailors and quasars
    def sky(self):
        """The phone shrinks into the corner; the background turns into a night sky."""
        night = Rectangle(width=FW + 0.2, height=FH + 0.2, stroke_width=0).set_fill(NIGHT, 1) \
            .set_sheen_direction(DOWN).set_z_index(-5)       # a gradient: a flat fill fades in visible 8-bit steps
        rng = np.random.default_rng(5)
        pts = [p for p in rng.uniform([-6.6, -1.0, 0], [6.6, 3.45, 0], (90, 3))
               if min(np.linalg.norm(p - q) for q in NAV) > 0.45 and np.abs(p - PHONE_AT)[0] > 1.0]   # clear of the phone
        self.stars = VGroup(*[Dot(p, rng.uniform(0.012, 0.03), color=C.white).set_opacity(rng.uniform(0.3, 0.8))
                              for p in pts])
        self.wait_until("sky")
        self.play(FadeOut(self.acc), FadeOut(self.pillars), self.headline(None), run_time=0.6)
        self.play(self.ph.animate.scale(PHONE_K).move_to(PHONE_AT), FadeIn(night), FadeIn(self.stars, lag_ratio=0.01),
                  run_time=1.4)

    def nav_star(self, p):
        """A bright white star: a small four-point sparkle with a soft glow."""
        glow = Circle(0.2, stroke_width=0).set_fill(C.white, 0.12)
        spark = Star(4, outer_radius=0.16, inner_radius=0.045, stroke_width=0).set_fill(C.white, 1)
        return VGroup(glow, spark).move_to(p)

    def ship(self):
        """A simple sailing-ship silhouette on a calm sea, a navigator's sextant raised at the stern."""
        hull = Polygon([-1.5, 0, 0], [1.6, 0, 0], [1.1, -0.5, 0], [-1.15, -0.5, 0], stroke_width=0).set_fill(C.sand, 1)
        mast = Line([0.1, 0, 0], [0.1, 2.3, 0], color=C.sand, stroke_width=4)
        sails = VGroup(Polygon([0.15, 2.2, 0], [0.15, 0.35, 0], [1.25, 0.35, 0], stroke_width=0),
                       Polygon([0.05, 2.0, 0], [0.05, 0.45, 0], [-1.0, 0.45, 0], stroke_width=0)).set_fill(C.text, 0.85)
        sea = VMobject().set_points_smoothly([[x, -0.45 + 0.06 * np.sin(3 * x), 0] for x in np.linspace(-2.3, 2.3, 30)]) \
            .set_stroke(C.sky, 2.5, opacity=0.7)
        eye = np.array([-1.2, 0.35, 0])
        sext = VGroup(AnnularSector(0.0, 0.42, PI / 3, PI / 6, stroke_width=0).set_fill(C.yellow, 0.35),
                      Arc(0.42, PI / 6, PI / 3, color=C.yellow, stroke_width=3),
                      Line(ORIGIN, 0.42 * np.array([np.cos(PI / 3), np.sin(PI / 3), 0]), color=C.yellow, stroke_width=3))
        sext.shift(eye - sext[2].get_start())
        g = VGroup(sea, hull, mast, sails, sext).move_to([-4.3, -2.2, 0])
        g.eye = sext[2].get_start()
        return g

    def sailors(self):
        self.navs = [self.nav_star(p) for p in NAV]
        self.boat = self.ship()
        self.sight = VGroup(*[DashedLine(self.boat.eye, p, dash_length=0.12, color=C.white, stroke_width=2,
                                         buff=0.25).set_opacity(0.75) for p in NAV])
        self.wait_until("sailors")
        self.play(FadeIn(self.boat, shift=0.2 * RIGHT), LaggedStart(*[FadeIn(n, scale=0.4) for n in self.navs],
                                                                      lag_ratio=0.2), run_time=0.9)
        self.play(LaggedStart(*[Create(l) for l in self.sight], lag_ratio=0.2), run_time=min(1.2, self.until("phone", -0.1)))

    def phone(self):
        top = self.ph.get_top() + 0.1 * UP
        self.wait_until("phone")
        self.play(self.boat.animate.set_opacity(0.3), self.sight.animate.set_opacity(0.2),
                  Indicate(self.ph, color=C.sky, scale_factor=1.08), run_time=1.0)
        qs = [quasar(0.42).move_to(p) for p in NAV]
        lines = VGroup(*[DashedLine(top, p, dash_length=0.12, color=C.purple, stroke_width=2.5, buff=0.3) for p in NAV])
        name = T("квазары", FS.body, C.purple).next_to(qs[0], LEFT, buff=0.3)
        self.wait_until("quasars")                           # «Только его звёзды»: the stars light up for the phone
        self.play(FadeOut(self.sight), *[Indicate(n, color=C.white, scale_factor=1.3) for n in self.navs], run_time=0.7)
        self.play_at(self.word("квазары", after="quasars"), *[ReplacementTransform(n, q) for n, q in zip(self.navs, qs)],
                     run_time=0.9)
        self.play(LaggedStart(*[Create(l) for l in lines], lag_ratio=0.2), FadeIn(name, shift=0.1 * RIGHT),
                  run_time=1.0)

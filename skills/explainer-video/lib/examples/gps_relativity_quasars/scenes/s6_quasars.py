"""Quasars: a fixed far source, two telescopes record its noise, the delay from cross-correlation, the geometry
τ = B·cos θ / c, many baselines -> station positions and the Earth's turn, the catalogue and the common frame."""
from vkit.sync import SyncScene
from primitives.physics.wavefront_baseline import WavefrontBaseline
from primitives.physics.orbit_globe import OrbitGlobe
from primitives.charts.xcorr_align import XcorrAlign
from primitives.diagrams.cards import card
from primitives.story.fades import fade_to
from common import *

DT, LAG = 0.05, 6.0                                  # illustrative: samples every 0.05 ms, telescope 2 hears 6 ms later


def noise():
    rng = np.random.default_rng(7)
    a = rng.normal(0, 1, 2000)
    return a, np.roll(a, int(LAG / DT)) + rng.normal(0, 0.35, 2000)


def strip(s, k, x, y, w=3.2, h=0.5, col=C.grey):
    seg = s[k:k + 160]
    return VMobject().set_points_as_corners([[x - w / 2 + w * i / 159, y + h * v / 4, 0] for i, v in enumerate(seg)]) \
        .set_stroke(col, 1.8)


class S6Quasars(SyncScene):
    SCENE_ID = "s6_quasars"

    def construct(self):
        self.chapter(6, "Квазары", card=False)
        self.source()
        self.telescopes()
        self.delay()
        self.geometry()
        self.earth()
        self.system()
        self.end()

    # ------------------------------------------------------------------------------------------- A. the source
    def source(self):
        rng = np.random.default_rng(3)
        pts = [p for p in rng.uniform([-6.4, -3.4, 0], [6.4, 2.25, 0], (70, 3)) if not (abs(p[0]) < 3.0 and -1.6 < p[1] < 2.5)]
        stars = VGroup(*[Dot(p, rng.uniform(0.02, 0.045), color=C.dim).set_opacity(rng.uniform(0.4, 0.9)) for p in pts])
        q = quasar(0.75).move_to([0, 0.4, 0])
        lab = VGroup(T("ядро далёкой галактики", FS.body, C.purple),
                     T("миллиарды световых лет", FS.label, C.dim)).arrange(DOWN, buff=0.15).next_to(q, DOWN, buff=0.4)
        self.wait_until("quasar")
        self.play(FadeIn(stars, lag_ratio=0.02), FadeIn(q, scale=0.5), run_time=1.0)
        self.play(FadeIn(lab, shift=0.1 * UP), run_time=0.6)
        drift = [rng.normal(0, 0.18, 3) * [1, 1, 0] for _ in stars]
        mark = pill("неподвижная метка", C.purple, FS.small).next_to(q, UP, buff=0.35)
        self.wait_until("fixed")
        self.play(*[s.animate.shift(d) for s, d in zip(stars, drift)], FadeIn(mark), run_time=2.4)
        self.a_grp = VGroup(stars, q, lab, mark)

    # ------------------------------------------------------------------------------------------- B. two telescopes
    def telescopes(self):
        self.wb = wb = WavefrontBaseline(x1=-4.2, x2=3.8, y=-0.7, angle=118, src_dist=3.7)
        self.wait_until("two")
        self.play(FadeOut(self.a_grp), self.headline(None), run_time=0.5)          # the source sits in the heading row
        self.play(wb.intro("телескоп 1", "телескоп 2"), run_time=0.8)
        self.play(wb.source("квазар"), run_time=0.8)
        a, b = self.na, self.nb = noise()
        k = ValueTracker(0.0)
        s1 = always_redraw(lambda: strip(a, int(k.get_value()), -4.2, -2.55))
        s2 = always_redraw(lambda: strip(b, int(k.get_value()), 3.8, -2.55))
        k.add_updater(lambda m, dt: m.set_value((m.get_value() + 60 * dt) % 1700))
        self.wait_until("noise")
        self.add(k)
        self.play(FadeIn(s1), FadeIn(s2), run_time=0.6)
        masers = VGroup(pill("H-мазер", C.sky, FS.tiny).next_to([-2.6, -2.55, 0], RIGHT, buff=0.2),
                        pill("H-мазер", C.sky, FS.tiny).next_to([2.2, -2.55, 0], LEFT, buff=0.2))
        self.play_at("maser", FadeIn(masers, shift=0.1 * UP), run_time=0.6)
        self.wait_until("front")
        self.play(wb.wave(run_time=2.6))
        self.play(wb.extra("c·τ"), run_time=0.6)
        self.b_extra = VGroup(s1, s2, masers)

    # ------------------------------------------------------------------------------------------- the delay
    def delay(self):
        xa = XcorrAlign(self.na, self.nb, dt=DT, names=("телескоп 1", "телескоп 2"), colors=(C.sky, C.sky),
                        lags=(-10, 10), window=(15, 85), unit="мс", x=0.6, y=0.3, width=10.4, strip_h=0.9,
                        ticks=[-10, -5, 0, 5, 10], lag_label="сдвиг")
        self.wait_until("slide")
        for m in self.b_extra[:2]:                            # stop the scrolling: a redraw would undo the fade
            m.clear_updaters()
        self.play(fade_to(self.wb, 0), FadeOut(self.b_extra), run_time=0.5)
        self.play(xa.intro(), run_time=0.8)
        self.play(xa.slide(-10), run_time=0.4)
        self.play(xa.slide(10), run_time=2.4)
        self.play(xa.slide(xa.best), run_time=0.6)
        self.play(xa.peak("задержка τ"), run_time=0.6)
        ps = approx_text("точность: несколько пикосекунд ≈ миллиметры пути света", FS.body, C.yellow).move_to([0, -3.35, 0])
        self.play_at("ps", FadeIn(ps, shift=0.1 * UP), run_time=0.7)
        self.xa = VGroup(xa, ps)

    # ------------------------------------------------------------------------------------------- geometry
    def geometry(self):
        wb = self.wb
        fb = formula_box(r"\tau = \frac{B\cos\theta}{c}").move_to([5.3, 2.75, 0])
        self.wait_until("geometry")
        self.play(FadeOut(self.xa), run_time=0.5)
        self.play(fade_to(wb, 1), run_time=0.7)
        self.play(wb.triangle("B"), FadeIn(fb, shift=0.15 * UP), run_time=0.9)
        self.c_grp = VGroup(wb, fb)

    # ------------------------------------------------------------------------------------------- many baselines
    def earth(self):
        g = self.g = OrbitGlobe(radius=2.45, grid=True, center=[-3.1, -0.55, 0])
        st = [(50, 10), (42, -62), (-25, 28), (18, -18), (-35, -52), (64, 42)]
        pairs = [(0, 1), (0, 2), (1, 3), (2, 4), (3, 5), (0, 5), (1, 4), (2, 3)]
        qs = VGroup(*[quasar(0.32).move_to(p) for p in ([2.6, 1.6, 0], [4.3, 1.75, 0], [6.0, 1.5, 0])])
        self.wait_until("many")
        self.play(FadeOut(self.c_grp), self.headline("Много телескопов, много квазаров"), run_time=0.5)
        self.play(g.intro(), *[g.station(str(i), la, lo) for i, (la, lo) in enumerate(st)], FadeIn(qs, lag_ratio=0.2),
                  run_time=0.9)
        dots = [g.stations[str(i)][0] for i in range(len(st))]

        def base(i, j, col=C.text, w=1.5):
            return always_redraw(lambda: Line(dots[i].get_center(), dots[j].get_center(), color=col,
                                              stroke_width=w).set_opacity(0.7 * g.earth.get_stroke_opacity()))
        self.lines = VGroup(*[base(i, j) for i, j in pairs[1:]])
        self.key = base(0, 1)
        self.play(Create(self.key), *[Create(m) for m in self.lines], run_time=0.8)
        rows = [text_block(s, FS.body, c, LEFT).move_to([0.05, y, 0], aligned_edge=LEFT) for s, c, y in
                (("положения станций: до мм", C.text, 0.7), ("Европа — Сев. Америка:\n+17 мм в год", C.yellow, -0.45),
                 ("поворот Земли — день за днём", C.text, -1.7))]
        self.play_at("stations", FadeIn(rows[0], shift=0.1 * LEFT), run_time=0.6)
        self.wait_until("drift")
        self.remove(self.key)
        self.key = base(0, 1, C.yellow, 4)
        self.add(self.key)
        self.play(Indicate(dots[0], color=C.yellow), Indicate(dots[1], color=C.yellow),
                  FadeIn(rows[1], shift=0.1 * LEFT), run_time=0.8)
        self.wait_until("rotation")
        self.play(g.spin(25), FadeIn(rows[2], shift=0.1 * LEFT), run_time=2.5, rate_func=smooth)
        self.d_grp = VGroup(g, qs, self.lines, self.key, *rows)

    # ------------------------------------------------------------------------------------------- the system
    def system(self):
        rng = np.random.default_rng(11)
        v = rng.normal(size=(4536, 3))
        v /= np.linalg.norm(v, axis=1)[:, None]
        lat, lon = np.arcsin(v[:, 2]), np.arctan2(v[:, 1], v[:, 0])           # Hammer projection of the sky
        den = np.sqrt(1 + np.cos(lat) * np.cos(lon / 2))
        x, y = 5.2 * np.cos(lat) * np.sin(lon / 2) / den, 2.55 * np.sin(lat) / den
        pts = np.c_[x, y - 0.45, np.zeros_like(x)]
        rim = Ellipse(2 * 5.2, 2 * 2.55, color=C.faint, stroke_width=2).move_to([0, -0.45, 0])
        faint = VMobject(stroke_width=0).set_fill(C.dim, 0.8)           # one mobject for 4 233 tiny squares
        for p in pts[303:]:
            faint.start_new_path(p + [-0.012, -0.012, 0])
            faint.add_points_as_corners([p + [0.012, -0.012, 0], p + [0.012, 0.012, 0], p + [-0.012, 0.012, 0],
                                         p + [-0.012, -0.012, 0]])
        bright = VGroup(*[Dot(p, 0.035, color=C.purple) for p in pts[:303]])

        tagm = pill("схема", C.dim, FS.small).move_to([5.6, -3.3, 0])
        self.wait_until("catalog")
        self.play(FadeOut(self.d_grp), run_time=0.5)
        self.play(Create(rim), FadeIn(faint), FadeIn(bright, lag_ratio=0.002), self.headline("Каталог: 4536 квазаров, из них 303 опорных"),
                  FadeIn(tagm), run_time=1.2)
        self.sky = VGroup(rim, faint, bright, tagm)

        c1 = card([T("радиотелескопы", FS.label), T("+ другие методы", FS.label, C.dim)], C.sky, w=3.7, h=1.5)
        c2 = card([T("общая сетка", FS.label), T("координат Земли", FS.label)], C.text, w=3.7, h=1.5)
        c3 = card([T("станции слежения", FS.label), T("орбиты спутников", FS.label, C.orange)], C.orange, w=3.7, h=1.5)
        row = VGroup(c1, c2, c3).arrange(RIGHT, buff=0.75).move_to([0, -0.9, 0])
        ar = VGroup(*[arrow(a.get_right(), b.get_left(), C.dim) for a, b in ((c1, c2), (c2, c3))])
        q = quasar(0.45).move_to([c2.get_x(), 1.45, 0])
        turn = arrow(q.get_bottom() + 0.15 * DOWN, c2.get_top() + 0.1 * UP, C.purple)
        tl = T("поворот в пространстве", FS.label, C.purple).next_to(q, RIGHT, buff=0.4)
        self.wait_until("iers")
        self.play(FadeOut(self.sky), self.headline("От квазаров до орбит GPS"), run_time=0.5)
        self.play(FadeIn(c1, shift=0.1 * UP), run_time=0.6)
        self.play_at(self.word("сетку", after="iers"), GrowArrow(ar[0]), FadeIn(c2, shift=0.1 * UP), run_time=0.7)
        self.play_at(self.word("станции", after="iers"), GrowArrow(ar[1]), FadeIn(c3, shift=0.1 * UP), run_time=0.7)
        self.play_at(self.word("квазары", after="iers"), FadeIn(q, scale=0.6), GrowArrow(turn), FadeIn(tl),
                     run_time=0.8)

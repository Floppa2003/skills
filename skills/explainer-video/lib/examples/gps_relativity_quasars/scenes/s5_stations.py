"""Who tracks the satellites: ground stations measure them, the control centre computes the orbits and uploads them,
the satellite broadcasts its orbit. Then: where are the stations themselves? They ride on the Earth, which turns
unevenly, wobbles its axis and moves its plates: the hook's fact icons on the «где» pillar blink -> a fixed anchor is
needed: quasars."""
from vkit.sync import SyncScene
from primitives.physics.orbit_globe import OrbitGlobe
from primitives.diagrams.cards import card
from common import *

RATE = 3.0                                          # globe turn, degrees per second of film
ST = {"a": (40, -60), "b": (12, -28), "c": (-22, 12), "d": (34, 24), "e": (-8, 52), "f": (58, 2)}   # illustrative


class S5Stations(SyncScene):
    SCENE_ID = "s5_stations"

    def construct(self):
        self.chapter(5, "Кто следит за спутниками", card=False)
        self.tracking()
        self.upload()
        self.earth_moves()
        self.where()
        self.end()

    # ------------------------------------------------------------------------------- A. the satellite does not know
    def tracking(self):
        self.g = g = OrbitGlobe(radius=1.95, orbit=2.7, grid=True, center=[-2.9, -0.6, 0])
        self.wait_until("second")
        self.play(g.intro(), g.satellite("s", 58), run_time=1.0)
        self.q = qbadge().next_to(g.sats["s"], RIGHT, buff=0.2)
        self.play_at("blind", FadeIn(self.q, scale=0.6), run_time=0.5)
        self.wait_until("stations")
        self.play(*[g.station(k, la, lo, color=C.sky) for k, (la, lo) in ST.items()], run_time=0.8)
        sat = g.sats["s"][0].get_center()
        self.trk = VGroup(*[DashedLine(g.stations[k][0].get_center(), sat, dash_length=0.1, color=C.sky,
                                       stroke_width=2) for k in ("a", "b", "d")])
        self.n = approx_text("≈ 15 станций слежения", FS.body, C.sky).move_to([3.7, 1.95, 0])
        self.play(LaggedStart(*[Create(t) for t in self.trk], lag_ratio=0.25), FadeIn(self.n, shift=0.1 * LEFT),
                  run_time=1.0)

    # ------------------------------------------------------------------------------- B. compute and upload
    def upload(self):
        g = self.g
        cc = card([icon("office", 0.6, C.text), T("центр управления", FS.body), T("считает орбиты", FS.label, C.dim)],
                  C.text, w=4.2, h=2.0).move_to([3.7, 0.0, 0])
        feeds = VGroup(*[arrow(g.stations[k][0].get_center() + 0.12 * RIGHT, cc.get_left() + dy * UP, C.dim)
                         for k, dy in (("d", 0.35), ("e", -0.35))])
        self.wait_until("compute")
        self.play(FadeIn(cc, shift=0.15 * LEFT), LaggedStart(*[GrowArrow(a) for a in feeds], lag_ratio=0.3),
                  run_time=0.9)
        sat = g.sats["s"][0].get_center()
        up = arrow(cc.get_corner(UL) + 0.3 * RIGHT, sat + 0.25 * RIGHT + 0.1 * DOWN, C.orange, width=3.5)
        lab = T("орбита", FS.label, C.orange).next_to(up.get_center(), DOWN, buff=0.2).shift(0.35 * RIGHT)
        dot = Dot(up.get_start(), 0.1, color=C.orange)
        self.wait_until("upload")
        self.play(GrowArrow(up), FadeIn(lab), FadeOut(self.q), run_time=0.7)
        self.play(MoveAlongPath(dot, Line(up.get_start(), up.get_end())), run_time=0.6)
        self.remove(dot)
        eph = pill("эфемериды в каждом сигнале", C.orange, FS.label).move_to(self.n)
        self.wait_until("broadcast")
        self.play(FadeOut(up), FadeOut(lab), FadeOut(self.n), FadeIn(eph, shift=0.1 * DOWN), run_time=0.5)
        self.play(*[g.pulse("s", to=g.stations[k][0].get_center(), path=False) for k in ("a", "c", "f")], run_time=1.0)
        self.part_b = VGroup(cc, feeds, eph, self.trk)

    # ------------------------------------------------------------------------------- C. the Earth moves
    def earth_moves(self):
        g = self.g
        self.wait_until("but")
        self.play(FadeOut(self.part_b), self.headline("А где сами станции?"), run_time=0.8)
        g.phase.add_updater(lambda m, dt: m.increment_value(RATE * dt))
        self.wait_until("spin")
        self.add(g.phase)
        self.play(g.orbit_move("s", 25), run_time=self.until("earth", -0.1))
        where = pillars()[0]
        for _ in range(4):
            where.crack()                                    # as the hook left it
        tk = band_tokens()
        toks = VGroup(tk[0], tk[1], tk[4])                   # axis, day, plates (the satellite token is this chapter)
        grp = VGroup(where, toks)
        for t, x in zip(toks, (-4.85, -3.85, -2.85)):
            t.set_x(x)
        grp.scale(1.5).move_to([3.6, 0.0, 0])
        self.play(FadeIn(grp, shift=0.2 * LEFT), run_time=0.6)
        for t, w in ((toks[1], "неровно"), (toks[0], "осью"), (toks[2], "континенты")):
            self.play_at(self.word(w, after="earth"), Indicate(t, color=C.yellow, scale_factor=1.25),
                         flash(where.stone, buff=0.08, run_time=0.6), run_time=0.7)
        self.rows = grp

    # ------------------------------------------------------------------------------- D. a fixed anchor
    def where(self):
        g = self.g
        self.wait_until("where")
        ph = g.phase.get_value() + RATE * 0.7                       # two stations on the visible side after the fade
        self.play(FadeOut(self.rows), g.clear_over(), g.station("p", 44, -ph - 45, color=C.sky),
                  g.station("q", 50, -ph + 5, color=C.sky), run_time=0.7)
        a, b = g.stations["p"][0], g.stations["q"][0]
        k = g.earth.get_stroke_opacity                       # redraws follow the globe's fade (end of the chapter)
        link = always_redraw(lambda: DashedLine(a.get_center(), b.get_center(), dash_length=0.1, color=C.yellow,
                                                stroke_width=2.5).set_opacity(k()))
        mark = qbadge()                                      # a badge: the grid under it stays clear
        qm = always_redraw(lambda: mark.copy().next_to(link, UP, buff=0.08).set_opacity(k()))
        self.play(Create(link), FadeIn(qm), run_time=0.6)
        q = quasar(0.55).move_to([4.4, 1.2, 0])
        lab = T("неподвижная опора", FS.body, C.purple).next_to(q, DOWN, buff=0.45)
        ray = DashedLine(q.get_center(), g.c + 2.1 * normalize(q.get_center() - g.c), dash_length=0.14,
                         color=C.purple, stroke_width=2.5, buff=0.4)
        self.wait_until("anchor")
        self.play(FadeIn(q, scale=0.6), Create(ray), run_time=0.8)
        self.play(FadeIn(lab, shift=0.1 * UP), run_time=0.5)

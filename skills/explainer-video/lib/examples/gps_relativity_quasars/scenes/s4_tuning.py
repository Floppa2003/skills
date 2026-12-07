"""The factory offset (the +38,6 µs a day from s3 as the reason): the oscillator should give 10,23 MHz on orbit, so on the ground it is set 0,0046 Hz lower."""
from vkit.sync import SyncScene
from common import *

class S4Tuning(SyncScene):
    SCENE_ID = "s4_tuning"

    def construct(self):
        self.chapter(4, "Заводская поправка", card=False)
        self.factory()
        self.end()

    def factory(self):
        rows, x_lab, x_num = [], -1.9, -1.4
        for i, (lab, num, col) in enumerate((("нужно на орбите", "10,23000000000", C.orange),
                                             ("настраивают на Земле", "10,22999999543", C.text),
                                             ("на орбите", "10,23000000000", C.orange))):
            y = 1.1 - 1.35 * i
            n = TT(num, FS.subtitle, col).move_to([x_num, y, 0], aligned_edge=LEFT)
            u = T("МГц", FS.body, C.dim).next_to(n, RIGHT, buff=0.3)
            rows.append(VGroup(T(lab, FS.label, C.dim).move_to([x_lab, y, 0], aligned_edge=RIGHT), n, u))
        rows[1][1][4:].set_color(C.yellow)
        hz = T("−0,0046 Гц", FS.label, C.yellow).next_to(rows[1][2], DOWN, buff=0.2, aligned_edge=RIGHT)
        rec = M(r"+38{,}6", r"\ \text{мкс/сут}", size=FS.title, color=C.yellow)
        rec[1].set_color(C.dim)
        self.play_at("fix", FadeIn(rec, scale=0.9), run_time=0.7)
        self.play_at("osc", rec.animate.scale(0.6).move_to([0, -3.0, 0]), FadeIn(rows[0], shift=0.1 * UP),
                     run_time=0.7)
        self.wait_until("tuned")
        self.play(FadeIn(rows[1], shift=0.6 * DOWN), run_time=0.9)
        self.play(FadeIn(hz, shift=0.1 * UP), run_time=0.5)
        sat = sat_glyph(C.orange, 1.4).next_to(rows[2][0], LEFT, buff=0.4)
        ok = icon("check", 0.6, C.sky).next_to(rows[2][2], RIGHT, buff=0.4)
        self.wait_until("orbit")
        self.play(FadeIn(rows[2], shift=0.6 * DOWN), FadeIn(sat, shift=0.3 * UP), run_time=0.9)
        self.play(FadeIn(ok, scale=0.7), run_time=0.5)

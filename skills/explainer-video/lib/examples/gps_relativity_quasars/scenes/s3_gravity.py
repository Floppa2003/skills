"""Contribution 2, gravity: the well, two clocks at two depths, Δt/t ≈ GM/c²(1/R − 1/r), the rung +45,8, ×6,3;
then the sum: 45,8 − 7,2 = 38,6 µs a day (the third rung), ≈ 14 ms a year."""
from vkit.sync import SyncScene
from primitives.physics.gravity_well import GravityWell
from common import *


class S3Gravity(SyncScene):
    SCENE_ID = "s3_gravity"

    def construct(self):
        self.chapter(3, "Вклад второй: гравитация", card=False)
        self.well()
        self.formula()
        self.rung()
        self.total()
        self.end()

    def well(self):
        self.gw = gw = GravityWell(x_range=(1, 5), width=6.2, height=4.0, x=-2.6, y=-0.75,
                                   ticks=[(1, "Земля"), (4.16, "орбита")], x_label="расстояние от центра Земли")
        self.wait_until("gr")
        self.play(self.headline("Глубже в поле — время медленнее"), gw.intro(), run_time=1.2)
        self.wait_until("deep")
        self.play(gw.clock("g", 1.0, "мы", C.sky, side=LEFT), gw.clock("s", 4.16, "спутник", C.orange), run_time=0.8)
        self.play(gw.gap("g", "s", "разница\nпотенциалов"), run_time=0.9)
        self.play(gw.tick({"g": 1.0, "s": 1.3}, run_time=self.until("formula", -0.1)))

    def formula(self):
        fb = formula_box(r"\frac{\Delta t}{t} \approx \frac{GM}{c^2}\Bigl(\frac{1}{R}-\frac{1}{r}\Bigr)",
                         size=FS.body).move_to([3.6, 1.5, 0])
        self.play_at("formula", FadeIn(fb, shift=0.15 * UP), run_time=0.8)
        self.fb = fb

    def rung(self):
        ml = ladder(**CORNER)
        self.wait_until("plus")
        self.play(ml.intro(), ml.skeleton(), ml.show(0), run_time=0.6)
        self.play(ml.show(1), run_time=1.3)
        x6 = T("×6,3", FS.subtitle, C.yellow).next_to(ml.bar[ml.main[1]], RIGHT, buff=0.5)
        self.play_at("bigger", FadeIn(x6, scale=0.8), run_time=0.6)
        self.ml, self.x6 = ml, x6

    def total(self):
        eq = M(r"45{,}8 - 7{,}2 = 38{,}6", r"\ \text{мкс/сут}", size=FS.body).move_to(self.fb)
        eq[1].set_color(C.dim)
        yr = approx_text("≈ 14 мс за год", FS.body, C.yellow).next_to(eq, DOWN, buff=0.3)
        self.wait_until("sum")
        self.play(FadeOut(self.fb), FadeOut(self.x6), self.headline("Итог"), FadeIn(eq, shift=0.1 * UP), run_time=0.8)
        self.play_at("net", self.ml.show(2), run_time=1.3)
        self.play_at("year", FadeIn(yr, shift=0.1 * UP), run_time=0.6)

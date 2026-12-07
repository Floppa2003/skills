"""Gravity well: the potential −1/r outside a planet, clocks sitting at two depths, the gap between their levels.

    from primitives.physics.gravity_well import GravityWell
    gw = GravityWell(x_range=(1, 5), ticks=[(1, "surface"), (4.16, "orbit")], x_label="distance from the centre")
    self.play(gw.intro())
    self.play(gw.clock("ground", 1.0, "ground", C.sky), gw.clock("sat", 4.16, "satellite", C.orange))
    self.play(gw.gap("ground", "sat", "potential difference"))
    self.play(gw.tick({"ground": 1.0, "sat": 1.3}, run_time=3))     # hands turn at different rates

x = distance in planet radii (1 = the surface); the curve is the potential −1/x (no y numbers: a sketch of the
shape). Clocks sit just above the curve at their x; gap(a, b) draws a dashed level from clock a and a double arrow
up to clock b's level, with its label beside it. Parts: .axis, .curve, .clocks[key] (VGroup(face, hand, label)),
.over. Colours by the caller (the user is red-green colour-blind: deep / high by position, not by colour).

Source: new, for the GPS / relativity reference example (2026-11-12).
"""
from primitives.core.look import *


class GravityWell(VGroup):
    def __init__(self, x_range=(1, 5), width=9.0, height=4.2, x=0.0, y=-0.4, ticks=((1, "R"),), x_label="",
                 y_label="", color=C.sky):
        super().__init__()
        self.x0, self.x1, self.W, self.H, self.o = *x_range, width, height, np.array([x - width / 2, y - height / 2, 0])
        self.axis = VGroup(Line(self.o, self.o + width * RIGHT).set_stroke(C.dim, 2))
        for v, s in ticks:
            p = self.p(v, None)
            self.axis.add(Line(p, p + 0.12 * DOWN).set_stroke(C.dim, 2), T(s, FS.label, C.dim).next_to(p, DOWN, buff=0.2))
        if x_label:
            self.axis.add(T(x_label, FS.label, C.dim).next_to(self.o + width * RIGHT, DOWN, buff=0.6).align_to(
                self.o + width * RIGHT, RIGHT))
        if y_label:
            self.axis.add(T(y_label, FS.label, C.dim).next_to(self.o + height * UP, RIGHT, buff=0.1))
        xs = np.linspace(self.x0, self.x1, 200)
        self.curve = VMobject().set_points_smoothly([self.p(v) for v in xs]).set_stroke(color, 4)
        self.clocks, self.over = {}, VGroup()
        self.add(self.axis, self.curve, self.over)

    def p(self, v, phi=0):
        """Scene point at x = v (planet radii) on the curve (phi=None: on the axis)."""
        u = (v - self.x0) / (self.x1 - self.x0) * self.W
        if phi is None:
            return self.o + u * RIGHT
        lo, hi = -1 / self.x0, -1 / self.x1
        return self.o + u * RIGHT + (0.08 + 0.84 * (-1 / v - lo) / (hi - lo)) * self.H * UP

    def intro(self, run_time=1.2):
        return intro_step(self, FadeIn(self.axis), Create(self.curve), lag_ratio=0.4, run_time=run_time)

    def clock(self, key, v, label="", color=C.text, side=UP, run_time=0.6):
        """A clock face sitting on the curve at x = v, label beside it (side=UP | LEFT | RIGHT)."""
        c = self.p(v) + 0.42 * UP
        face = Circle(0.3, color=color, stroke_width=3).set_fill(C.bg, 1).move_to(c)
        ticks = VGroup(*[Line(c + 0.22 * d, c + 0.28 * d).set_stroke(color, 2) for d in (UP, DOWN, LEFT, RIGHT)])
        hand = Line(c, c + 0.22 * UP).set_stroke(color, 3)
        g = VGroup(VGroup(face, ticks), hand)
        if label:
            g.add(halo(T(label, FS.label, color)).next_to(face, side, buff=0.15))
        self.clocks[key] = g
        return step(self, into(self.over, FadeIn(g, scale=0.7), g), run_time=run_time)

    def gap(self, a, b, label="", color=C.yellow, run_time=0.9):
        """Dashed level from clock a's face across to clock b, double arrow up to b's level, label beside."""
        pa, pb = self.clocks[a][0].get_center(), self.clocks[b][0].get_center()
        x = pb[0] + 0.55
        lvl = DashedLine([pa[0] + 0.35, pa[1], 0], [x + 0.2, pa[1], 0], dash_length=0.1).set_stroke(color, 2)
        ar = DoubleArrow([x, pa[1], 0], [x, pb[1], 0], buff=0, tip_length=0.15).set_stroke(color, 2.5).set_fill(color)
        g = VGroup(lvl, ar)
        if label:
            g.add(halo(T(label, FS.label, color)).next_to(ar, RIGHT, buff=0.15))
        return step(self, into(self.over, AnimationGroup(Create(lvl), GrowFromCenter(ar), *[FadeIn(m) for m in g[2:]]),
                               *g), run_time=run_time)

    def tick(self, rates, turns=1.0, run_time=3.0):
        """Hands turn: clock key makes rates[key] * turns full turns (different rates = different time rates)."""
        anims = [Rotate(self.clocks[k][1], -TAU * r * turns, about_point=self.clocks[k][0].get_center(),
                        rate_func=linear) for k, r in rates.items()]
        return step(self, *anims, run_time=run_time)

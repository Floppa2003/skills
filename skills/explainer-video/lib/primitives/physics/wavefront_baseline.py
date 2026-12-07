"""Two receivers on the ground, a far source, a plane wavefront that reaches one receiver first: the delay geometry.

    from primitives.physics.wavefront_baseline import WavefrontBaseline
    wb = WavefrontBaseline(x1=-3.5, x2=3.0, angle=125)     # the source lies up-left (direction 125°)
    self.play(wb.intro("telescope 1", "telescope 2")); self.play(wb.source("quasar"))
    self.play(wb.wave(run_time=3))                         # the front sweeps down, dish 1 flashes, then dish 2
    self.play(wb.extra("c·τ")); self.play(wb.triangle("B", "θ"))

Plane wave from direction `angle` (degrees, 0 = right, 90 = straight up); parallel rays (dashed) run to both dishes.
wave() leaves the front frozen through the first dish; extra() marks the extra path to the second dish (= c·τ),
triangle() labels the baseline B and the angle θ (TeX, angle_label=r"\\theta") between the baseline and the direction to the source, so that
c·τ = B·cos θ. Parts: .ground, .dishes, .base (baseline), .src, .rays, .front, .over. Colours: dishes / ground =
color (sky), source / wave = wave_color (purple), extra path = C.yellow.

Source: new, for the GPS / relativity reference example (2026-11-12).
"""
from primitives.core.look import *


class WavefrontBaseline(VGroup):
    def __init__(self, x1=-3.5, x2=3.0, y=-2.2, angle=125, src_dist=5.2, color=C.sky, wave_color=C.purple):
        super().__init__()
        self.y, self.col, self.wc = y, color, wave_color
        a = np.radians(angle)
        self.s = np.array([np.cos(a), np.sin(a), 0])                  # unit vector towards the source
        self.p = [np.array([x1, y, 0]), np.array([x2, y, 0])]          # dish feed points
        first = int(np.dot(self.p[1] - self.p[0], self.s) > 0)         # the dish nearer the source
        self.first, self.second = first, 1 - first
        self.ground = Line([min(x1, x2) - 1.5, y - 0.45, 0], [max(x1, x2) + 1.5, y - 0.45, 0]).set_stroke(C.dim, 2)
        self.dishes = VGroup(*[self._dish(q) for q in self.p])
        self.base = DashedLine(self.p[0] + 0.3 * DOWN, self.p[1] + 0.3 * DOWN, dash_length=0.12).set_stroke(C.dim, 2)
        mid = (self.p[0] + self.p[1]) / 2
        self.src_pt = mid + src_dist * self.s
        q = self.p[self.second]
        self.foot = q + np.dot(self.p[self.first] - q, self.s) * self.s     # where the frozen front meets ray 2
        self.src, self.rays, self.front, self.over = VGroup(), VGroup(), VGroup(), VGroup()
        self.add(self.ground, self.base, self.rays, self.dishes, self.src, self.front, self.over)

    def _dish(self, q):
        bowl = Arc(radius=0.42, start_angle=PI + 0.35, angle=PI - 0.7).set_stroke(self.col, 4)
        bowl.move_to(q + 0.1 * UP)
        stand = Line(q, q + 0.45 * DOWN).set_stroke(self.col, 3)
        return VGroup(bowl, stand)

    def intro(self, name1="", name2="", base_label="", run_time=1.0):
        """Ground, both dishes (+ names under them), the dashed baseline (+ its label)."""
        anims = [FadeIn(self.ground), FadeIn(self.dishes), Create(self.base)]
        for q, n in zip(self.p, (name1, name2)):
            if n:
                t = halo(T(n, FS.label, self.col)).next_to(q + 0.45 * DOWN, DOWN, buff=0.15)
                anims.append(into(self.over, FadeIn(t), t))
        if base_label:
            t = halo(T(base_label, FS.label, C.dim)).next_to(self.base, UP, buff=0.12)
            anims.append(into(self.over, FadeIn(t), t))
        return intro_step(self, *anims, run_time=run_time)

    def source(self, label="", rays=True, run_time=0.8):
        """The far source glyph (a dot with two jets) along the direction, label beside it, and parallel rays."""
        c = self.src_pt
        jet = rotate_vector(RIGHT, 0.6)
        g = VGroup(Line(c - 0.45 * jet, c + 0.45 * jet).set_stroke(self.wc, 2.5), Dot(c, 0.11, color=self.wc),
                   Circle(0.2, color=self.wc, stroke_width=1.5).move_to(c))
        if label:
            g.add(halo(T(label, FS.label, self.wc)).next_to(c, UP, buff=0.3))
        anims = [into(self.src, FadeIn(g, scale=0.6), g)]
        if rays:
            for q in self.p:
                r = DashedLine(q + 6.5 * self.s, q + 0.35 * self.s, dash_length=0.1).set_stroke(self.wc, 1.5, 0.6)
                anims.append(into(self.rays, Create(r), r))
        return step(self, *anims, run_time=run_time)

    def _front_at(self, d, half=2.4):
        """Front line perpendicular to s, at signed distance d (along s) from the first dish."""
        n = np.array([-self.s[1], self.s[0], 0])
        c = self.p[self.first] + d * self.s
        return Line(c - half * n, c + half * n).set_stroke(self.wc, 4)

    def wave(self, start=4.0, run_time=3.0, flash_color=C.yellow):
        """The front sweeps from `start` (distance before the first dish) past both dishes; each flashes as it is hit;
        the front stays frozen through the first dish (the moment it is hit)."""
        dB = np.dot(self.p[self.second] - self.p[self.first], self.s)   # < 0: the second dish is further
        end = dB - 0.6
        tr = ValueTracker(start)
        f = self._front_at(start)
        f.add_updater(lambda m: m.become(self._front_at(tr.get_value())))
        total = start - end
        flashes = [Succession(Wait(run_time * (start - v) / total), Flash(self.p[k] + 0.15 * UP, color=flash_color,
                                                                           flash_radius=0.5, run_time=0.6))
                   for k, v in ((self.first, 0.0), (self.second, dB))]
        moving = transient(self.front, tr.animate(rate_func=linear, run_time=run_time).set_value(end), f,
                           then=lambda: f.clear_updaters())
        u = (self.foot - self.p[self.first]) / np.linalg.norm(self.foot - self.p[self.first])
        frozen = Line(self.p[self.first] - 1.2 * u, self.foot + 1.2 * u).set_stroke(self.wc, 4, 0)
        keep = into(self.front, Succession(Wait(run_time - 0.4), frozen.animate(run_time=0.4).set_stroke(opacity=0.8)),
                    frozen)
        return step(self, moving, *flashes, keep)   # step() keeps the front's updater running

    def extra(self, label="c·τ", color=C.yellow, run_time=0.8):
        """The extra path from the frozen front to the second dish (along the rays), label beside it."""
        q, foot = self.p[self.second], self.foot
        seg = Line(q, foot).set_stroke(color, 6)
        lab = halo(T(label, FS.body, color)).next_to(seg.get_center(), np.array([self.s[1], -self.s[0], 0])
                                                       * (1 if self.first == 0 else -1), buff=0.3)
        return step(self, into(self.over, AnimationGroup(Create(seg), FadeIn(lab)), seg, lab), run_time=run_time)

    def triangle(self, base_label="B", angle_label=r"\theta", color=C.text, run_time=0.8):
        """Baseline label B and the angle θ at the second dish between the baseline and the direction to the source."""
        q, o = self.p[self.second], self.p[self.first]
        b = halo(T(base_label, FS.body, color)).next_to((q + o) / 2 + 0.45 * DOWN, DOWN, buff=0.15)   # under the ground
        a0 = np.arctan2(*(o - q)[[1, 0]])
        a1 = np.arctan2(self.s[1], self.s[0])
        arc = Arc(radius=0.75, start_angle=min(a0, a1), angle=abs(a1 - a0), arc_center=q).set_stroke(color, 2.5)
        mid = (a0 + a1) / 2
        th = halo(sym(angle_label, FS.body, color)).move_to(q + 1.05 * np.array([np.cos(mid), np.sin(mid), 0]))
        return step(self, into(self.over, AnimationGroup(FadeIn(b), Create(arc), FadeIn(th)), b, arc, th),
                    run_time=run_time)

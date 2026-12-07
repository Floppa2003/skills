"""Balance scale for a dilemma (cheaper vs better): labelled pans tip; both can rise together.

    from primitives.story.balance_scale import BalanceScale
    s = BalanceScale("cheaper", "quality", "coins", "target")
    self.play(s.intro())
    self.play(s.tip(-14)); self.play(s.tip(10)); self.play(s.tip(0))   # deg > 0 lowers the LEFT pan
    self.play(s.lift(0.8))                                            # the whole beam rises: "both get better"
    s.stop()                                                          # before Transform-ing the scale into something else

The pans hang level while the beam rotates (updaters driven by two ValueTrackers: tip() and lift() animate them, so
the motion is exact at any frame rate). Icons: any vkit icon name (or None). Colours: color = frame, left_color /
right_color = pan contents. Parts: .base, .beam, .pivot, .pans (each: VGroup(strings, dish, content)), .ang, .lift_y.
Size: width = beam length (default 6.4); the pivot is 2.2 above the foot, the pans hang 1.25 below the beam: place with
.move_to / .shift before intro().

Use this for a light DILEMMA (two labels / icons in the pans, tip either way, both rise with lift()). To weigh
concrete items (weight blocks landing on the pans, tilt from the loads) use story/balance.py.

Source: benchmark film, common/scale.py (2026-10-09); adapted for the catalogue 2026-11-11.
"""
from vkit.diagrams import *


class BalanceScale(VGroup):
    def __init__(self, left, right, left_icon=None, right_icon=None, width=6.4, color=C.dim, size=FS.label,
                 left_color=C.text, right_color=C.text):
        super().__init__()
        self.ang, self.lift_y, self.half = ValueTracker(0.0), ValueTracker(0.0), width / 2
        self.base = VGroup(Line(DOWN * 2.2, ORIGIN, stroke_width=5, color=color),
                           Line(LEFT + DOWN * 2.2, RIGHT + DOWN * 2.2, stroke_width=5, color=color))
        self.pivot, self.o = Dot(radius=0.09, color=color), VectorizedPoint(ORIGIN)     # o = pivot at rest
        self.beam = Line(LEFT * self.half, RIGHT * self.half, stroke_width=5, color=color)
        self.pans = VGroup()
        for side, lab, ic, col in ((-1, left, left_icon, left_color), (1, right, right_icon, right_color)):
            dish = Arc(radius=0.95, start_angle=PI + 0.5, angle=PI - 1.0, stroke_width=4, color=color).shift(UP * 1.25)
            strings = VGroup(Line(UP * 1.25, dish.get_start(), stroke_width=2, color=color),
                             Line(UP * 1.25, dish.get_end(), stroke_width=2, color=color))
            content = VGroup(*([icon(ic, 0.55, col)] if ic else []), T(lab, size, col)).arrange(DOWN, buff=0.1)
            pan = VGroup(strings, dish, content.next_to(dish, DOWN, buff=0.12))
            pan.side = side
            self.pans.add(pan)
        self.add(self.o, self.base, self.beam, self.pivot, self.pans)
        self._beam(self.beam)
        for p in self.pans:
            self._pan(p)
        self.beam.add_updater(self._beam)
        for p in self.pans:
            p.add_updater(self._pan)

    def _hang(self, side):
        a = self.ang.get_value() * DEGREES
        return self.o.get_center() + UP * self.lift_y.get_value() + np.array([side * self.half * np.cos(a),
                                                                                  -side * self.half * np.sin(a), 0])

    def _beam(self, m):
        m.put_start_and_end_on(self._hang(-1), self._hang(1))
        top = self.o.get_center() + UP * self.lift_y.get_value()
        self.pivot.move_to(top)
        self.base[0].put_start_and_end_on(self.base[1].get_center(), top)          # the pole stretches with lift()

    def _pan(self, m):
        m.shift(self._hang(m.side) - m[0][0].get_start())

    def intro(self, run_time=1.2):
        return AnimationGroup(Create(self.base), Create(self.beam), FadeIn(self.pivot),
                              FadeIn(self.pans, shift=0.2 * DOWN), lag_ratio=0.2, run_time=run_time)

    def tip(self, deg, run_time=1.2):
        """Rotate the beam to `deg` (> 0 lowers the left pan)."""
        return self.ang.animate(run_time=run_time, rate_func=smooth).set_value(deg)

    def lift(self, dy, run_time=1.2):
        """Raise the beam and both pans together (the pole stretches)."""
        return self.lift_y.animate(run_time=run_time, rate_func=smooth).set_value(dy)

    def stop(self):
        """Remove the updaters (before transforming the scale into something else)."""
        self.beam.clear_updaters()
        for p in self.pans:
            p.clear_updaters()

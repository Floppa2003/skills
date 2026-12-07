"""Balance scale: a beam tilting on a post, two pans that hang level from its ends, weights that ride the pans.

    from primitives.story.balance import Balance, weight
    bal = Balance()
    wl = weight([T("theta", FS.body), T("+$100 a day", FS.body, C.gain)], C.gain).move_to([-4, 2.5, 0])
    self.play(FadeIn(bal), FadeIn(wl))
    self.play(bal.put(0, wl))                          # the weight lands on the left pan and rides it from now on
    self.play(bal.tip(100, 0))                          # tilt by the two loads (or bal.tip_to(angle))
    self.play(bal.put(1, wr)); self.play(bal.tip(100, 120))

Parts: .tilt (ValueTracker, radians, + = right pan down), .beam, .pans[i] (.load = the weights on pan i), .static
(base, foot, post). Balance.angle(left, right, scale=12) = 0.17 * tanh((right - left) / scale): a readable, bounded
tilt. weight(lines, color, icon_name) = opaque tinted block with an icon and text lines. Colours: frame parts C.faint,
beam C.text; meaning goes on the weights (labels + sign; never red vs green alone).

Use this when things are WEIGHED: big solid scale, weight blocks (icon + text lines) land on the pans and ride
them, tilt computed from the loads. For a light line-art dilemma (two labelled pans, tip / lift, no weights) use
story/balance_scale.py.

Source: options film, scenes/ch03_hedge.py Balance / weight() (2026-10); generalised for the
catalogue 2026-11-11.
"""
from vkit.diagrams import *


def weight(lines, color, w=4.3, h=1.3, icon_name="circle-dollar-sign"):
    """A weight: opaque tinted block, icon on the left, text lines left-aligned after it; parts .box, .txt."""
    box = RoundedRectangle(width=w, height=h, corner_radius=0.16, stroke_color=color, stroke_width=3,
                           fill_color=interpolate_color(ManimColor(C.bg), ManimColor(color), 0.2), fill_opacity=1)
    ic = icon(icon_name, 0.55, color).move_to(box.get_left() + [0.575, 0, 0])
    txt = VGroup(*lines).arrange(DOWN, buff=0.12, aligned_edge=LEFT)
    txt.move_to(box).align_to(ic, LEFT).shift(0.77 * RIGHT)
    g = VGroup(box, txt, ic)
    g.box, g.txt = box, txt
    return g


class Balance(VGroup):
    def __init__(self, pivot=(0, 1.45), L=4.25, hang=1.75, dish=4.4, base_y=-2.45, color=C.faint, beam_color=C.text):
        super().__init__()
        self.P, self.L, self.tilt = np.array([*pivot, 0.0]), L, ValueTracker(0.0)
        P = self.P
        post = Rectangle(width=0.16, height=P[1] - base_y, stroke_width=0, fill_color=color, fill_opacity=1)
        post.move_to([P[0], (P[1] + base_y) / 2, 0])
        base = RoundedRectangle(width=2.8, height=0.2, corner_radius=0.08, stroke_width=0, fill_color=color,
                                fill_opacity=1).move_to([P[0], base_y - 0.05, 0])
        foot = Polygon([P[0] - 0.75, base_y + 0.05, 0], [P[0] + 0.75, base_y + 0.05, 0], [P[0], base_y + 0.75, 0],
                       stroke_width=0, fill_color=color, fill_opacity=1)
        self.beam = always_redraw(lambda: Line(self.end(-1), self.end(1)).set_stroke(beam_color, 9))
        cap = Circle(radius=0.16, stroke_color=beam_color, stroke_width=4, fill_color=C.bg, fill_opacity=1).move_to(P)
        self.pans = []
        for s in (-1, 1):
            e = self.end(s)
            rim = e[1] - hang
            bowl = Polygon([e[0] - dish / 2, rim, 0], [e[0] + dish / 2, rim, 0], [e[0] + dish / 2 - 0.3, rim - 0.24, 0],
                           [e[0] - dish / 2 + 0.3, rim - 0.24, 0], stroke_width=0, fill_color=color, fill_opacity=1)
            strings = VGroup(*[Line(e, [e[0] + k * dish / 2, rim, 0]).set_stroke(color, 2.5) for k in (-1, 1)])
            hook = VectorizedPoint(e)
            pan = VGroup(hook, strings, bowl, VGroup())
            pan.hook, pan.bowl, pan.load = hook, bowl, pan[3]
            pan.add_updater(lambda m, s=s: m.shift(self.end(s) - m.hook.get_center()))
            self.pans.append(pan)
        self.static = VGroup(base, foot, post)
        self.add(self.static, *self.pans, self.beam, cap)

    def end(self, s):
        a = self.tilt.get_value()
        return self.P + s * self.L * np.array([np.cos(a), -np.sin(a), 0.0])

    def seat(self, i, m):
        """Where weight m sits on pan i (centre point) at the current tilt."""
        pan = self.pans[i]
        return np.array([pan.hook.get_x(), pan.bowl.get_top()[1] + m.height / 2 + 0.02, 0])

    def put(self, i, m, run_time=1.0):
        """Weight m (already on screen) lands on pan i and joins its load (rides the pan from then on)."""
        return step(self, into(self.pans[i].load, m.animate(run_time=run_time, path_arc=-0.4 * PI * (1 - 2 * i))
                               .move_to(self.seat(i, m)), m))

    @staticmethod
    def angle(left, right, scale=12):
        return 0.17 * np.tanh((right - left) / scale)

    def tip(self, left, right, scale=12, run_time=0.9):
        return self.tip_to(self.angle(left, right, scale), run_time)

    def tip_to(self, angle, run_time=0.9):
        return self.tilt.animate(run_time=run_time).set_value(angle)

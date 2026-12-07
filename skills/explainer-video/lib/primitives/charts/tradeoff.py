"""Cost-vs-quality scatter of named items with a computed Pareto frontier, reference lines, arrows.

    from primitives.charts.tradeoff import Tradeoff
    tr = Tradeoff({"a": (0.39, 1000), "b": (0.20, 1092), "c": (0.03, 1024)}, x_range=(0.02, 1.6), y_range=(930, 1120),
                  names={"a": "Model A", "b": "Model B", "c": "Model C"}, log_x=True,
                  x_ticks=[(0.03, "3¢"), (0.1, "10¢"), (0.3, "30¢"), (1, "$1")], y_ticks=[950, 1000, 1050, 1100],
                  x_label="cost per task, log scale", y_label="quality", label_dirs={"b": UL})
    self.play(tr.intro()); self.play(tr.show("a")); self.play(tr.show("b", "c"))
    self.play(tr.frontier())                         # dashed Pareto line (computed: cheaper AND better), or frontier([keys])
    self.play(tr.compass("cheaper", "better"))       # reading guide: arrows left / up
    self.play(tr.hline(998, "Model D · price unknown", color=C.pink))
    self.play(tr.link("a", "b", "≈ 2x cheaper")); self.play(tr.ring("b")); self.play(tr.relabel("b", "92.5% · $0.22"))
    self.play(tr.focus("a", "b")); self.play(tr.unfocus())

Identity mechanism: every item has a key; `names` = label on screen (default: the key), `colors` = fixed colour of
the item for the whole film (default: SERIES in the order of `pts`). Give the same names / colors dicts to every chart
of a film (and to diagrams/weight_graph) so an item keeps its colour everywhere. Lower x and higher y are better
(cost vs quality); flip your data if not. Dots are drawn with a dark ring (they read over grid lines); labels go to
label_dirs[key] (default UR); extra={key: "second line"} adds a dim second label line.
All methods return animations; pieces are created when the method is called (after any move of the chart) and join
the chart when the animation starts. Parts: .dots[key], .labs[key], .over (all overlays), .front; .p(key), .c2p(x, y).

Source: benchmark film, common/tradeoff.py + models.py (identity registry) + the reading guide of
scenes/ch03_global.py (2026-10-09); adapted for the catalogue 2026-11-11.
"""
from primitives.core.look import plate
from vkit.charts import *
from vkit.diagrams import into, out, step


def pareto(pts):
    """Keys on the frontier of {key: (x, y)} (lower x and higher y are better), ordered by x."""
    best, res = -np.inf, []
    for k in sorted(pts, key=lambda k: (pts[k][0], -pts[k][1])):
        if pts[k][1] > best:
            best = pts[k][1]
            res.append(k)
    return res


class Tradeoff(Plot):
    def __init__(self, pts, x_range, y_range, names=None, colors=None, x_ticks=(), y_ticks=None, x_label=None,
                 y_label=None, y_fmt=None, log_x=False, width=10.0, height=4.9, label_dirs=None, extra=None,
                 label_size=FS.small, dot_r=0.12):
        super().__init__(x_range, y_range, width=width, height=height, log_x=log_x, x_ticks=x_ticks, y_ticks=y_ticks,
                         x_label=x_label, y_label=y_label, y_fmt=y_fmt, zero_line=False)
        self.pts, self.dirs, self.extra = dict(pts), dict(label_dirs or {}), dict(extra or {})
        self.names = {k: (names or {}).get(k, str(k)) for k in self.pts}
        self.colors = {k: (colors or {}).get(k, SERIES[i % len(SERIES)]) for i, k in enumerate(self.pts)}
        self.ls, self.r = label_size, dot_r
        self.dots, self.labs = {}, {}
        self.over = VGroup()
        self.add(self.over)
        self.move_to(ORIGIN + 0.25 * DOWN)

    def p(self, key):
        return self.c2p(*self.pts[key])

    def _label(self, key):
        lines = [self.names[key]] + ([self.extra[key]] if key in self.extra else [])
        lab = VGroup(*[T(s, self.ls if i == 0 else FS.tiny, self.colors[key] if i == 0 else C.dim)
                       for i, s in enumerate(lines)]).arrange(DOWN, buff=0.06, aligned_edge=LEFT)
        return lab.next_to(self.p(key), self.dirs.get(key, UR), buff=0.16)

    def show(self, *keys, run_time=0.8, lag=0.25):
        """Dots grow and their labels fade in, staggered."""
        anims = []
        for k in keys:
            self.dots[k] = Dot(self.p(k), radius=self.r, color=self.colors[k]).set_stroke(C.bg, 2.5)
            self.labs[k] = self._label(k)
            anims.append(into(self.over, AnimationGroup(GrowFromCenter(self.dots[k]), FadeIn(self.labs[k], shift=0.1 * UP),
                                                        lag_ratio=0.3), self.dots[k], self.labs[k]))
        return step(self, LaggedStart(*anims, lag_ratio=lag), run_time=run_time + lag * (len(keys) - 1))

    def relabel(self, key, extra, run_time=0.6):
        """Replace the second label line."""
        self.extra[key] = extra
        old, self.labs[key] = self.labs[key], self._label(key)
        return step(self, out(self.over, old), into(self.over, FadeIn(self.labs[key])), run_time=run_time)

    def frontier(self, keys=None, color=C.text, run_time=1.2):
        """Dashed line through the frontier dots (keys=None: the Pareto set of the shown dots), below the dots."""
        pts = [self.p(k) for k in keys or pareto({k: self.pts[k] for k in self.dots})]
        n = max(8, int(sum(np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])) / 0.16))
        self.front = DashedVMobject(VMobject().set_points_as_corners(pts), num_dashes=n, dashed_ratio=0.6)
        self.front.set_stroke(color, 4, 0.9).set_z_index(-1)
        return into(self.over, Create(self.front, run_time=run_time))

    def compass(self, left="", up="", color=C.dim, at=None, run_time=0.8):
        """Reading guide: an arrow to the left (cheaper) and one up (better) with labels, near the top-left corner
        (at = the arrows' common origin)."""
        l, b, r, t = self.box()
        o = np.array([l + 1.9, t - 1.15, 0]) if at is None else np.array(at, float)
        la = Arrow(o, o + 1.35 * LEFT, buff=0, stroke_width=3, color=color, tip_length=0.16)
        ua = Arrow(o, o + 0.95 * UP, buff=0, stroke_width=3, color=color, tip_length=0.16)
        lt, ut = T(left, FS.small, color).next_to(la, DOWN, buff=0.12), T(up, FS.small, color).next_to(ua, RIGHT, buff=0.15)
        return into(self.over, AnimationGroup(GrowArrow(la), FadeIn(lt), GrowArrow(ua), FadeIn(ut), lag_ratio=0.25,
                                              run_time=run_time), la, lt, ua, ut)

    def hline(self, y, text, color=C.grey, run_time=1.0, size=FS.small, at=RIGHT, below=False):
        """Dashed horizontal reference line with a label at the `at` end (LEFT / RIGHT), above it (below=True: under)."""
        l, b, r, t = self.box()
        yy = self.y2s(y)
        line = DashedLine([l, yy, 0], [r, yy, 0], dash_length=0.12, color=color, stroke_width=2.5).set_z_index(-1)
        x = r if np.array_equal(at, RIGHT) else l + 0.1
        lab = T(text, size, color).next_to([x, yy, 0], DOWN if below else UP, buff=0.08).align_to([x, 0, 0], at)
        return into(self.over, AnimationGroup(Create(line), FadeIn(lab), lag_ratio=0.4, run_time=run_time), line, lab)

    def link(self, a, b, text=None, color=C.text, direction=None, size=FS.small, buff=0.22):
        """Arrow from dot a to dot b with an optional label beside its middle (default: perpendicular side)."""
        ar = Arrow(self.p(a), self.p(b), buff=buff, stroke_width=3, color=color, tip_length=0.18,
                   max_tip_length_to_length_ratio=0.25)
        mobs, anims = [ar], [GrowArrow(ar)]
        if text:
            d = direction if direction is not None else rotate_vector(normalize(self.p(b) - self.p(a)), PI / 2)
            lab = plate(T(text, size, color), 0.05).next_to(ar.get_center(), d, buff=0.1)   # grid lines pass under it
            mobs.append(lab)
            anims.append(FadeIn(lab))
        return into(self.over, AnimationGroup(*anims, lag_ratio=0.4), *mobs)

    def ring(self, key, color=C.white, radius=0.32):
        c = Circle(radius=radius, color=color, stroke_width=3).move_to(self.p(key))
        return into(self.over, Create(c), c)

    def focus(self, *keys, dim=0.2):
        """Dim every other dot and label."""
        return AnimationGroup(*[m.animate.set_opacity(1 if k in keys else dim) for k in self.dots
                                for m in (self.dots[k], self.labs[k])])

    def unfocus(self):
        return AnimationGroup(*[m.animate.set_opacity(1) for k in self.dots for m in (self.dots[k], self.labs[k])])

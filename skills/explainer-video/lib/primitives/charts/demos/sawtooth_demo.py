"""Demo: context size per request climbs to the compaction line and drops, 9 times; three thumbnails above."""
from primitives.charts.sawtooth import Sawtooth
from vkit.style import *

PREVIEW = [2.6, 99]


def saw(n, seed, lo=20e3, hi=368e3):
    rng = np.random.default_rng(seed)
    y, v = [], lo
    for _ in range(n):
        v += rng.uniform(2e3, 14e3)
        if v > hi:
            v = lo + rng.uniform(0, 15e3)
        y.append(v)
    return np.arange(n), np.array(y)


class SawtoothDemo(Scene):
    def construct(self):
        x, y = saw(320, 2)
        k = lambda v: "0" if v == 0 else fmt(v / 1e3) + "k"
        s = Sawtooth(x, y, y_max=400e3, y_fmt=k, height=3.4, x_label="orchestrator requests",
                     x_ticks=[(v, fmt(v)) for v in (0, 100, 200, 300)],
                     refs=[(368e3, "compaction ≈ 368k", C.yellow, True), (400e3, "window 400k", C.dim, False)])
        s.to_edge(DOWN, buff=0.75)
        minis = VGroup(*[Sawtooth(*saw(110, i), y_max=400e3, mini=True, width=3.4, height=1.2, color=c)
                         for i, c in ((5, C.sky), (6, C.sky), (7, C.gold))]).arrange(RIGHT, buff=0.8).to_edge(UP, buff=0.5)
        self.play(s.intro(), *[m.intro() for m in minis])
        self.play(s.draw(3), *[m.draw(3) for m in minis])
        self.wait(0.5)

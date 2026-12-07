"""Particle swarm: coloured dots leave a set of source blocks (in their colours, more from bigger blocks) and land on
random target blocks along lagged arcs ("the context's content flows into the summary lines").

    from vkit.diagrams import *          # copy this function into your scene (incubator: never import from here)
    self.play(swarm(stack.blocks, tree_pills, n=170))

src: blocks whose first submobject has the fill colour (ContextStack blocks work); dst: any mobjects. Missing: a demo,
a preview, colour / radius / arc-angle arguments, and a check that 170 dots render fast enough at 1080p60.

Source: agent-pool film, scenes/ch09_view.py swarm() (2026-10-18), copied 2026-11-11.
"""
from vkit.diagrams import *


def swarm(src, dst, n=170, seed=9, run_time=1.8):
    rng = np.random.default_rng(seed)
    ws = np.array([b.width * max(b.height, 0.004) for b in src])
    si = rng.choice(len(src), n, p=ws / ws.sum())
    di = rng.integers(0, len(dst), n)
    an = []
    for k in range(n):
        b, d = src[si[k]], dst[di[k]]
        p0 = b.get_center() + [rng.uniform(-0.45, 0.45) * b.width, rng.uniform(-0.5, 0.5) * b.height, 0]
        p1 = d.get_center() + [rng.uniform(-0.4, 0.4) * d.width, 0, 0]
        dot = Dot(p0, radius=0.075).set_fill(b[0].get_fill_color(), 1).set_stroke(width=0)
        path = ArcBetweenPoints(p0, p1, angle=rng.uniform(-0.9, -0.3))
        an.append(Succession(MoveAlongPath(dot, path, run_time=1.2), FadeOut(dot, run_time=0.15)))
    return LaggedStart(*an, lag_ratio=0.9 / n * 0.75, run_time=run_time)

"""Demo: who-was-measured-with-whom graph of 8 models; the sparse one has missing links."""
from primitives.diagrams.weight_graph import WeightGraph
from vkit.style import *

PREVIEW = [99]

POS = {"a": (-3.6, 1.3), "b": (-1.4, 1.9), "c": (-3.9, -1.0), "d": (-1.6, -1.6), "e": (1.0, 0.1), "f": (1.1, -1.9),
       "g": (3.3, -0.5), "h": (5.0, 1.0)}


class WeightGraphDemo(Scene):
    def construct(self):
        rng = np.random.default_rng(2)
        keys = list(POS)
        w = {(a, b): int(rng.integers(5, 60) * (keys.index(b) < 6) + rng.integers(0, 4)) for i, a in enumerate(keys)
             for b in keys[i + 1:]}
        for b in "abcd":
            w[(b, "h")] = 0
        g = WeightGraph(w, POS, names={k: f"Model {k.upper()}" for k in keys})
        self.play(g.intro())
        self.play(g.grow_edges())
        self.play(g.missing("h", ["a", "b", "c", "d"]))
        self.play(g.edge_label("g", "h"))
        self.play(g.focus_edge("g", "h"))
        self.wait(0.5)

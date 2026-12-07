"""Weighted graph of named items: edge width ∝ weight (shared benchmarks), dashed "missing" links.

    from primitives.diagrams.weight_graph import WeightGraph
    g = WeightGraph({("a", "b"): 40, ("a", "c"): 12, ("b", "c"): 3}, pos={"a": (-3, 1), "b": (0, -1), "c": (3, 1)},
                    names={"a": "Model A", ...}, colors={"a": C.blue, ...})
    self.play(g.intro()); self.play(g.grow_edges())     # nodes pop, then edges draw
    self.play(g.missing("c", ["a", "b"]))               # dashed links with a "0" on each: comparisons that do not exist
    self.play(g.edge_label("a", "b")); self.play(g.focus_edge("a", "b"))

weights: {(a, b): w} for unordered pairs (0 or absent = no edge); from a square DataFrame:
{(a, b): co.loc[a, b] for a in co.index for b in co.columns if a < b}. Edge width = 1 + max_w * (w / w_max) ** 0.7
(the power keeps small weights visible). pos: {key: (x, y)} scene units; labels go above nodes in the top half and
below in the bottom half, on an opaque plate (edges pass under them); missing() / edge_label() numbers sit over all
edges. Identity mechanism as in charts/tradeoff: names (default: key) and colors (default: SERIES in
the order of pos) fixed per film. missing(): dashed links in `color` (default C.orange) + a label (default "0") 55 %
of the way: meaning is carried by the dash and the label, not only by the colour.
Parts: .nodes[key] = VGroup(dot, label), .edges[(a, b)] (both orders), .E (all edges), .N (all nodes), .over.

Source: benchmark film, common/graph.py ModelGraph + models.py (2026-10-09); adapted for the catalogue
2026-11-11.
"""
from primitives.core.look import plate
from vkit.diagrams import *


class WeightGraph(VGroup):
    def __init__(self, weights, pos, names=None, colors=None, max_w=14, r=0.2, size=FS.small):
        super().__init__()
        self.w = {}
        for (a, b), n in weights.items():
            self.w[(a, b)] = self.w[(b, a)] = n
        vmax = max(weights.values())
        self.nodes, self.edges = {}, {}
        for i, (k, p) in enumerate(pos.items()):
            c = (colors or {}).get(k, SERIES[i % len(SERIES)])
            d = Dot(radius=r, color=c).set_stroke(C.bg, 3).move_to([*p, 0])
            lab = plate(T((names or {}).get(k, str(k)), size, c), 0.05).next_to(d, DOWN if p[1] < 0 else UP, buff=0.09)
            self.nodes[k] = VGroup(d, lab)
        self.E = VGroup()
        for (a, b), n in weights.items():
            if n:
                e = Line(self.nodes[a][0].get_center(), self.nodes[b][0].get_center(),
                         stroke_width=1 + max_w * (n / vmax) ** 0.7, color=C.faint, stroke_opacity=0)   # lit by grow_edges
                self.edges[(a, b)] = self.edges[(b, a)] = e
                self.E.add(e)
        self.E.set_z_index(-1)
        self.N = VGroup(*self.nodes.values())
        self.over = VGroup()
        self.add(self.E, self.N, self.over)

    def intro(self, run_time=1.2):
        """Nodes pop in (edges are built transparent: grow_edges() draws them)."""
        return step(self, LaggedStart(*[GrowFromCenter(n[0]) for n in self.N], lag_ratio=0.1),
                    FadeIn(VGroup(*[n[1] for n in self.N])), run_time=run_time)

    def grow_edges(self, run_time=1.5):
        return step(self, LaggedStart(*[Create(e.set_stroke(opacity=0.85)) for e in self.E], lag_ratio=0.03),
                    run_time=run_time)

    def edge_label(self, a, b, text=None, color=C.text, size=FS.small):
        """Number on an edge (default: its weight) on a background patch."""
        t = T(fmt(self.w[(a, b)]) if text is None else text, size, color).move_to(self.edges[(a, b)].get_center())
        t = VGroup(BackgroundRectangle(t, color=C.bg, fill_opacity=0.85, buff=0.06), t).set_z_index(1)
        return step(self, into(self.over, FadeIn(t, scale=0.8), t))

    def missing(self, a, others, text="0", color=C.orange, run_time=1.0):
        """Dashed links from a to each of `others`, each with `text`."""
        mobs, anims = [], []
        for b in others:
            p, q = self.nodes[a][0].get_center(), self.nodes[b][0].get_center()
            l = DashedLine(p, q, dash_length=0.1, color=color, stroke_width=2.5, buff=0.25)
            t = T(text, FS.label, color).move_to(p + 0.55 * (q - p))
            t = VGroup(BackgroundRectangle(t, color=C.bg, fill_opacity=0.9, buff=0.05), t).set_z_index(1)  # over all links
            mobs += [l, t]
            anims.append(AnimationGroup(Create(l), FadeIn(t), lag_ratio=0.5))
        return step(self, into(self.over, LaggedStart(*anims, lag_ratio=0.2), *mobs), run_time=run_time)

    def focus_edge(self, a, b, color=C.white, run_time=0.8):
        """Recolour one edge and flash its two nodes."""
        return step(self, self.edges[(a, b)].animate.set_stroke(color, opacity=1),
                    Indicate(self.nodes[a][0], color=color), Indicate(self.nodes[b][0], color=color), run_time=run_time)

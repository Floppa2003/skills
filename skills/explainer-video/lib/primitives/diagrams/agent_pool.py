"""Agent pool: a user above a hub agent with n agents on a shelf or a ring; briefs, peer links.

    from primitives.diagrams.agent_pool import AgentPool
    pg = AgentPool(15, layout="ring", hub_label="orchestrator", top_label="user")
    self.play(pg.intro())                          # top person + hub + their edge
    self.play(pg.spawn(*range(15)))                # agents appear with their edges from the hub
    self.play(pg.send(3, chip="brief"))            # a dot travels hub -> agent 3 (chip stays at the edge: shelf only)
    self.play(pg.send(3, back=True))               # ... and back (a report)
    self.play(pg.peers([(0, 3, 12), (3, 5, 7)]))   # agent <-> agent arcs, width and opacity grow with messages
    self.play(pg.sleep(1, 2)); self.play(pg.wake(1)); self.play(pg.badge(4, "+13")); self.play(pg.clear())

Layouts: "shelf" = top person, hub under it, agents in a row (labels under them); "ring" = agents on a circle around
the hub (labels and badges outward; neighbours' arcs bulge out, chords bow in; order agents so that heavy peers sit
next to each other). Labels sit on an opaque C.bg box: spokes and arcs pass under them. Nodes: "top", "hub", 0..n-1. colors (default COLORS): top gold, hub sky, node purple, brief sand (outgoing dot),
report purple (dot back). icons: dict(top="person", hub="robot", node="robot") (any vkit icon name).
dashed=True draws dashed agent rings (one-off subagents rather than a persistent pool).
Pieces are built when their step is built, at the graph's current place (moving / scaling the graph is fine).
Parts: .people, .links, .extras; .node(k) = VGroup(ring, icon[, label]), .pos(k).
The ring is dense by design: put chips only in the shelf layout.

Source: agent-pool film, common/ap.py PoolGraph (2026-10-18); adapted for the catalogue
2026-11-11.
"""
from primitives.story.fades import fade_to
from primitives.core.look import plate
from vkit.diagrams import *

COLORS = dict(top=C.gold, hub=C.sky, node=C.purple, brief=C.sand, report=C.purple)


class AgentPool(VGroup):

    def __init__(self, n=15, labels=None, layout="shelf", x=0.0, y=0.0, width=12.4, radius=2.7, dashed=False,
                 hub_label="", top_label="", colors=None, icons=None):
        super().__init__()
        self.n, self.labels_, self.dashed, self.ol, self.gl = n, list(labels or [""] * n), dashed, hub_label, top_label
        self.col = dict(COLORS, **(colors or {}))
        self.ic = dict(dict(top="person", hub="robot", node="robot"), **(icons or {}))
        self.layout = layout
        self.o, self.probe = VectorizedPoint([x, y, 0]), VectorizedPoint([x + 0.01, y, 0])
        if layout == "shelf":
            pitch = min(2.4, width / n)
            off = {"top": [0, 2.35], "hub": [0, 0.75]}
            off.update({i: [(i - (n - 1) / 2) * pitch, -1.75] for i in range(n)})
        else:
            off = {"top": [-5.3, 2.4], "hub": [0, -0.3]}
            off.update({i: [radius * np.sin(2 * PI * i / n), -0.3 + radius * np.cos(2 * PI * i / n)] for i in range(n)})
        self.off = {k: np.array([v[0], v[1], 0.0]) for k, v in off.items()}
        self.people, self.links, self.extras = VGroup(), VGroup(), VGroup()
        self._m, self._e = {}, {}
        self.add(self.o, self.probe, self.links, self.people, self.extras)

    def _k(self):
        return np.linalg.norm(self.probe.get_center() - self.o.get_center()) / 0.01

    def pos(self, k):
        return self.o.get_center() + self._k() * self.off[k]

    def _r(self, k):
        return (0.62 if k == "hub" else 0.45 if k == "top" else 0.36) * self._k()

    def node(self, k):
        """The node mobject (built on first use at the current place): VGroup(ring, icon, label)."""
        if k not in self._m:
            ring_ = self.layout == "ring"
            if k == "top":
                m = VGroup(Circle(0.45).set_stroke(opacity=0), icon(self.ic["top"], 0.75, self.col["top"]))
                lab, side = (T(self.gl, FS.small, self.col["top"]) if self.gl else None), (RIGHT if ring_ else LEFT)
            elif k == "hub":
                m = VGroup(Circle(0.62).set_stroke(self.col["hub"], 3).set_fill(self.col["hub"], 0.08),
                           icon(self.ic["hub"], 0.72, self.col["hub"]))
                lab, side = (T(self.ol, FS.small, self.col["hub"]) if self.ol else None), (DOWN if ring_ else RIGHT)
            else:
                ring = Circle(0.36).set_stroke(self.col["node"], 2.5).set_fill(self.col["node"], 0.08)
                if self.dashed:
                    ring = DashedVMobject(ring, num_dashes=16)
                m = VGroup(ring, icon(self.ic["node"], 0.42, self.col["node"]))
                lab = T(self.labels_[k], FS.tiny, C.dim) if self.labels_[k] else None
                side = normalize(self.off[k] - self.off["hub"]) if ring_ else DOWN
            m[1].move_to(ORIGIN)
            if lab is not None:
                if np.allclose(side, DOWN):              # baseline-aligned row under the ring
                    lab.move_to([0, 0, 0]).shift((-0.36 - 0.14 - T("Hy", lab.font_size).height - baseline(lab)) * UP)
                else:
                    d = np.array(side, float)
                    r0 = m[0].width / 2 + 0.14
                    lab.move_to(d * r0 + np.array([d[0] * lab.width / 2, d[1] * lab.height / 2, 0]))
                m.add(*plate(lab, 0.06))                 # opaque box behind: edges (ring spokes, peer arcs) pass under it
            m.scale(self._k(), about_point=ORIGIN).shift(self.pos(k))
            self._m[k] = m
        return self._m[k]

    def _edge(self, a, b):
        key = (a, b)
        if key not in self._e:
            pa, pb = self.pos(a), self.pos(b)
            d = normalize(pb - pa)
            self._e[key] = Line(pa + d * (self._r(a) + 0.06), pb - d * (self._r(b) + 0.06)).set_stroke(C.faint, 2)
        return self._e[key]

    def intro(self, run_time=1.4):
        """Top person, the hub and the edge between them."""
        g, o, e = self.node("top"), self.node("hub"), self._edge("top", "hub")
        return step(self, into(self.people, FadeIn(g, shift=0.2 * DOWN), g), into(self.people, GrowFromCenter(o), o),
                    into(self.links, Create(e), e), lag_ratio=0.3, run_time=run_time)

    def spawn(self, *idx, run_time=1.4):
        """Agents appear (with their edge from the hub)."""
        an = []
        for i in idx:
            m, e = self.node(i), self._edge("hub", i)
            an.append(AnimationGroup(into(self.links, Create(e), e), into(self.people, GrowFromCenter(m), m),
                                     lag_ratio=0.4))
        return step(self, LaggedStart(*an, lag_ratio=0.15), run_time=run_time)

    def send(self, i, back=False, color=None, chip=None, run_time=1.2):
        """A dot travels hub → agent i (a brief) or back (a report); optional chip at the
        middle of the edge that stays (cleared by clear())."""
        e = self._edge("hub", i)
        a, b = (e.get_end(), e.get_start()) if back else (e.get_start(), e.get_end())
        col = color or self.col["report" if back else "brief"]
        dot = Dot(a, radius=0.09 * self._k(), color=col)
        path = Line(a, b)
        an = [out(self.extras, dot, anim=Succession(FadeIn(dot, run_time=0.1), MoveAlongPath(dot, path),
                                                    FadeOut(dot, run_time=0.1)))]
        if chip:
            c = pill(chip, col).move_to(e.get_center() + 0.32 * normalize(rotate_vector(e.get_end() - e.get_start(), PI / 2)))
            c = VGroup(c[0].copy().set_fill(C.bg, 1).set_stroke(width=0), c)          # opaque: edges pass behind
            an.append(into(self.extras, FadeIn(c, scale=0.9), c))
        return step(self, *an, run_time=run_time)

    def peers(self, edges, run_time=2.0):
        """Agent ↔ agent arcs: edges = [(i, j, messages), ...]; width and opacity grow with messages."""
        mx, c = max(m for _, _, m in edges), self.pos("hub")
        arcs = []
        for i, j, m in edges:
            pa, pb = self.pos(i), self.pos(j)
            d = normalize(pb - pa)
            a, b = pa + d * self._r(i), pb - d * self._r(j)
            near = self.layout == "ring" and min(abs(i - j), self.n - abs(i - j)) <= 2
            ang = 0.6 if near else 0.15
            arc = ArcBetweenPoints(a, b, angle=ang)
            if near == (np.linalg.norm(arc.point_from_proportion(0.5) - c) < np.linalg.norm((a + b) / 2 - c)):
                arc = ArcBetweenPoints(a, b, angle=-ang)        # neighbours bulge outwards, chords bow inwards
            arcs.append(arc.set_stroke(self.col["node"], 1.2 + 4 * m / mx, 0.35 + 0.6 * m / mx))
        return step(self, LaggedStart(*[into(self.links, Create(a), a) for a in arcs], lag_ratio=0.08),
                    run_time=run_time)

    def badge(self, k, text, color=C.dim):
        """Pill under node k ("hub" or "top"; ring agents: on the outer side, clear of the hub spoke)."""
        m = self.node(k)
        d = normalize(self.off[k] - self.off["hub"]) if self.layout == "ring" and k not in ("hub", "top") else DOWN
        b = pill(text, color).next_to(m, d, buff=0.1)
        return step(self, into(self.extras, FadeIn(b, shift=0.1 * UP), b))

    def sleep(self, *idx, level=0.3, run_time=0.8):
        return step(self, *[fade_to(self.node(i), level) for i in idx], run_time=run_time)

    def wake(self, *idx, run_time=0.8):
        return step(self, *[fade_to(self.node(i), 1.0) for i in idx], *[Indicate(self.node(i)[0], 1.15, self.col["node"])
                                                                        for i in idx], run_time=run_time)

    def clear(self):
        return step(self, out(self.extras, *self.extras) if len(self.extras) else Wait(0.05))

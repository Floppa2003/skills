"""Route map: nodes joined by curved paths, pulses that travel with their TRUE relative delays, stamps on arrival.

    from primitives.market.route_map import RouteMap
    rm = RouteMap(nodes={"a": dict(at=(-4.5, 0), name="site A", sub="exchange A", color=C.orange),
                         "relay": dict(at=(1.8, 0.55), name="relay", ring=True),
                         "b": dict(at=(4.5, 0), name="site B", sub="exchange B", color=C.sky)},
                  paths={"fast": dict(a="a", b="relay", bulge=0.6, tag="≈35 ms"),
                         "slow": dict(a="a", b="relay", bulge=-0.6, dashed=True, tag="≈41 ms", tag_side=-1),
                         "rb": dict(a="relay", b="b", bulge=0.15, tag="≈15 ms", tag_at=0.64)},
                  routes={"fast": dict(legs=("fast", "rb"), times=(35.0, 50.0)),
                          "slow": dict(legs=("slow", "rb"), times=(41.0, 56.0))})
    self.play(rm.intro("fast", "rb", tags=False)); self.play(rm.badges({"a": ("exchange time", "exchange record")}))
    self.play(rm.pulse("fast", stamps={"fast": {"relay": "≈35 ms", "b": "≈50 ms"}}))
    self.play(rm.show("slow"), rm.tags("fast")); self.play(rm.pulse("fast", "slow"))     # a 6 ms lag is a visible gap
    self.play(rm.switch("slow", "fast")); self.play(rm.pulse("active")); self.play(rm.only("fast", "rb"))

nodes: at = (x, y) local units around the map centre (x, y kwargs); name (FS.body) + sub (FS.label in the node
colour); ring=True: a white ring (a relay) instead of a filled dot; label = LEFT | RIGHT | UP | DOWN (default: UP for
rings, else LEFT / RIGHT by the side of the map); stamps = "up" (rows stack over the labels / badge), "column" (one
column under the labels, rows go down, skipping slots near other texts) or "under" (one stamp at a time on the side
opposite the labels, cross-fade); default "under" for UP / DOWN labels, else "up" on the left and "column" on the right.
paths: a, b = node keys; bulge (quadratic arc, + = left of a -> b); color (C.orange), width (4), dashed; tag (text,
«≈» typeset by TeX, "\\n" ok), tag_side (+1 over / -1 under the arc), tag_at (0..1 along the path).
routes (for pulses): legs = path keys in order, times = ms after t = 0 at each node after the first; color / dashed
default to the first leg's. "active" = the route switch() made active. The exact times only drive the motion: put the
spoken, rounded numbers in tags / stamps. Pulse look: filled head + soft glow trail on solid routes, ring head + dashed
trail on dashed ones; a ping on arrival.
Steps (return animations; nothing is visible before they play):
  intro(*paths, tags=True)  show(*paths, tags=True, tag=None)  tags(*paths, text=None)  untag(*paths)
  badges({node: (top, sub)})   clock-icon badges over nodes        rename(node, name, sub=None)
  pulse(*routes, ms_per_s=12, stamps={route: {node: text}}, colors={route: colour}, tail=0.6, race=None,
        events=None, cursor=False)   ONE linear data-time run (run_time = (last arrival + tail * ms_per_s) / ms_per_s):
        every pulse leaves at t = 0 and reaches each node at its true time; race=RaceScale + events={route: dict(label=,
        kind=)} drops a pip on the scale when that pulse arrives; rm.t = data-ms ValueTracker
  switch(to, *others, factor=0.25)   `to` brightens with a flash, `others` (and tags) dim; pulse("active") runs on it
  cut(node, *legs)   scissors next to the node, the legs flash in turn      flash(*paths)
  totals([(text, colour, dashed), ...], x=None, y=None)   sum rows with a line-style swatch
  highlight(*keys)  fade(*keys, factor)  reset()  only(*keys)  hide(*keys)  clear_stamps(*nodes)  point(node)
  Keys: path names (with their tags), node names, "badges", "stamps", "totals". Dimmed lines go to factor, dimmed
  texts to <= 0.12 (ghost words must not compete).
Parts: .node[k] (dot, labels) .path[k] .tag[k] .badge[k] .stamp[node] (list) .total[i] .t. Labels are clamped inside
|x| <= 6.55 (side-labelled nodes: keep |x| <= ~4.5). .shift() any time (pieces are built where the map is); never .scale().
GOTCHAS: one number once: a stamp that carries a leg's number -> untag() that leg. clear_stamps() before a path whose
tag lands next to a stamp column. Render with --disable_caching when you grab frames by time.

Source: latency film, common/route.py RouteMap FROZEN v1 (2026-10, site A -> relay -> site B);
generalised to arbitrary nodes / paths / route times 2026-11-11 (the film's map is the demo).
"""
from primitives.core.look import *

TEXT_DIM = 0.12                               # names / tags / stamps of dimmed context
TRAIL, HEAD = 1.1, 0.1                        # pulse trail length (units), head radius
NODE = dict(name="", sub=None, color=C.text, ring=False, label=None, stamps=None)
PATH = dict(bulge=0.0, color=C.orange, width=4.0, dashed=False, tag="", tag_side=1, tag_at=0.5)


class RouteMap(VGroup):
    def __init__(self, nodes, paths, routes=None, x=0.0, y=0.9):
        super().__init__()
        self.F = Frame([x, y, 0])
        self.nodes = {k: {**NODE, **v} for k, v in nodes.items()}
        for n in self.nodes.values():
            n["label"] = n["label"] if n["label"] is not None else UP if n["ring"] else LEFT if n["at"][0] < 0 else RIGHT
            n["stamps"] = n["stamps"] or ("under" if n["label"][0] == 0 else "up" if n["label"][0] < 0 else "column")
        self.paths = {k: {**PATH, **v} for k, v in paths.items()}
        self.routes = routes or {}
        self.N = {k: np.array(n["at"], float) for k, n in self.nodes.items()}
        self.G = {k: _arc(self.N[p["a"]], self.N[p["b"]], p["bulge"]) for k, p in self.paths.items()}
        self.node, self.path, self.tag, self.badge, self.total = {}, {}, {}, {}, {}
        self.stamp = {k: [] for k in self.nodes}
        self.active, self.t = next(iter(self.routes), None), ValueTracker(0.0)
        self.paths_g, self.nodes_g, self.texts_g, self.fx_g = VGroup(), VGroup(), VGroup(), VGroup()
        self.add(self.F.o, self.F.u, self.paths_g, self.nodes_g, self.texts_g, self.fx_g)

    def _ends(self, *paths):
        return {n for p in paths if p in self.paths for n in (self.paths[p]["a"], self.paths[p]["b"])}

    # ------------------------------------------------------------------------------------------- steps
    def intro(self, *paths, tags=True, run_time=1.4):
        """The nodes these paths touch (with their labels), then the paths drawn (+ tags)."""
        ends = self._ends(*paths)
        return step(self, LaggedStart(self._nodes(*[k for k in self.nodes if k in ends]),
                                      self.show(*paths, tags=tags), lag_ratio=0.45), run_time=run_time)

    def show(self, *paths, tags=True, tag=None, run_time=1.0):
        """Draw more paths with their tags (tag= overrides the text of a single path); nodes they touch appear first."""
        anims = []
        new = [k for k in self.nodes if k in self._ends(*paths) and k not in self.node]
        if new:
            anims.append(self._nodes(*new))
        for p in paths:
            m = self._path(p)
            self.path[p] = m
            anims.append(into(self.paths_g, Create(m, rate_func=smooth), m))
        if tags:
            anims.append(self.tags(*paths, text=tag))
        return step(self, LaggedStart(*anims, lag_ratio=0.25), run_time=run_time)

    def tags(self, *paths, text=None, run_time=0.6):
        """Tags of shown paths fade in (text= overrides one path's tag)."""
        anims = []
        for p in paths:
            t = self._tag(p, text if text is not None else self.paths[p]["tag"])
            self.tag[p] = t
            anims.append(into(self.texts_g, FadeIn(t, shift=0.08 * UP), t))
        return step(self, *anims, run_time=run_time)

    def untag(self, *paths, run_time=0.5):
        """Tags of `paths` fade out, the paths stay (e.g. before a stamp carries the same number)."""
        return step(self, out(self.texts_g, *[self.tag.pop(p) for p in paths if p in self.tag]), run_time=run_time)

    def rename(self, k, name, sub=None, run_time=0.8):
        """New labels for node k, the dot stays."""
        self.nodes[k].update(name=name, sub=self.nodes[k]["sub"] if sub is None else sub)
        old, new = self.node[k][1], self._names(k)
        return step(self, out(self.node[k], old), into(self.node[k], FadeIn(new), new), run_time=run_time)

    def badges(self, spec, icon_name="clock", run_time=0.8):
        """Badges over nodes: {node: (top, sub)} -> clock icon + top (FS.label) + sub (FS.small, C.dim)."""
        anims = []
        for k, (top, sub) in spec.items():
            b = self._badge(k, top, sub, icon_name)
            self.badge[k] = b
            anims.append(into(self.texts_g, FadeIn(b, shift=0.1 * DOWN), b))
        return step(self, LaggedStart(*anims, lag_ratio=0.3), run_time=run_time)

    def cut(self, node, *legs, run_time=1.6):
        """The route is cut at `node` into `legs` ("active" allowed): scissors next to the node (opposite its labels, else
        the first spot around it >= 0.15 from every text and clear of the drawn paths), each leg flashes in turn."""
        sc, taken = icon("scissors", 0.42, C.dim), [_box(m) for m in self._texts()]
        pts = [self._p(q) for k in self.path for q in self.G[k]]
        lab = self.nodes[node]["label"]
        for d in ([-0.5 * lab[0], -0.5 * lab[1]], [0.55, -0.45], [-0.55, -0.45], [0.65, 0], [-0.65, 0], [0.55, 0.45],
                  [-0.55, 0.45]):
            b = _box(sc.move_to(self._p(self.N[node] + d)))
            if not any(hits(b, t, 0.15, 0.15) for t in taken) and not any(
                    b[0] - 0.08 < q[0] < b[1] + 0.08 and b[2] - 0.08 < q[1] < b[3] + 0.08 for q in pts):
                break
        else:
            raise ValueError(f"RouteMap.cut: no free spot for the scissors next to {node} (clear stamps / tags first)")
        fl = [self._flash_path(self.active if l == "active" else l) for l in legs]
        return step(self, Succession(transient(self.fx_g, FadeIn(sc, scale=0.6, run_time=0.3), sc), *fl,
                                     transient(self.fx_g, FadeOut(sc, run_time=0.3), sc)), run_time=run_time)

    def pulse(self, *routes, ms_per_s=12.0, stamps=None, colors=None, tail=0.6, race=None, events=None, cursor=False):
        """ONE linear data-time run (run_time = data ms / ms_per_s): every route's pulse leaves its first node at t = 0
        and reaches each node at its true time. stamps={route: {node: text}}: the text appears at that node when that
        pulse reaches it. colors={route: colour}. race=RaceScale + events={route: dict(label=, kind=)}: a pip drops on
        the scale when that pulse reaches its last node (x = its arrival ms); cursor=True also moves its cursor."""
        specs = [self._route(r, (colors or {}).get(r)) for r in routes]
        T_end = max(s["times"][-1] for s in specs) + tail * ms_per_s
        mobs, drivers = [], []
        for s in specs:
            m, d = self._pulse_mobs(s, ms_per_s)
            mobs += m
            drivers.append(d)
        rows = [(n, self._row(text, s), s) for s in specs for n, text in (stamps or {}).get(s["name"], {}).items()]
        self._place(rows)
        keep = [r for _, r, _ in rows]
        drivers += [self._stamp(n, r, s, ms_per_s) for n, r, s in rows]
        borrowed, done = [], None
        if race is not None:                        # pips live in the (moving) map during the run, then go to the scale
            ev = [dict(ms=s["times"][-1], **(events or {})[s["name"]]) for s in specs if s["name"] in (events or {})]
            borrowed, rdrive, done = race._driver(ev, cursor=cursor, ms_per_s=ms_per_s)
            drivers.append(rdrive)

        def upd(_, a):
            t = a * T_end
            self.t.set_value(t)
            for d in drivers:
                d(t)
        anim = UpdateFromAlphaFunc(VGroup(*mobs, *keep, *borrowed), upd, rate_func=linear, run_time=T_end / ms_per_s)
        anim = into(self.texts_g, anim, *keep) if keep else anim
        return step(self, transient(self.fx_g, anim, *mobs, *borrowed, then=done))

    def switch(self, to, *others, factor=0.25, run_time=0.8):
        """Path `to` brightens with a transient flash, `others` (and their tags) dim to `factor`; `to` becomes the
        active route (pulse("active")). Call it as often as needed."""
        self.active = to
        anims = [dim_to(m, f) for k, f in ((to, 1.0), *[(o, factor) for o in others])
                 for m in (self.path.get(k), self.tag.get(k)) if m is not None]
        return step(self, *anims, self._flash_path(to), run_time=run_time)

    def totals(self, rows, x=None, y=None, run_time=0.8):
        """Sum rows with a line-style swatch: [("≈35 + ≈15 ≈50 ms", C.orange, False), ("≈41 + ≈15 ≈56 ms",
        C.orange, True)]. x, y = scene centre of the first row (default: under the map, right half); rows go down."""
        xs = [q[0] for q in self.N.values()]
        x0, y0 = self._p([(min(xs) + 3 * max(xs)) / 4, -0.95])[:2] if x is None else (x, y)
        anims = []
        for i, (text, col, dash) in enumerate(rows):
            row = VGroup(self._swatch(col, dash), approx_text(text)).arrange(RIGHT, buff=0.22)
            row.move_to([x0, y0 - 0.48 * i, 0])
            self.total[i] = row
            anims.append(into(self.texts_g, FadeIn(row, shift=0.08 * UP), row))
        return step(self, LaggedStart(*anims, lag_ratio=0.35), run_time=run_time)

    def flash(self, *paths, run_time=0.8):
        """Transient yellow pass along shown paths (gone after the run)."""
        return step(self, *[self._flash_path(p) for p in paths], run_time=run_time)

    def highlight(self, *keys, factor=0.25, run_time=0.8):
        """Everything shown dims except `keys`, which go back to full opacity."""
        return step(self, *self._dim(lambda k: 1.0 if k in keys else factor), run_time=run_time)

    def fade(self, *keys, factor=0.25, run_time=0.8):
        """Only `keys` dim. Numeric args = manim's own Mobject.fade(darkness, family) (FadeIn / FadeOut use it)."""
        if keys and not isinstance(keys[0], str):
            return super().fade(*keys)
        return step(self, *self._dim(lambda k: factor if k in keys else None), run_time=run_time)

    def reset(self, run_time=0.8):
        """Undo highlight() / fade() / switch() dimming."""
        return step(self, *self._dim(lambda k: 1.0), run_time=run_time)

    def only(self, *keys, run_time=1.0):
        """Everything except `keys` and the nodes their paths touch fades out and leaves the map; kept parts go back
        to full opacity."""
        keep = set(keys) | self._ends(*keys)
        gone = [(k, m) for k, m in self._parts() if k not in keep]
        anims = [dim_to(m, 1.0) for k, m in self._parts() if k in keep]
        for k, m in gone:
            anims.append(out(m.parent_g, m))
            self._forget(k, m)
        return step(self, *anims, run_time=run_time)

    def hide(self, *keys, run_time=0.6):
        """`keys` (paths with their tags, "badges", "stamps", "totals", node names) fade out and leave the map."""
        gone = [(k, m) for k, m in self._parts() if k in keys]
        anims = [out(m.parent_g, m) for _, m in gone]
        for k, m in gone:
            self._forget(k, m)
        return step(self, *anims, run_time=run_time) if anims else Wait(0.05)

    def clear_stamps(self, *nodes, run_time=0.5):
        """Stamps of the given nodes (default all) fade out."""
        nodes = nodes or tuple(self.stamp)
        gone = [m for k in nodes for m in self.stamp[k]]
        for k in nodes:
            self.stamp[k] = []
        return step(self, out(self.texts_g, *gone), run_time=run_time)

    def point(self, k):
        """Scene point of node k."""
        return self._p(self.N[k])

    # ------------------------------------------------------------------------------------------ pieces
    def _p(self, q):
        return self.F.p(float(q[0]), float(q[1]))

    def _nodes(self, *keys):
        anims = []
        for k in keys:
            n = self._node(k)
            self.node[k] = n
            anims.append(into(self.nodes_g, FadeIn(n, scale=0.9), n))
        return AnimationGroup(*anims)

    def _node(self, k):
        c, n = self._p(self.N[k]), self.nodes[k]
        dot = (Circle(0.12).set_stroke(C.text, 3).set_fill(C.bg, 1).move_to(c) if n["ring"] else
               Dot(c, 0.13, color=n["color"]))
        return VGroup(dot, self._names(k))

    def _names(self, k):
        c, n = self._p(self.N[k]), self.nodes[k]
        side = n["label"]
        lab = VGroup(T(n["name"], FS.body), *([T(n["sub"], FS.label, n["color"])] if n["sub"] else []))
        if side[0] == 0:                             # over / under the node, centred
            lab.arrange(DOWN, buff=0.08).next_to(c, side, buff=0.33)
        else:
            lab.arrange(DOWN, buff=0.08, aligned_edge=-side).next_to(c, side, buff=0.33).set_y(c[1])
        return inframe(lab)

    def _path(self, k):
        p = self.paths[k]
        ln = VMobject().set_points_as_corners([self._p(q) for q in self.G[k]]).set_stroke(p["color"], p["width"])
        return dashed(ln, p["color"], DASH_W) if p["dashed"] else ln

    def _tag(self, k, text):
        p, g = self.paths[k], self.G[k]
        t = text_block(text, FS.label) if "\n" in text else approx_text(text)
        apex = g[int(p["tag_at"] * (len(g) - 1))]
        return halo(inframe(t.move_to(self._p(apex + [0, p["tag_side"] * (0.14 + t.height / 2)]))))

    def _badge(self, k, top, sub, icon_name):
        txt = VGroup(T(top, FS.label, C.text), *([T(sub, FS.small, C.dim)] if sub else []))
        txt.arrange(DOWN, buff=0.07, aligned_edge=LEFT)
        b = VGroup(icon(icon_name, 0.44, C.text), txt).arrange(RIGHT, buff=0.16)
        base = self.node[k][1].get_top()[1] + 0.14
        return inframe(b.move_to([self._p(self.N[k])[0], base + b.height / 2, 0]))

    def _swatch(self, col, dash):
        ln = Line(ORIGIN, 0.42 * RIGHT).set_stroke(col, DASH_W if dash else 4)
        return dashed(ln, col, DASH_W) if dash else ln

    def _row(self, text, spec):
        return VGroup(self._swatch(spec["color"], spec["dashed"]), approx_text(text)).arrange(RIGHT, buff=0.16)

    def _place(self, rows):
        """Stamp rows -> positions by the node's stamps mode: "under" (under the ring, one at a time), "up" (over the
        labels / badge, rows go up), "column" (one column under the labels, shared left edge near the dot or at
        EDGE - widest row; rows go down and skip a slot closer than 0.3 sideways / 0.1 vertically to a text)."""
        left = {}
        for node in {n for n, _, _ in rows if self.nodes[n]["stamps"] == "column"}:
            c = self._p(self.N[node])
            left[node] = min([c[0] - 0.3] + [EDGE - r.width for n, r, _ in rows if n == node]
                             + [r.get_left()[0] for r in self.stamp[node]])
        taken = [_box(m) for m in self._texts()]
        for node, row, _ in rows:
            c, n, mode = self._p(self.N[node]), len(self.stamp[node]), self.nodes[node]["stamps"]
            if mode == "under":                      # on the side opposite the labels (under an UP-labelled ring)
                d = -1 if self.nodes[node]["label"][1] >= 0 else 1
                row.move_to([c[0], c[1] + d * (0.3 + row.height / 2), 0])
            elif mode == "up":
                base = self.badge.get(node, self.node[node][1]).get_top()[1] + 0.14
                inframe(row.move_to([c[0], base + row.height / 2 + 0.44 * n, 0]))
            else:
                top, k = self.node[node][1].get_bottom()[1] - 0.16, 0
                while not k or any(hits(_box(row), b) for b in taken):
                    row.move_to([left[node] + row.width / 2, top - row.height / 2 - 0.44 * k, 0])
                    k += 1
            taken.append(_box(row))

    def _texts(self):
        return [*self.tag.values(), *self.badge.values(), *[m for v in self.stamp.values() for m in v],
                *self.total.values(), *[n[1] for n in self.node.values()]]

    def _stamp(self, node, row, spec, ms_per_s):
        """Stamp row at a node fades in when the pulse reaches it; returns its driver. On an "under" node it replaces
        the previous stamp there (cross-fade)."""
        under = self.nodes[node]["stamps"] == "under"
        prev = list(self.stamp[node]) if under else []
        self.stamp[node] = [] if under else self.stamp[node]
        self.stamp[node].append(row)
        t_at = spec["times"][spec["nodes"].index(node)]
        fade = 0.3 * ms_per_s
        for m in row.family_members_with_points():
            m._full = (m.get_fill_opacity(), m.get_stroke_opacity())
        row.set_opacity(0)

        def drive(t):
            a = float(np.clip((t - t_at) / fade, 0, 1))
            for m in row.family_members_with_points():
                m.set_fill(opacity=m._full[0] * a, family=False).set_stroke(opacity=m._full[1] * a, family=False)
            for q in prev:
                q.set_opacity(1 - a)
                if a >= 1 and q in self.texts_g:
                    self.texts_g.remove(q)
        return drive

    def _route(self, name, color=None):
        """Route spec: dense local polyline over its legs, node names / times, colour, dash style."""
        key = self.active if name == "active" else name
        r = self.routes[key]
        legs, first = r["legs"], self.paths[r["legs"][0]]
        nodes = [first["a"]] + [self.paths[l]["b"] for l in legs]
        pts = np.vstack([self.G[l] if i == 0 else self.G[l][1:] for i, l in enumerate(legs)])
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        ends = np.r_[0, np.cumsum([np.linalg.norm(np.diff(self.G[l], axis=0), axis=1).sum() for l in legs])]
        return dict(name=key, pts=pts, cum=seg, ends=ends, nodes=nodes, times=[0.0, *r["times"]],
                    color=color or r.get("color", first["color"]), dashed=r.get("dashed", first["dashed"]))

    def _pulse_mobs(self, s, ms_per_s):
        """Head (dot, or ring for dashed routes) + glow + trail pieces of one pulse, and its driver(t)."""
        col, F = s["color"], self.F
        head = (Circle(HEAD).set_stroke(col, 3).set_fill(C.bg, 1) if s["dashed"] else
                Circle(HEAD).set_stroke(width=0).set_fill(col, 1))
        glow = Circle(2.1 * HEAD).set_stroke(width=0).set_fill(col, 0.22)
        K = 12 if s["dashed"] else 1               # trail: a wide, soft comet tail over the path (dashes stay dashes)
        trail = [VMobject().set_stroke(col, 8 if s["dashed"] else 12, 0) for _ in range(K)]
        ping = Circle(0.1).set_stroke(col, 3, 0).set_fill(opacity=0)
        mobs = [*trail, glow, head, ping]
        for m in mobs:
            m.set_z_index(2)
        T_arr, total, fade = s["times"][-1], s["cum"][-1], 0.25 * ms_per_s
        period = DASH_LEN / DASH_RATIO

        def at(u):                                  # local polyline point at arc length u -> scene point
            u = float(np.clip(u, 0, total))
            j = min(int(np.searchsorted(s["cum"], u, side="right")) - 1, len(s["cum"]) - 2)
            f = (u - s["cum"][j]) / max(s["cum"][j + 1] - s["cum"][j], 1e-9)
            q = s["pts"][j] + f * (s["pts"][j + 1] - s["pts"][j])
            return F.p(float(q[0]), float(q[1]))

        def piece(m, u0, u1, op):
            if u1 - u0 < 1e-4 or op <= 0:
                m.set_stroke(opacity=0)
                return
            m.set_points_as_corners([at(u) for u in np.linspace(u0, u1, 4)]).set_stroke(opacity=op)

        def drive(t):
            u = np.interp(t, s["times"], s["ends"])
            gone = float(np.clip((t - T_arr) / fade, 0, 1))          # after arrival: head fades, trail drains
            vis = 0.0 if t <= 0 else 1.0 - gone
            p = at(u)
            head.move_to(p).set_fill(opacity=vis).set_stroke(opacity=vis if s["dashed"] else 0)
            glow.move_to(p).set_fill(opacity=0.22 * vis)
            u_tail = u - TRAIL * (1 - gone)
            if s["dashed"]:
                k0 = int(np.floor(max(u_tail, 0) / period))
                for i, m in enumerate(trail):
                    a, b = (k0 + i) * period, (k0 + i) * period + DASH_LEN
                    a, b = max(a, u_tail, 0), min(b, u)
                    piece(m, a, b, 0.6 * vis * float(np.clip((b - u_tail) / TRAIL, 0, 1)))
            elif u - max(u_tail, 0) < 1e-3 or vis <= 0:
                trail[0].set_stroke(opacity=0)
            else:                                   # one piece, opacity gradient 0 (tail) -> 0.5 (head)
                pts = [at(x) for x in np.linspace(max(u_tail, 0), u, 12)]
                trail[0].set_points_as_corners(pts).set_stroke([col, col], opacity=[0.0, 0.5 * vis])
                trail[0].set_sheen_direction(normalize(pts[-1] - pts[0]))
            r = float(np.clip((t - T_arr) / (2 * fade), 0, 1))       # arrival ping at the last node
            ping.move_to(at(total)).set(width=2 * (0.1 + 0.3 * r)).set_stroke(opacity=0.8 * (1 - r) if r > 0 else 0)
        drive(0.0)
        return mobs, drive

    def _flash_path(self, k):
        g = VMobject().set_points_as_corners([self._p(q) for q in self.G[k]]).set_stroke(C.yellow, 6)
        return PassingFlash(g, time_width=0.35, run_time=0.8)

    def _dim(self, level):
        """dim_to animations: lines (paths, node dots) to level(key); texts to min(level, TEXT_DIM) when dimmed;
        level None = untouched."""
        anims = []
        for k, m in self._parts():
            f = level(k)
            if f is None:
                continue
            ft = f if f >= 1 else min(f, TEXT_DIM)
            if self.node.get(k) is m:
                anims += [dim_to(m[0], f), dim_to(m[1], ft)]
            else:
                anims.append(dim_to(m, f if m in self.paths_g else ft))
        return anims

    def _parts(self):
        """(key, mobject) of everything shown, for highlight / fade / only / hide."""
        out_ = [(k, m) for k, m in self.path.items()] + [(k, m) for k, m in self.tag.items()]
        out_ += [(k, m) for k, m in self.node.items()] + [("badges", m) for m in self.badge.values()]
        out_ += [("stamps", m) for v in self.stamp.values() for m in v] + [("totals", m) for m in self.total.values()]
        for k, m in out_:
            m.parent_g = self.paths_g if m in self.paths_g else self.nodes_g if m in self.nodes_g else self.texts_g
        return out_

    def _forget(self, k, m):
        for d in (self.path, self.tag, self.node, self.badge, self.total):
            for kk in [kk for kk, v in d.items() if v is m]:
                del d[kk]
        for v in self.stamp.values():
            if m in v:
                v.remove(m)


def _arc(p0, p2, bulge, n=240):
    """Quadratic arc p0 -> p2 (control = midpoint + bulge x left normal), resampled evenly by arc length."""
    d = p2 - p0
    p1 = (p0 + p2) / 2 + bulge * np.array([-d[1], d[0]]) / np.linalg.norm(d)
    s = np.linspace(0, 1, 600)[:, None]
    pts = (1 - s) ** 2 * p0 + 2 * s * (1 - s) * p1 + s ** 2 * p2
    cum = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    u = np.linspace(0, cum[-1], n)
    return np.stack([np.interp(u, cum, pts[:, 0]), np.interp(u, cum, pts[:, 1])], axis=1)


def _box(m):
    return m.get_left()[0], m.get_right()[0], m.get_bottom()[1], m.get_top()[1]

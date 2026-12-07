"""Shared diagrams: MoneyFlow (who pays whom), ProfileCard + profile_row, Scoreboard (two columns), Layers (two
planes), plus step plumbing (step/into/out) and small helpers (wrap, text_lines, path_arrow, glow).

    from vkit.diagrams import *       # also re-exports manim + vkit.style

Every diagram is a VGroup (place it like any mobject; designed for full-frame use at scale 1, so prefer shift() to
scale()). Its step methods return animations for narration marks. Pieces created by a step join the diagram only when
that step starts: nothing shows up early, and later moves or a FadeOut of the diagram take them along. Build each step
right when you play it, because steps read the diagram's current state:

    mf = MoneyFlow(nodes, flows)
    self.play_at("who", mf.intro())
    self.play_at("pays", mf.flow("pay"))

Write your own diagrams the same way (subclass VGroup, methods return step(self, ...)). Cheat-sheet: prompts/library_api.md.
"""
from manim.animation.animation import prepare_animation

from vkit.style import *

# ------------------------------------------------------------------------------------------ step plumbing


def step(owner, *anims, **kw):
    """AnimationGroup bound to a diagram (group=owner), so playing it never re-parents diagram pieces in the scene.
    The diagram's updaters keep running during the step (manim's AnimationGroup would suspend the whole group);
    each sub-animation still suspends its own mobject. suspend_mobject_updating=True restores manim's behaviour."""
    kw.setdefault("suspend_mobject_updating", False)
    return AnimationGroup(*anims, group=owner, **kw)


def into(parent, anim, *mobs):
    """Attach `mobs` (default: anim's mobject) to `parent` (a group inside a diagram) the moment the animation starts:
    into(self.over, FadeIn(label)); into(self.over, AnimationGroup(Create(a), FadeIn(b)), a, b)."""
    anim = prepare_animation(anim)
    setup, mobs = anim._setup_scene, mobs or (anim.mobject,)

    def _setup(scene):
        parent.add(*mobs)
        setup(scene)
    anim._setup_scene = _setup
    return anim


def out(parent, *mobs, anim=None, **kw):
    """Fade `mobs` out (or play `anim` on them) and detach them from `parent` when the animation starts:
    out(self.over, arrow, label, shift=0.2 * UP)."""
    if not mobs:
        return Wait(0.05)
    anim = prepare_animation(anim or FadeOut(VGroup(*mobs), **kw))
    setup, clean = anim._setup_scene, anim.clean_up_from_scene

    def _setup(scene):
        parent.remove(*mobs)
        scene.add(*mobs)
        setup(scene)

    def _clean(scene):
        clean(scene)
        scene.remove(*mobs)
    anim._setup_scene, anim.clean_up_from_scene = _setup, _clean
    return anim


# ------------------------------------------------------------------------------------------ small helpers


def text_lines(text, size=FS.small, color=C.text, buff=0.09, edge=ORIGIN, **kw):
    """'\\n'-separated text as a VGroup of lines, centred (edge=ORIGIN) or left-aligned (edge=LEFT)."""
    return VGroup(*[T(s, size, color, **kw) for s in text.split("\n")]).arrange(DOWN, buff=buff, aligned_edge=edge)


def wrap(text, size, width):
    """Greedy word wrap: '\\n'-joined lines no wider than `width` when set with T(..., size). Words of 1-2 characters
    ("a", "of", ">", "10") stay with the next word."""
    words = []
    for w in text.split():
        if words and len(words[-1].split()[-1]) <= 2:
            words[-1] += " " + w
        else:
            words.append(w)
    rows, cur = [], ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if cur and T(cand, size).width > width:
            rows.append(cur)
            cur = w
        else:
            cur = cand
    return "\n".join(rows + [cur])


def path_arrow(start, end, d0=RIGHT, d1=RIGHT, color=C.dim, width=3.5, dashed=False, bend=0.8, tip=0.2):
    """Smooth arrow leaving `start` along d0 and arriving at `end` along d1 (cubic Bezier). dashed=True for implied
    links. Returns VGroup(body, tip): self.play(Create(a))."""
    start, end = np.array(start, dtype=float), np.array(end, dtype=float)
    d0, d1 = normalize(np.array(d0, dtype=float)), normalize(np.array(d1, dtype=float))
    e = end - d1 * tip * 0.85
    h = np.linalg.norm(e - start) * bend / 2
    body = CubicBezier(start, start + d0 * h, e - d1 * h, e).set_stroke(color, width)
    if dashed:
        body = DashedVMobject(body, num_dashes=max(6, int(body.get_arc_length() / 0.17)), dashed_ratio=0.58)
        body.set_stroke(color, width)
    head = Triangle().set_stroke(width=0).set_fill(color, 1).stretch_to_fit_width(tip * 0.85).stretch_to_fit_height(tip)
    head.rotate(angle_of_vector(d1) - PI / 2)
    head.shift(end - head.get_vertices()[0])
    return VGroup(body, head)


def glow(mob, color, widths=(9, 17, 27), opacities=(0.26, 0.12, 0.05)):
    """Soft halo: outline copies of `mob` with growing width and fading opacity (put it behind mob)."""
    return VGroup(*[mob.copy().set_fill(opacity=0).set_stroke(color, w, o) for w, o in zip(widths, opacities)])


# ======================================================================================== money flow


class _Coins(Animation):
    """Coin dots streaming along `path` (each travels it once, staggered); added and removed by the animation."""

    def __init__(self, path, n, color=C.gain, radius=0.075, stagger=0.55, **kw):
        self.pts = np.array([path.point_from_proportion(a) for a in np.linspace(0, 1, 160)])
        self.stagger = stagger
        coins = VGroup(*[Circle(radius, stroke_color=C.bg, stroke_width=1.5, fill_color=color, fill_opacity=1)
                         for _ in range(n)])
        super().__init__(coins, introducer=True, remover=True, rate_func=linear, **kw)

    def interpolate_mobject(self, alpha):
        n = len(self.mobject)
        for k, c in enumerate(self.mobject):
            t = np.clip((alpha - self.stagger * k / max(n - 1, 1)) / (1 - self.stagger), 0, 1)
            x = smooth(t) * (len(self.pts) - 1)
            j = min(int(x), len(self.pts) - 2)
            c.move_to(self.pts[j] + (x - j) * (self.pts[j + 1] - self.pts[j]))
            o = float(np.clip(min(t, 1 - t) * 12, 0, 1))
            c.set_fill(opacity=o).set_stroke(opacity=o)


class MoneyFlow(VGroup):
    """Who pays whom (or any flow of a quantity): nodes (icon in a ring + label) and streams between them. A stream is
    a translucent curved band, width ∝ amount (the largest stream is 24 px wide), with coin dots flowing along it; a
    stream with several sources merges at a junction node first.
        nodes = {"users": dict(icon="crowd", label="users", color=C.sand, pos=(-4.75, 1.45)),
                 "vendor": dict(icon="office", label="vendor", color=C.sky, pos=(0, 1.45)),
                 "cloud": dict(icon="tower", label="cloud", sub="GPU hours", color=C.orange, pos=(4.75, 1.45)),
                 "tax": dict(icon="bank", label="state", color=C.text, pos=(0, -2.35)),
                 "j": dict(pos=(0, -1.05))}                 # node without icon = invisible junction
        flows = {"pay": dict(src="users", dst="vendor", amount=208e3, label=kusd(208e3), sub="subscriptions"),
                 "gpu": dict(src="vendor", dst="cloud", amount=113e3, label=kusd(113e3)),
                 "tax": dict(src=("users", "vendor", "cloud"), amount=(26e3, 48e3, 22e3), via="j", dst="tax",
                             label="taxes\n" + kusd(96e3))}
        mf = MoneyFlow(nodes, flows)
        self.play(mf.intro()); self.play(mf.flow("pay")); self.play(mf.note("vendor", "margin 45 %"))
        self.play(mf.flow("gpu")); self.play(mf.flow("tax"))
    flow spec keys: src (key or tuple), dst, amount (number or tuple per src), label, sub, bend, via (junction)."""

    def __init__(self, nodes, flows, unit=None):
        super().__init__()
        self.amax = max(sum(f["amount"]) if isinstance(f["amount"], tuple) else f["amount"] for f in flows.values())
        self.unit, self.specs = unit or 24 / self.amax, flows
        self.node = {k: self._node(**v) for k, v in nodes.items()}
        self.bands, self.over, self.notes = VGroup(), VGroup(), {}
        self.add(self.bands, *self.node.values(), self.over)

    @staticmethod
    def _node(icon_=None, label="", sub=None, color=C.text, pos=(0, 0), **kw):
        p = np.array([*pos, 0.0])
        icon_ = icon_ or kw.get("icon")
        if icon_ is None:
            return VectorizedPoint(p)
        ring = Circle(0.6, stroke_color=color, stroke_width=2.5, fill_color=color, fill_opacity=0.1).move_to(p)
        txt = text_lines(label, FS.label, C.text).next_to(ring, DOWN, buff=0.2)
        if sub:
            txt.add(text_lines(sub, FS.small, C.dim, buff=0.07).next_to(txt, DOWN, buff=0.12))
        g = VGroup(ring, icon(icon_, 0.66, color).move_to(p), txt)
        g.ring, g.text, g.col = ring, txt, color
        return g

    def intro(self):
        """Participant nodes appear one by one."""
        nodes = [n for n in self.node.values() if len(n)]
        return step(self, LaggedStart(*[FadeIn(n, scale=0.9) for n in nodes], lag_ratio=0.25))

    def _anchor(self, a, b):
        """Point on node a's ring facing node b (or the junction point itself)."""
        na, nb = self.node[a], self.node[b]
        ca, cb = na.get_center() if not len(na) else na.ring.get_center(), nb.get_center() if not len(nb) else nb.ring.get_center()
        return ca if not len(na) else ca + normalize(cb - ca) * (na.ring.width / 2 + 0.12)

    def _band(self, path, amount, tip=True):
        w = amount * self.unit
        band = VGroup(path.copy().set_stroke(C.gain, w, 0.3))
        if tip:
            d = normalize(path.points[-1] - path.points[-2])
            t = max(0.26, w * 0.017)
            head = Triangle().set_stroke(width=0).set_fill(C.gain, 0.3).stretch_to_fit_width(t * 1.25).stretch_to_fit_height(t)
            head.rotate(angle_of_vector(d) - PI / 2)
            head.shift(path.points[-1] + d * t * 0.9 - head.get_vertices()[0])
            band.add(head)
        return band

    def flow(self, name, run_time=2.8):
        """Stream `name` grows from source to destination with coins flowing along it; its label fades in."""
        f = self.specs[name]
        srcs = f["src"] if isinstance(f["src"], tuple) else (f["src"],)
        amts = f["amount"] if isinstance(f["amount"], tuple) else (f["amount"],)
        anims, bands, coin_paths = [], VGroup(), []
        if "via" in f:
            j, dst = self.node[f["via"]].get_center(), self.node[f["dst"]]
            trunk = Line(j, dst.ring.get_top() + UP * 0.3)
            for s, a in zip(srcs, amts):
                st = self.node[s].get_bottom() + DOWN * 0.12
                if s in self.notes:
                    st[1] = min(st[1], self.notes[s].get_bottom()[1] - 0.12)
                trib = CubicBezier(st, st + DOWN * 0.8, j + UP * 0.8, j) if abs(st[0] - j[0]) > 0.01 else Line(st, j)
                bands.add(self._band(trib, a, tip=False))
                coin_paths.append((VMobject().set_points(np.vstack([trib.points, trunk.points])), a))
            bands.add(self._band(trunk, sum(amts)))
            lab_at, lab_dir = trunk.get_center(), RIGHT
        else:
            a, b = self._anchor(srcs[0], f["dst"]), self._anchor(f["dst"], srcs[0])
            path = ArcBetweenPoints(a, b, angle=-f.get("bend", 0.75))
            bands.add(self._band(path, amts[0]))
            coin_paths.append((path, amts[0]))
            lab_at, lab_dir = path.point_from_proportion(0.5), UP
        lab = text_lines(f["label"], FS.label, C.gain)
        if f.get("sub"):
            lab.add(T(f["sub"], FS.small, C.dim).next_to(lab, DOWN, buff=0.1))
        lab.next_to(lab_at, lab_dir, buff=0.25 + max(a for a in amts) * self.unit / 200)
        for p, a in coin_paths:
            anims.append(_Coins(p, max(3, round(23 * a / self.amax)), run_time=run_time))
        return step(self, *[into(self.bands, Create(bd, run_time=run_time * 0.45)) for bd in bands], *anims,
                    into(self.over, FadeIn(lab, shift=0.1 * lab_dir, run_time=run_time * 0.5)))

    def note(self, node, text, color=C.gain):
        """Small line under a node's label (replaces that node's previous note): mf.note("vendor", "margin 45 %")."""
        n = self.node[node]
        t = T(text, FS.small, color).next_to(n.text, DOWN, buff=0.16)
        old = self.notes.get(node)
        self.notes[node] = t
        new = AnimationGroup(into(self.over, FadeIn(t, shift=0.1 * DOWN)), Indicate(n.ring, color=n.col, scale_factor=1.12))
        return step(self, Succession(out(self.over, old, shift=0.1 * UP, run_time=0.4), new) if old else new)

    def focus(self, node):
        """Pulse a node's ring."""
        n = self.node[node]
        return step(self, Indicate(VGroup(n.ring, n[1]), color=n.col, scale_factor=1.15))


# ================================================================================ profile cards


class ProfileCard(VGroup):
    """Profile card (a person, a model, a product). Collapsed: icon badge, bold name, dim period and role, centred. expand() grows
    it into a large card at `center`; line() / lines() reveal checkmark bullets one by one; collapse() puts it back.
    Pieces: card.panel, card.badge, card.name_t, card.period_t, card.role_t, card.bullets.
        cards = profile_row([ProfileCard("Model A", "2024–2025", lines=["fast on short tasks", ...],
                                         icon="robot", role="open weights, 70B; ...", color=C.sky), ...])
        self.play(LaggedStart(*[c.intro() for c in cards], lag_ratio=0.2))
        self.play(cards[0].expand(), FadeOut(cards[1]), FadeOut(cards[2])); self.play(cards[0].line())
    """
    BIG_W = 12.2

    def __init__(self, name, period, lines=(), icon="person", role="", color=C.text, width=4.05):
        super().__init__()
        self.args = dict(name=name, period=period, icon=icon, role=role, color=color)
        self.items, self.w, self.big, self.h_min = list(lines), width, False, 0
        self.panel, self.badge, self.name_t, self.period_t, self.role_t = self._skeleton(False, ORIGIN)
        self.bullets, self.pending = VGroup(), []
        self.add(self.panel, self.badge, self.name_t, self.period_t, self.role_t, self.bullets)

    def _skeleton(self, big, center):
        a = self.args
        w, k = (self.BIG_W, 1.3) if big else (self.w, 1.0)
        badge = VGroup(Circle(0.42 * k, stroke_color=a["color"], stroke_width=2.5, fill_color=a["color"],
                              fill_opacity=0.12), icon(a["icon"], 0.5 * k, a["color"]))
        if big:
            name = text_lines(a["name"], FS.subtitle, weight=BOLD)
            period = T(a["period"], FS.label, C.dim)
            top = VGroup(badge, VGroup(name, period).arrange(DOWN, aligned_edge=LEFT, buff=0.1)).arrange(RIGHT, buff=0.3)
            role = text_lines(wrap(a["role"], FS.label, w - 0.7), FS.label, C.text, edge=LEFT)
            body = VGroup(top, role).arrange(DOWN, aligned_edge=LEFT, buff=0.26)
        else:
            name = text_lines(wrap(a["name"], FS.label, w - 0.4), FS.label, weight=BOLD)
            period = T(a["period"], FS.small, C.dim)
            role = text_lines(wrap(a["role"], FS.small, w - 0.5), FS.small, C.dim)
            body = VGroup(badge, name, period, role).arrange(DOWN, buff=0.16)
            role.shift(DOWN * 0.12)
        self._bul = VGroup()
        if big and self.items:
            for t in self.items:
                tx = text_lines(wrap(t, FS.label, w - 1.5), FS.label, C.text, edge=LEFT)
                self._bul.add(VGroup(icon("check", 0.36, C.gain, width=3.5).next_to(tx[0], LEFT, buff=0.24), tx))
            self._bul.arrange(DOWN, aligned_edge=LEFT, buff=0.24).next_to(body, DOWN, buff=0.42, aligned_edge=LEFT)
            self._bul.shift(RIGHT * 0.3)
        content = VGroup(body, self._bul)
        pn = panel(w, content.height + 0.7 if big else max(content.height + 0.6, self.h_min)).move_to(center)
        content.move_to(pn)
        if big:
            content.align_to(pn, LEFT).shift(RIGHT * 0.34)
        return pn, badge, name, period, role

    def intro(self):
        return step(self, FadeIn(self.panel, shift=0.2 * UP), FadeIn(VGroup(self.badge, self.name_t, self.period_t,
                                                                             self.role_t), shift=0.2 * UP), lag_ratio=0.2)

    def _morph(self, big, center):
        """Panel and badge morph; name, period and role cross-fade while moving to their new places."""
        sk = self._skeleton(big, center)
        anims = [Transform(self.panel, sk[0]), Transform(self.badge, sk[1])]
        for k, new in zip(("name_t", "period_t", "role_t"), sk[2:]):
            old = getattr(self, k)
            setattr(self, k, new)
            anims += [out(self, old, anim=FadeOut(old, target_position=new)), into(self, FadeIn(new, target_position=old))]
        self.big = big
        return anims

    def expand(self, center=ORIGIN):
        """Grow into the large card at `center` (default: frame centre); remembers where it was."""
        self.home = self.panel.get_center()
        anims = self._morph(True, center)
        self.pending = list(self._bul)
        return step(self, *anims)

    def collapse(self):
        """Back to the small card at its old place; bullets fade."""
        bullets = list(self.bullets)
        anims = self._morph(False, self.home)
        self.pending = []
        return step(self, out(self.bullets, *bullets, run_time=0.4), *anims)

    def line(self, i=0):
        """Next pending checkmark line appears (i-th of the remaining ones); the card must be expanded."""
        b = self.pending.pop(i)
        return step(self, into(self.bullets, AnimationGroup(Create(b[0]), FadeIn(b[1], shift=0.2 * RIGHT),
                                                             lag_ratio=0.3), b))

    def lines(self):
        """All remaining lines, one by one."""
        return step(self, LaggedStart(*[self.line() for _ in list(self.pending)], lag_ratio=0.6))


def profile_row(cards, y=0.0, buff=0.35):
    """Collapsed cards side by side, centred at height y, equal heights; returns VGroup(cards)."""
    h = max(c.panel.height for c in cards)
    for c in cards:
        c.h_min = h
        c.panel.stretch_to_fit_height(h)
    return VGroup(*cards).arrange(RIGHT, buff=buff).move_to([0, y, 0])


# ===================================================================================== scoreboard

class Scoreboard(VGroup):
    """Two-column board, e.g. "what works" (C.gain) / "what breaks" (C.loss); rows (icon + short text + dim note) appear
    one by one. Rows are (icon, colour, text, note or None); side keys are "earn" (left) and "pay" (right);
    sb.rows["earn"][i] for custom callouts.
        sb = Scoreboard([("check", C.gain, "caching", "3x faster")], [("skull", C.loss, "flaky tests", None)],
                        titles=("what works", "what breaks"))
        self.play(sb.intro()); self.play(sb.show("earn", 0)); ...; self.play(sb.show("pay"))   # all right rows
    """

    def __init__(self, earn, pay, titles, width=12.8, top=2.55, gap=0.42):
        super().__init__()
        cw = width / 2
        self.rows, heads, rules, low = {}, VGroup(), VGroup(), top
        for side, rows, title, col, ico, x in (("earn", earn, titles[0], C.gain, "up", -cw / 2),
                                               ("pay", pay, titles[1], C.loss, "down", cw / 2)):
            heads.add(VGroup(icon(ico, 0.5, col), T(title, FS.subtitle, col)).arrange(RIGHT, buff=0.22)
                      .move_to([x, top, 0]))
            rules.add(Line([x - cw / 2 + 0.3, top - 0.48, 0], [x + cw / 2 - 0.3, top - 0.48, 0], color=C.faint,
                           stroke_width=2))
            x0, y, self.rows[side] = x - cw / 2 + 0.3, top - 0.85, []
            for ic, c, txt, note in rows:
                t = text_lines(wrap(txt, FS.label, cw - 1.5), FS.label, C.text, edge=LEFT)
                if note:
                    t.add(text_lines(wrap(note, FS.small, cw - 1.5), FS.small, C.dim, edge=LEFT).next_to(
                        t, DOWN, buff=0.1, aligned_edge=LEFT))
                t.align_to([x0 + 1.0, 0, 0], LEFT).align_to([0, y, 0], UP)
                self.rows[side].append(VGroup(icon(ic, 0.52, c).move_to([x0 + 0.45, t[0].get_y(), 0]), t))
                y = t.get_bottom()[1] - gap
            low = min(low, y)
        heads[1].shift((baseline(heads[0][1]) - baseline(heads[1][1])) * UP)      # titles on one baseline
        self.divider = Line([0, top + 0.3, 0], [0, low + gap - 0.1, 0], color=C.faint, stroke_width=2)
        self.heads, self.rules, self.shown = heads, rules, VGroup()
        self.add(heads, rules, self.divider, self.shown)

    def intro(self):
        return step(self, FadeIn(self.heads, shift=0.15 * DOWN), Create(self.rules), Create(self.divider),
                    lag_ratio=0.3)

    def show(self, side, i=None):
        """Row i of "earn"/"pay" appears (all rows of that side, one by one, if i is None)."""
        rows = self.rows[side] if i is None else [self.rows[side][i]]
        return step(self, LaggedStart(*[into(self.shown, AnimationGroup(
            FadeIn(r[0], scale=0.6), FadeIn(r[1], shift=0.25 * RIGHT), lag_ratio=0.25), r) for r in rows], lag_ratio=0.5))


# ========================================================================================= layers


class Layers(VGroup):
    """Two translucent horizontal planes (two levels of a system: "hardware" over "software", "macro" over "micro").
    Steps: intro, glow(i) (0 = top, 1 = bottom; the other dims), calm, meet(text) (planes slide together and their
    overlap lights up), merge(text) (one plane), apart.
        ly = Layers(("product: what users see", "infra: what actually runs"), (C.sand, C.sky), ("crowd", "stack"))
        self.play(ly.intro()); self.play(ly.glow(1)); ...; self.play(ly.meet("where latency hides"))
    """

    def __init__(self, labels, colors, icons, width=9.4, depth=1.5, skew=1.6, gap=2.3,
                 center=ORIGIN + 0.1 * DOWN):
        super().__init__()
        labs = [VGroup(icon(ic, 0.5, col), T(txt, FS.label, C.text)).arrange(RIGHT, buff=0.25)
                for txt, col, ic in zip(labels, colors, icons)]
        self.w, self.d, self.s, self.c = max(width, max(lb.width for lb in labs) + 1.3), depth, skew, np.array(center)
        self.ys = [gap / 2, -gap / 2]
        self.layer = []
        for lab, col, y in zip(labs, colors, self.ys):
            plane = self._plane(y, col)
            lab.move_to(plane)
            g = VGroup(plane, lab)
            g.plane, g.label, g.col = plane, lab, col
            self.layer.append(g)
        self.over = VGroup()
        self.add(*self.layer, self.over)

    def _plane(self, y, col, fill=0.14):
        w, d, s = self.w, self.d, self.s
        pts = [[-w / 2 + s / 2, d / 2, 0], [w / 2 + s / 2, d / 2, 0], [w / 2 - s / 2, -d / 2, 0],
               [-w / 2 - s / 2, -d / 2, 0]]
        return Polygon(*pts, stroke_color=col, stroke_width=2.5, stroke_opacity=0.85, fill_color=col,
                       fill_opacity=fill).shift(self.c + UP * y)

    def intro(self):
        return step(self, *[AnimationGroup(DrawBorderThenFill(g.plane), FadeIn(g.label, shift=0.15 * UP))
                            for g in self.layer], lag_ratio=0.45)

    def glow(self, i):
        """Layer i lights up (0 = top, 1 = bottom); the other one dims."""
        g, o = self.layer[i], self.layer[1 - i]
        halo = glow(g.plane, g.col)
        self.halo = halo
        return step(self, out(self.over, *self.over, run_time=0.5), into(self.over, FadeIn(halo)),
                    g.plane.animate.set_fill(opacity=0.3).set_stroke(width=4, opacity=1), g.label.animate.set_opacity(1),
                    o.plane.animate.set_fill(opacity=0.05).set_stroke(opacity=0.3), o.label.animate.set_opacity(0.4))

    def calm(self):
        """Both layers back to normal, halos off."""
        return step(self, out(self.over, *self.over, run_time=0.5), *[a for g in self.layer for a in (
            g.plane.animate.set_fill(opacity=0.14).set_stroke(width=2.5, opacity=0.85), g.label.animate.set_opacity(1))])

    def _move(self, ys):
        anims = []
        for g, y0, y1 in zip(self.layer, self.ys, ys):
            anims.append(g.animate.shift(UP * (y1 - y0)))
        self.ys = list(ys)
        return anims

    def meet(self, text=None, overlap=0.42):
        """Planes slide together until they overlap by `overlap` of their depth; the overlap strip glows white and an
        optional caption appears on it."""
        h = self.d * (1 - overlap) / 2
        anims = [out(self.over, *self.over, run_time=0.4)] + self._move([h, -h])
        d, s, w = self.d, self.s, self.w
        yb, yt = -h + d / 2 - overlap * d, -h + d / 2   # overlap band in plane coordinates (relative to centre)
        xl = lambda y: -w / 2 + s * (y + h) / d       # left edge of the lower plane
        xr = lambda y: w / 2 + s * (y - h) / d        # right edge of the upper plane
        strip = Polygon([xl(yb), yb, 0], [xr(yb), yb, 0], [xr(yt), yt, 0], [xl(yt), yt, 0], stroke_color=C.white,
                        stroke_width=3, fill_color=C.white, fill_opacity=0.12).shift(self.c)
        halo = glow(strip, C.white)
        extra = [into(self.over, AnimationGroup(FadeIn(halo), FadeIn(strip)), halo, strip)]
        if text:
            cap = T(text, FS.label, C.white, weight=BOLD).move_to(strip)
            extra.append(into(self.over, FadeIn(cap, shift=0.2 * LEFT)))
        for g in self.layer:
            anims.append(g.label.animate.shift(UP * (0.42 if g is self.layer[0] else -0.42) * d))
        return step(self, AnimationGroup(*anims, run_time=1.4), *extra, lag_ratio=0.7)

    def merge(self, text=None):
        """Both planes become one (labels stack inside; optional new caption replaces them)."""
        anims = [out(self.over, *self.over, run_time=0.4)] + self._move([0, 0])
        lab = VGroup(*[g.label for g in self.layer])
        tgt = VGroup(*[g.label.copy() for g in self.layer]).arrange(DOWN, buff=0.18).move_to(self.c)
        anims += [Transform(a, b) for a, b in zip(lab, tgt)]
        if text:
            cap = T(text, FS.subtitle, C.white).next_to(self.layer[0].plane, UP, buff=0.35)
            anims.append(into(self.over, FadeIn(cap, shift=0.15 * DOWN)))
        return step(self, *anims)

    def apart(self, gap=2.3):
        """Back to two separate layers."""
        anims = [out(self.over, *self.over, run_time=0.4)] + self._move([gap / 2, -gap / 2])
        for g, y in zip(self.layer, self.ys):
            anims.append(g.label.animate.move_to(self._plane(y, g.col).get_center()))
        return step(self, *anims)

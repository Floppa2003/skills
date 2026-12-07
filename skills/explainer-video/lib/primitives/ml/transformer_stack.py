"""Transformer diagram: token row, stacked "attention + MLP" layers, output node; causal arcs, mirror-and-average.

    from primitives.ml.transformer_stack import TransformerStack, transformer_icon
    net = TransformerStack(10, n_layers=4)                 # or tokens=["The", "cat", "sat", ...] (labels under squares)
    self.play(net.assemble())                              # tokens pop in, columns rise, layers drop, output appears
    self.play(net.dims(["6 layers", "width 256", "8 heads", "5M parameters"]))
    self.play(net.causal())                                # arcs from the last token to every earlier one; later dim
    self.play(net.clear())
    self.play(net.mirror("mirrored input"))                # row flips (glyph="book": ask <-> bid), 2nd dashed output
    self.play(net.average("average"))                      # row flips back, both outputs merge

Parts: .tokens (VGroup(body[, word]) each; body = VGroup(box[, ask, bid])), .cols, .layers (VGroup(box, text, number) each), .arrow, .out, .over (arcs, dims, 2nd output);
.xs (token x), .y_tok. glyph="book" draws a tiny two-bar order-book glyph in each token (ask on top, bid below) so the
mirror flip is visible; glyph=None = plain squares. transformer_icon(): small static version (FadeIn it).
Geometry: centre = middle of the layer stack; the token row sits 2.55 below, the output 2.25 above; the dims column
needs ~3.5 units right of the stack (default width 7 at x = -1.4 leaves it).

Source: transformers film, common/net.py Net, net_icon (2026-11-09); adapted 2026-11-11.
"""
from primitives.story.fades import Dim
from vkit.diagrams import *


def _node(text, color, dashed=False):
    t = T(text, FS.label, C.text)
    r = RoundedRectangle(width=max(t.width + 0.5, 1.6), height=0.56, corner_radius=0.2, stroke_color=color,
                         stroke_width=2.5, fill_color=C.panel, fill_opacity=1)
    if dashed:
        r = DashedVMobject(r, num_dashes=28, dashed_ratio=0.6)
    return VGroup(r, t.move_to(r))


class TransformerStack(VGroup):
    def __init__(self, tokens=10, n_layers=4, width=7.0, center=LEFT * 1.4 + DOWN * 0.35, layer_text="attention + MLP",
                 out_text="prediction", color=C.sky, glyph="book", seed=3):
        super().__init__()
        words = tokens if isinstance(tokens, (list, tuple)) else None
        n = len(words) if words else tokens
        rng = np.random.default_rng(seed)
        self.color = color
        cx, cy = center[0], center[1]
        self.slot = width / n
        s = min(0.52, self.slot * 0.72)
        xs = cx - width / 2 + self.slot * (np.arange(n) + 0.5)
        self.xs, self.y_tok = xs, cy - 2.55
        self.tokens = VGroup()
        for k, x in enumerate(xs):
            box = RoundedRectangle(width=s, height=s, corner_radius=0.07, stroke_color=color, stroke_width=2.5,
                                   fill_color=color, fill_opacity=0.14)
            body = VGroup(box)
            if glyph == "book":
                a, b = rng.uniform(0.3, 0.8, 2) * (s - 0.14)
                ask = Rectangle(width=a, height=s * 0.18, stroke_width=0, fill_color=color, fill_opacity=1)
                bid = Rectangle(width=b, height=s * 0.18, stroke_width=0, fill_color=C.dim, fill_opacity=1)
                ask.move_to(box).align_to(box, LEFT).shift(RIGHT * 0.07 + UP * s * 0.17)
                bid.move_to(box).align_to(box, LEFT).shift(RIGHT * 0.07 + DOWN * s * 0.17)
                body.add(ask, bid)
            tok = VGroup(body.move_to([x, self.y_tok, 0]))
            if words:
                tok.add(T(words[k], FS.small, C.text).next_to(box, DOWN, buff=0.14))
            self.tokens.add(tok)
        if words:
            align_baselines([t[1] for t in self.tokens])
        self.layers = VGroup()
        for i in range(n_layers):
            r = RoundedRectangle(width=width + 0.3, height=0.58, corner_radius=0.14, stroke_color=color,
                                 stroke_width=2.5, fill_color=C.panel, fill_opacity=1).move_to([cx, cy - 1.4 + i * 0.78, 0])
            num = T(str(i + 1), FS.small, C.dim).move_to(r).align_to(r, LEFT).shift(RIGHT * 0.25)
            self.layers.add(VGroup(r, T(layer_text, FS.label, C.text).move_to(r), num))
        top = self.layers[-1][0].get_top()[1]
        self.cols = VGroup(*[Line([x, self.y_tok + s / 2, 0], [x, self.layers[0][0].get_bottom()[1], 0], color=C.faint,
                                  stroke_width=2) for x in xs]).set_z_index(-1)
        self.out = _node(out_text, color).move_to([xs[-1], cy + 2.25, 0])
        self.top_pt = np.array([xs[-1], top, 0])
        self.arrow = arrow(self.top_pt, self.out.get_bottom(), color)
        self.over = VGroup()
        self.add(self.cols, self.tokens, self.layers, self.arrow, self.out, self.over)

    def assemble(self, run_time=4.0):
        """Tokens pop in left to right, token columns rise, layers drop in one by one, then the output."""
        toks = LaggedStart(*[FadeIn(t, shift=0.2 * UP) for t in self.tokens], lag_ratio=0.12)
        layers = LaggedStart(*[FadeIn(l, shift=0.5 * DOWN) for l in self.layers], lag_ratio=0.55)
        return step(self, AnimationGroup(toks, AnimationGroup(Create(self.cols), layers, lag_ratio=0.1),
                                         AnimationGroup(GrowArrow(self.arrow), FadeIn(self.out, shift=0.2 * DOWN),
                                                        lag_ratio=0.3), lag_ratio=0.85), run_time=run_time)

    def dims(self, lines, run_time=1.6):
        """Column of size labels right of the stack (the last line in the stack colour)."""
        g = VGroup(*[T(s, FS.label, self.color if i == len(lines) - 1 else C.text) for i, s in enumerate(lines)])
        g.arrange(DOWN, aligned_edge=LEFT, buff=0.32).next_to(self.layers, RIGHT, buff=0.6).align_to(self.layers, UP)
        return step(self, into(self.over, LaggedStart(*[FadeIn(t, shift=0.2 * LEFT) for t in g], lag_ratio=0.35), g),
                    run_time=run_time)

    def _arcs(self):
        return [m for m in self.over if getattr(m, "_arcs", False)]

    def causal(self, j=None, run_time=1.6):
        """Causal attention of token j (default: the last): arcs to every earlier token; tokens after j dim."""
        j = len(self.tokens) - 1 if j is None else j
        top = self.y_tok + self.tokens[0][0].height / 2 + 0.04
        arcs = VGroup()
        for i in range(j - 1, -1, -1):
            c, sag = (j - i) * self.slot, min(0.55, 0.14 + 0.06 * (j - i))
            a = ArcBetweenPoints([self.xs[j], top, 0], [self.xs[i], top, 0], angle=4 * np.arctan(2 * sag / c))
            a.set_stroke(self.color, 2.5, opacity=0.9).add_tip(tip_length=0.13, tip_width=0.13)
            arcs.add(a)
        arcs._arcs = True
        old = self._arcs()
        anims = [out(self.over, *old, run_time=0.3)] if old else []
        anims += [Dim(t, 0.25 if k > j else 1) for k, t in enumerate(self.tokens)]
        anims.append(into(self.over, LaggedStart(*[Create(a) for a in arcs], lag_ratio=0.12), arcs))
        return step(self, *anims, run_time=run_time)

    def clear(self, run_time=0.6):
        """Arcs off, tokens back to full opacity."""
        return step(self, out(self.over, *self._arcs()), *[Dim(t, 1) for t in self.tokens], run_time=run_time)

    def _flip(self, dim):
        return [a for t in self.tokens for a in (Rotate(t[0], PI, axis=RIGHT, about_point=t[0].get_center()),
                                                  Dim(t[0][0], dim))]

    def mirror(self, text="mirrored", run_time=1.8):
        """Input row flips vertically and dims (the mirrored input); the output slides left and a second, dashed
        output appears on its right; the arrow forks to both."""
        self.out2 = _node(text, self.color, dashed=True)
        d = (self.out.width + self.out2.width) / 2 + 0.3
        c = self.out.get_center()
        self.out2.move_to(c + RIGHT * d / 2)
        fork = VGroup(*[arrow(self.top_pt, c + sd * d / 2 + DOWN * 0.28, self.color) for sd in (LEFT, RIGHT)])
        self.home, old, self.arrow = c, self.arrow, fork
        return step(self, *self._flip(0.45), out(self, old, run_time=0.5), into(self, FadeIn(fork, run_time=0.8)),
                    AnimationGroup(self.out.animate.move_to(c + LEFT * d / 2),
                                   into(self.over, FadeIn(self.out2, shift=0.4 * LEFT), self.out2), lag_ratio=0.55),
                    run_time=run_time)

    def average(self, text="average", run_time=1.8):
        """Row flips back; the two outputs slide together and merge into one node."""
        h = self.home
        merged = _node(text, self.color).move_to(h)
        one = arrow(self.top_pt, merged.get_bottom(), self.color)
        old_out, old2, fork = self.out, self.out2, self.arrow
        self.out, self.arrow = merged, one
        merge = AnimationGroup(
            AnimationGroup(out(self, old_out, anim=FadeOut(old_out, target_position=h, scale=0.7)),
                           out(self.over, old2, anim=FadeOut(old2, target_position=h, scale=0.7)),
                           out(self, fork), into(self, FadeIn(one))),
            into(self, FadeIn(merged, scale=0.8)), lag_ratio=0.9)
        return step(self, *self._flip(1.0), merge, run_time=run_time)


def transformer_icon(height=2.0, color=C.sky):
    """Small static transformer icon: 5 tokens, 4 thin layers, output dot. Place it and FadeIn it."""
    toks = VGroup(*[RoundedRectangle(width=0.24, height=0.24, corner_radius=0.04, stroke_color=color, stroke_width=2,
                                     fill_color=color, fill_opacity=0.25) for _ in range(5)]).arrange(RIGHT, buff=0.1)
    layers = VGroup(*[RoundedRectangle(width=toks.width + 0.24, height=0.2, corner_radius=0.06, stroke_color=color,
                                       stroke_width=2, fill_color=C.panel, fill_opacity=1) for _ in range(4)])
    layers.arrange(UP, buff=0.1).next_to(toks, UP, buff=0.2)
    dot = Dot(radius=0.1, color=color).next_to(layers, UP, buff=0.32).set_x(toks[-1].get_x())
    ln = Line(layers.get_top() * UP + toks[-1].get_x() * RIGHT, dot.get_bottom(), color=color, stroke_width=2)
    cols = VGroup(*[Line(t.get_top(), layers.get_bottom() * UP + t.get_x() * RIGHT, color=C.faint, stroke_width=1.5)
                    for t in toks])
    return VGroup(cols, toks, layers, ln, dot).scale_to_fit_height(height)

"""Autoencoder scheme: input grid -> encoder funnel -> latent vectors -> decoder funnel -> blurred reconstruction.

    from primitives.ml.autoencoder import Autoencoder, heat_grid
    ae = Autoencoder(labels=("encoder", "decoder"), captions=("order book, 1 s", "latent: 8 vectors", "reconstruction"))
    self.play(ae.intro())                      # input, then encoder, latent, decoder, output left to right
    self.play(ae.captions_in())                # captions under input / latent / output
    self.play(Indicate(ae.latent))             # parts: .inp .enc .latent .dec .out .caps

heat_grid(w, h, seed, blur, event) is the stylised input: an order book over time (asks above, bids below a spread
gap, opacity = depth) where at fraction `event` of the time the best bid levels are eaten (event=None: no event).
Monochrome by default (color=C.text): the scheme stays neutral, the project colours the story around it.
scale= shrinks the geometry (labels hidden below 1). Height ~2.4 units at scale 1; width ~12.5.

Source: transformers film, scenes/ch02_lme.py heat, funnel, latent, autoencoder
(2026-11-09); adapted 2026-11-11.
"""
from vkit.diagrams import *


def heat_grid(w, h, seed=0, cols=24, rows=16, blur=0.0, event=0.45, color=C.text):
    rng = np.random.default_rng(seed)
    base = rng.uniform(0.25, 0.9, rows)
    g, cw, ch, mid = VGroup(), w / cols, h / rows, rows // 2
    for c in range(cols):
        after = event is not None and c >= event * cols
        for r in range(rows):                       # r = 0 top
            gap = (r == mid) or (after and mid <= r <= mid + 2)
            v = 0 if gap else np.clip(base[r] + rng.normal(0, 0.12) if c % 5 == 0 or r % 3 else base[r], 0.1, 1)
            v = v * (1 - blur) + 0.5 * blur if v else 0
            g.add(Rectangle(width=cw, height=ch, stroke_width=0, fill_color=color, fill_opacity=0.85 * v)
                  .move_to([(c + 0.5) * cw - w / 2, h / 2 - (r + 0.5) * ch, 0]))
    g.add(Rectangle(width=w, height=h, stroke_color=C.faint, stroke_width=1.5))
    return g


def _funnel(x0, x1, h0, h1, y, label):
    tr = Polygon([x0, y + h0 / 2, 0], [x1, y + h1 / 2, 0], [x1, y - h1 / 2, 0], [x0, y - h0 / 2, 0],
                 stroke_color=C.dim, stroke_width=2, fill_color=C.panel, fill_opacity=1)
    return VGroup(tr, T(label, FS.small, C.dim).move_to(tr))


class Autoencoder(VGroup):
    def __init__(self, labels=("encoder", "decoder"), captions=(), y=0.35, scale=1.0, n_latent=8, seed=1,
                 color=C.text):
        super().__init__()
        s = scale
        lab = labels if s == 1 else ("", "")
        self.inp = heat_grid(2.3 * s, 2.0 * s, seed=seed, color=color).move_to([-5.0 * s, y, 0])
        self.enc = _funnel(-3.5 * s, -1.25 * s, 2.0 * s, 0.85 * s, y, lab[0])
        self.latent = VGroup(*[RoundedRectangle(width=0.9 * s, height=0.085, corner_radius=0.03, stroke_width=0,
                                                fill_color=color, fill_opacity=0.85) for _ in range(n_latent)])
        self.latent.arrange(DOWN, buff=0.06).move_to([0, y, 0])
        self.dec = _funnel(1.25 * s, 3.5 * s, 0.85 * s, 2.0 * s, y, lab[1])
        self.out = heat_grid(2.3 * s, 2.0 * s, seed=seed, blur=0.35, color=color).move_to([5.0 * s, y, 0])
        self.caps = VGroup(*[text_lines(c, FS.small, C.text) for c in captions])
        for c, m in zip(self.caps, (self.inp, self.latent, self.out)):
            c.next_to([m.get_x(), self.inp.get_bottom()[1], 0], DOWN, buff=0.25)
        self.add(self.inp, self.enc, self.latent, self.dec, self.out)

    def intro(self, run_time=1.6):
        return step(self, LaggedStart(*[FadeIn(m, shift=0.2 * RIGHT) for m in
                                        (self.inp, self.enc, self.latent, self.dec, self.out)], lag_ratio=0.25),
                    run_time=run_time)

    def captions_in(self, run_time=0.8):
        return step(self, into(self, LaggedStart(*[FadeIn(c, shift=0.1 * UP) for c in self.caps], lag_ratio=0.3),
                               *self.caps), run_time=run_time)

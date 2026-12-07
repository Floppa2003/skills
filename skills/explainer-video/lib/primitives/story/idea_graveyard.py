"""Idea graveyard: a grid of small cards (name + effect) for ideas that did not help; they drop in, then turn grey.

    from primitives.story.idea_graveyard import IdeaGraveyard
    gv = IdeaGraveyard([("label smoothing", "-0.002"), ("bigger batch", "~ 0"), ("more heads", None), ...], cols=4)
    self.play(gv.drop(range(8)))          # cards 0..7 fall in one by one (bright for a moment), then dim to grey
    self.play(gv.drop())                  # all the remaining ones
    self.play(gv.highlight(0)); self.play(gv.unhighlight(0))

cards = [(name, delta_text or None)]; names wrap to 2 lines. Font FS.label, automatically FS.small when the grid
would not fit above CONTENT_BOTTOM (14 cards in 4 columns -> FS.small). Hidden cards live in the group invisibly
(hide / Reveal), so FadeOut(gv) is safe at any time. Parts: .cards (VGroup(panel, body) each), .dropped (indices).

Source: transformers film, common/board.py Graveyard (2026-11-09); adapted 2026-11-11.
"""
from primitives.story.fades import Dim, Reveal, hide
from vkit.diagrams import *


class IdeaGraveyard(VGroup):
    def __init__(self, cards, cols=4, card_w=3.0, gap=(0.26, 0.18), top=2.35, cx=0.0, dim=0.5, size=None):
        super().__init__()
        self.dimv, self.cards, self.dropped = dim, VGroup(), set()
        rows = (len(cards) + cols - 1) // cols
        for size in ((size,) if size else (FS.label, FS.small)):     # FS.small only if FS.label does not fit
            bodies = []
            for name, delta in cards:
                body = VGroup(text_lines(wrap(name, size, card_w - 0.3), size, C.text, buff=0.06))
                if delta:
                    body.add(T(delta, FS.small, C.grey).next_to(body, DOWN, buff=0.1))
                bodies.append(body)
            card_h = max(b.height for b in bodies) + 0.3
            if rows * card_h + (rows - 1) * gap[1] <= top - CONTENT_BOTTOM:
                break
        for k, body in enumerate(bodies):
            r, c = divmod(k, cols)
            pn = panel(card_w, card_h, color=C.grey)
            pn.move_to([cx + (c - (cols - 1) / 2) * (card_w + gap[0]), top - card_h / 2 - r * (card_h + gap[1]), 0])
            self.cards.add(hide(VGroup(pn, body.move_to(pn))))
        self.add(self.cards)

    def drop(self, idx=None, run_time=None):
        """Cards idx (iterable; default: all not dropped yet) fall in one by one and fade to grey."""
        idx = [k for k in (range(len(self.cards)) if idx is None else idx) if k not in self.dropped]
        self.dropped.update(idx)
        anims = []
        for k in idx:
            c = self.cards[k]
            anims.append(Succession(Reveal(c, shift=0.45 * DOWN, run_time=0.5, rate_func=rate_functions.ease_out_back),
                                    Wait(0.35), Dim(c, self.dimv, run_time=0.5)))
        return step(self, LaggedStart(*anims, lag_ratio=0.28), run_time=run_time or 0.5 + 0.4 * len(idx))

    def highlight(self, i, color=C.text, run_time=0.8):
        """Card i back to full brightness with a light outline (unhighlight(i) dims it again)."""
        c = self.cards[i]
        return step(self, c[0].animate.set_stroke(color, 2.5), Dim(c, 1), run_time=run_time)

    def unhighlight(self, i, run_time=0.6):
        c = self.cards[i]
        return step(self, c[0].animate.set_stroke(C.grey, 1.5), Dim(c, self.dimv), run_time=run_time)

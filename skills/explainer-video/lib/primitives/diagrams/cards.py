"""Rounded frames and text cards: plain / dashed card, instrument ticker card, a package frame around several cards.

    from primitives.diagrams.cards import rounded_frame, card, ticker_card, package
    box = rounded_frame(4, 2, C.blue)                                 # tinted fill, stroke 2.5; dashed=True for hidden
    c = card([T("seller", FS.label, C.dim), T("−1 put", FS.title, C.gold)], C.gold)        # parts .box, .txt
    t = ticker_card("ABCH1 P1000", "put on the index · strike 1,000 · Mar", "10 points = $500")
    pk = package([ticker_card(...), ticker_card(...)], label="one package")             # parts .box, .legs, .label

All builders return static VGroups (animate them with FadeIn / Create / Transform). Text lines are mobjects you
pass in (card) or strings (ticker_card: code in monospace in the card colour, plain words dim, optional note line).
Sizes: w= / h= fix the card size (default: fit the text with 0.3 / 0.27 padding). Colours are arguments; defaults:
ticker card C.gold, package frame C.sand. Used ~140 times across one 14-chapter film: one consistent card look.

Source: options film, common/v3.py frame / card / option_card / package_frame (2026-10);
adapted for the catalogue 2026-11-11.
"""
from vkit.diagrams import *


def rounded_frame(w, h, color, fill=0.08, dashed=False, width=2.5, radius=0.16):
    """Rounded rectangle with a faint tint of its own colour; dashed=True: dashed outline, no fill."""
    r = RoundedRectangle(width=w, height=h, corner_radius=radius, stroke_color=color, stroke_width=width,
                         fill_color=color, fill_opacity=fill)
    return DashedVMobject(r.set_fill(opacity=0), num_dashes=46, dashed_ratio=0.55) if dashed else r


def card(lines, color, w=None, h=None, dashed=False, fill=0.08, buff=0.16):
    """Rounded card with centred text lines (mobjects); parts .box, .txt."""
    txt = VGroup(*lines).arrange(DOWN, buff=buff)
    box = rounded_frame(w or txt.width + 0.6, h or txt.height + 0.55, color, fill, dashed)
    g = VGroup(box, txt.move_to(box))
    g.box, g.txt = box, txt
    return g


def ticker_card(code, words, note=None, w=None, color=C.gold):
    """Instrument card: the exchange code (monospace, card colour), what it is in plain words (dim), optional note."""
    lines = [TT(code, FS.body, color), T(words, FS.small, C.dim)]
    if note:
        lines.append(T(note, FS.label, C.text))
    return card(lines, color, w)


def package(cards, label=None, gap=0.25, color=C.sand, direction=DOWN):
    """Several cards (legs) inside one frame, optional label above it; parts .box, .legs, .label."""
    legs = VGroup(*cards).arrange(direction, buff=gap)
    box = rounded_frame(legs.width + 0.6, legs.height + 0.6, color, fill=0.05, width=3)
    g = VGroup(box, legs.move_to(box))
    g.box, g.legs, g.label = box, legs, None
    if label:
        g.label = T(label, FS.label, color).next_to(box, UP, buff=0.15)
        g.add(g.label)
    return g

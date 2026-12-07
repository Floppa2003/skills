"""Fades that keep a mobject's look: dim / restore without drift, hide-in-place + Reveal, text cross-fade.

    from primitives.story.fades import fade_to, Dim, hide, Reveal, crossfade_text
    self.play(fade_to(card, 0.3)); self.play(fade_to(card, 1))   # dim to 30 % of its built look, back exactly
    self.play(Dim(row, 0.3)); self.play(Dim(row, 1))              # same idea on the LIVE parts (see below)
    hide(m); self.play(Reveal(m, shift=0.2 * UP))                 # invisible but stays in its group, then back
    self.play(crossfade_text(old, new, parent=group, align=LEFT)) # old out, THEN new in: never morph letters

Repeated set_opacity / fade calls drift (fills and strokes with different base opacities converge, a translucent
fill turns solid). Two exact ways, pick by what changes between fades:
- fade_to(mob, level): derives the look from a pristine copy taken on the first call (1 -> 0.3 -> 1 -> 0.5 is exact,
  moves are followed). Use it for finished mobjects: later changes of its parts are lost on the next fade_to.
- Dim(mob, k) / hide / Reveal: remember each part's own base opacities on first touch and scale them. Use it when
  the parts keep changing (Num readouts, rows that move, members added later) or with into()/out() plumbing.
For heading swaps see story/retitle.

Source: agent-pool film, common/ap.py fade_to (2026-10-18), and transformers film,
common/util.py hide/Reveal/Dim/crossfade_text (2026-11-09); merged 2026-11-11.
"""
from vkit.diagrams import *


def fade_to(mob, level, **kw):
    """Animate mob to `level` x its pristine look (1 = as built)."""
    if not hasattr(mob, "_lvl"):
        mob._lvl, mob._base = 1.0, mob.copy()
    l0 = [None]

    def f(m, a):
        l0[0] = m._lvl if l0[0] is None else l0[0]
        lv = l0[0] + (level - l0[0]) * a
        m.become(m._base.copy().move_to(m.get_center()).fade(1 - lv))
        m._lvl = lv
    return UpdateFromAlphaFunc(mob, f, **kw)


def hide(mob):
    """Make mob invisible but keep it in its group; remembers the opacities for Reveal / Dim."""
    for m in mob.family_members_with_points():
        if not hasattr(m, "_vk_op"):
            m._vk_op = (m.get_fill_opacity(), m.get_stroke_opacity())
        m.set_fill(opacity=0, family=False).set_stroke(opacity=0, family=False)
    return mob


class Reveal(Animation):
    """Fade a hide()-den mob back to its remembered opacities (optionally drifting in by `shift`)."""

    def __init__(self, mob, shift=ORIGIN, **kw):
        self.d = np.array(shift, float)
        super().__init__(mob, **kw)

    def begin(self):
        self.fam = [(m, *getattr(m, "_vk_op", (1, 1))) for m in self.mobject.family_members_with_points()]
        self.p1 = self.mobject.get_center()
        super().begin()

    def interpolate_mobject(self, alpha):
        a = self.rate_func(alpha)
        for m, f, s in self.fam:
            m.set_fill(opacity=f * a, family=False).set_stroke(opacity=s * a, family=False)
        if self.d.any():
            self.mobject.move_to(self.p1 - (1 - a) * self.d)


class Dim(Animation):
    """Fade mob to k x its own base opacities (k=1 restores), keeping the relative opacities of its parts."""

    def __init__(self, mob, k, **kw):
        self.k = k
        super().__init__(mob, **kw)

    def begin(self):
        self.fam = []
        for m in self.mobject.family_members_with_points():
            if not hasattr(m, "_vk_op"):
                m._vk_op = (m.get_fill_opacity(), m.get_stroke_opacity())
            self.fam.append((m, m.get_fill_opacity(), m.get_stroke_opacity(), *m._vk_op))
        super().begin()

    def interpolate_mobject(self, alpha):
        a, k = self.rate_func(alpha), self.k
        for m, f0, s0, fb, sb in self.fam:
            m.set_fill(opacity=f0 + (fb * k - f0) * a, family=False)
            m.set_stroke(opacity=s0 + (sb * k - s0) * a, family=False)


def crossfade_text(old, new, parent=None, align=None, run_time=0.8):
    """Old text fades out, THEN new text fades in (never text over text). parent: the group both live in (old leaves
    it, new joins it when the animation starts). align: None or ORIGIN / LEFT / RIGHT -> new moves onto old."""
    if align is not None:
        new.move_to(old.get_critical_point(align), aligned_edge=align)
    wrap_in = (lambda a: into(parent, a, new)) if parent is not None else (lambda a: a)
    if not old.family_members_with_points():
        return wrap_in(FadeIn(new, run_time=run_time))
    a = out(parent, old, run_time=run_time * 0.45) if parent is not None else FadeOut(old, run_time=run_time * 0.45)
    return AnimationGroup(a, wrap_in(FadeIn(new, run_time=run_time * 0.55)), lag_ratio=1)

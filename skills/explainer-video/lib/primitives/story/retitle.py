"""Heading change without the letter morph of Transform: the old text fades out, then the new one fades in, in place.

    from primitives.story.retitle import Retitle
    self.head = heading("Delta")
    self.play(Retitle(self.head, heading("Delta does not stand still")), run_time=0.8)
    self.play(Retitle(self.head, heading("Conclusion")), run_time=0.8)      # the same mobject again

Why: Transform(old, new) between two different titles morphs letters into each other (a smear when the texts differ);
FadeOut + FadeIn of two mobjects needs bookkeeping of which one is on screen. Retitle keeps ONE heading mobject
(`become`), so any number of later Retitle calls work on it; the fade scales each part's own opacity (outline icons
inside the title stay hollow). Works for any mobject, not only headings. Used 63 times in one 14-chapter film.

In a SyncScene prefer self.headline(text): the same crossfade on the scene's one heading line.

Source: options film, common/v3.py Retitle (2026-10); adapted for the catalogue 2026-11-11; the class lives in
vkit/style.py since 2026-11-12 (this module re-exports it).
"""
from vkit.style import Retitle   # noqa: F401  (moved into vkit 2026-11-12; SyncScene.headline() uses it)

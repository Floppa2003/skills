"""Chapter card (number, title, subtitle) whose title flies into the ONE heading line at the top centre; the slide
heading then replaces the chapter title in the same slot (crossfade, never a second line).

    from vkit.style import chapter_card, heading, Retitle
    self.chapter(2, "What the data says", "and where it lies")       # in a SyncScene (uses the silent lead-in)
    self.play_at("bars", self.headline("Pass rate by task length"))  # SyncScene: swap the heading in place
    card = chapter_card(2, "Title", "subtitle"); self.play(card.intro()); self.play(card.outro(h := heading("Title")))
    self.play(Retitle(h, heading("Cost")))                           # outside a SyncScene

Source: vkit/style.py (ChapterCard, heading, Retitle) + vkit/sync.py (SyncScene.chapter / headline), from the
order-matching film kit; one heading line per screen since 2026-11-12.
"""
from vkit.style import *

PREVIEW = [2.0, 4.5, 99]


class VkitChapterCardDemo(Scene):
    def construct(self):
        card = chapter_card(2, "What the data says", "and where it can lie")
        self.play(card.intro())
        self.wait(0.6)
        h = heading("What the data says")
        self.play(card.outro(h), run_time=0.8)
        body = T("content stays HEAD_GAP below the heading", FS.label, C.dim)
        self.play(FadeIn(body))
        self.play(Retitle(h, heading("Pass rate by task length")), run_time=0.8)
        self.play(Retitle(h, heading("Share of compute by task length")), run_time=0.8)
        self.wait(0.5)

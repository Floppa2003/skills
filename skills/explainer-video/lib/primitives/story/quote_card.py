"""Quote card: a framed quote in quotation marks with a dim source line under it.

    from primitives.story.quote_card import QuoteCard
    q = QuoteCard("the chat itself is the memory", "V. T., gist, 08.10")
    self.play(q.intro()); ...; self.play(q.outro())

The text is word-wrapped to the card width (width - 1); `marks` = the quotation marks (default “ ”, Russian: « »).
color = frame colour (the speaker's colour of the film), fill 0.06. Parts: .box, .q (lines), .src.

Source: agent-pool film, common/ap.py QuoteCard (2026-10-18); adapted for the catalogue
2026-11-11.
"""
from vkit.diagrams import *


class QuoteCard(VGroup):
    def __init__(self, text, source=None, width=9.6, size=FS.body, color=C.gold, marks=("“", "”"), x=0.0, y=0.0):
        super().__init__()
        self.q = text_lines(wrap(f"{marks[0]}{text}{marks[1]}", size, width - 1.0), size, C.text)
        self.src = T(source, FS.small, C.dim) if source else VGroup()
        body = VGroup(self.q, self.src).arrange(DOWN, buff=0.32)
        self.box = RoundedRectangle(width=width, height=body.height + 0.8, corner_radius=0.16, stroke_color=color,
                                    stroke_width=2.5, fill_color=color, fill_opacity=0.06)
        self.add(self.box, body.move_to(self.box))
        self.move_to([x, y, 0])

    def intro(self, run_time=1.2):
        return step(self, Create(self.box), FadeIn(self.q, shift=0.12 * UP), FadeIn(self.src), lag_ratio=0.3,
                    run_time=run_time)

    def outro(self, run_time=0.6):
        return FadeOut(self, run_time=run_time)

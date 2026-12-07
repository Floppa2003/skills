"""Row of profile cards (person / model / product) where one expands into a big card with checkmark bullets.

    from vkit.diagrams import ProfileCard, profile_row
    cards = profile_row([ProfileCard("Model A", "2024–2025", lines=["fast on short tasks"], icon="robot", color=C.sky), ...])
    self.play(LaggedStart(*[c.intro() for c in cards])); self.play(cards[0].expand(), FadeOut(cards[1])); self.play(cards[0].lines())

Source: vkit/diagrams.py (ProfileCard, profile_row), from the order-matching film kit.
"""
from vkit.diagrams import *

PREVIEW = [1.5, 99]


class VkitProfileCardDemo(Scene):
    def construct(self):
        cards = profile_row([
            ProfileCard("Model A", "2024–2025", lines=["fast on short tasks", "cheap per token", "weak on long tasks"],
                        icon="robot", role="open weights, 70B", color=C.sky),
            ProfileCard("Model B", "2025", icon="brain", role="closed, API only", color=C.orange),
            ProfileCard("Human", "baseline", icon="person", role="senior engineer", color=C.text)])
        self.play(LaggedStart(*[c.intro() for c in cards], lag_ratio=0.2))
        self.play(cards[0].expand(), FadeOut(cards[1]), FadeOut(cards[2]))
        self.play(cards[0].lines())
        self.wait(0.5)

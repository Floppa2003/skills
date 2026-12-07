"""Two translucent planes (two levels of a system) that glow in turn, slide together and light up their overlap.

    from vkit.diagrams import Layers
    ly = Layers(("product: what users see", "infra: what actually runs"), (C.sand, C.sky), ("crowd", "stack"))
    self.play(ly.intro()); self.play(ly.glow(1)); self.play(ly.calm()); self.play(ly.meet("where latency hides"))

Source: vkit/diagrams.py (Layers), from the order-matching film kit.
"""
from vkit.diagrams import *

PREVIEW = [2.0, 99]


class VkitLayersDemo(Scene):
    def construct(self):
        ly = Layers(("product: what users see", "infra: what actually runs"), (C.sand, C.sky), ("crowd", "stack"))
        self.play(ly.intro())
        self.play(ly.glow(1))
        self.play(ly.calm())
        self.play(ly.meet("where latency hides"))
        self.wait(0.5)

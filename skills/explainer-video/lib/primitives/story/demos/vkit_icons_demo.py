"""Lucide line icons restyled to the palette (same optical size), short aliases, the solid crown.

    from vkit.style import icon, crown
    icon("robot", 1.0, C.sky); icon("crown", 0.5, C.gold, fill=1); crown()
    more icons: $PY tools/get_icons.py flask-conical cpu database

Source: vkit/style.py (icon, ICONS_ALIASES, crown) + vkit/icons (Lucide, ISC), from the order-matching film kit.
"""
from vkit.style import *


class VkitIconsDemo(Scene):
    def construct(self):
        names = sorted(p.stem for p in ICONS.glob("*.svg"))
        cols = [C.sky, C.orange, C.text, C.yellow, C.purple]
        g = VGroup(*[VGroup(icon(n, 0.62, cols[i % 5]), T(n, FS.tiny, C.dim)).arrange(DOWN, buff=0.12)
                     for i, n in enumerate(names)]).arrange_in_grid(cols=10, buff=(0.25, 0.3))
        g.set(width=min(g.width, FW - 1)).move_to(0.2 * DOWN)
        self.play(LaggedStart(*[FadeIn(x) for x in g], lag_ratio=0.02), run_time=2)
        self.wait(0.5)

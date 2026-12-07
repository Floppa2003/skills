"""Demo: a large phone with a search label and a small one without; the dot jumps far away and snaps back, the clock
changes."""
from primitives.core.look import *
from primitives.story.phone_map import PhoneMap

PREVIEW = [3.5]


class PhoneMapDemo(Scene):
    def construct(self):
        big = PhoneMap(height=6.5, label="Google Maps", seed=3).move_to(LEFT * 3.4)
        small = PhoneMap(height=2.3, seed=7).move_to([2.9, 0.9, 0])
        cap = TT("move_dot(): away and back\nset_time()", FS.small, C.dim).move_to([2.9, -1.6, 0])
        self.play(FadeIn(big), FadeIn(small), FadeIn(cap), run_time=0.8)
        self.wait(0.4)
        self.play(big.move_dot((0.5, 0.45)), small.move_dot((0.45, -0.5)))
        self.wait(0.5)
        self.play(big.set_time("9:42"), small.set_time("9:42"))
        self.wait(0.5)
        self.play(big.move_dot((0.0, -0.1), run_time=0.5), small.move_dot((0.0, -0.1), run_time=0.5))
        self.wait(0.8)

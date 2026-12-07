"""Two-column board ("what works" / "what breaks"): rows with icon, text and a dim note appear one by one.

    from vkit.diagrams import Scoreboard
    sb = Scoreboard([("check", C.gain, "fixed seeds", None)], [("skull", C.loss, "best-of-N", "only the best run")],
                    titles=("honest", "inflating"), top=1.6)      # rows are placed at build time: set top=
    self.play(sb.intro()); self.play(sb.show("earn", 0)); self.play(sb.show("pay"))

Source: vkit/diagrams.py (Scoreboard), from the order-matching film kit.
"""
from vkit.diagrams import *


class VkitScoreboardDemo(Scene):
    def construct(self):
        sb = Scoreboard([("check", C.gain, "fixed seeds", None), ("shield", C.gain, "hidden tests", "no peeking")],
                        [("skull", C.loss, "best-of-N retries", "only the best run counts"),
                         ("ghost", C.loss, "leaked tests", None)],
                        titles=("honest", "inflating"), top=2.2)
        self.play(sb.intro())
        self.play(sb.show("earn"))
        self.play(sb.show("pay"))
        self.wait(0.5)

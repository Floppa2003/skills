"""Demo: theta on the left pan tips the scale, a 1 % move on the right pan outweighs it, then the scale levels."""
from primitives.story.balance import Balance, weight
from vkit.diagrams import *

PREVIEW = [3.0, 99]


class BalanceDemo(Scene):
    def construct(self):
        bal = Balance(pivot=(0, 1.2))
        wl = weight([T("theta", FS.body), T("+$100 a day", FS.body, C.gain)], C.gain).move_to([-4.3, 2.7, 0])
        wr = weight([T("1 % move", FS.body), T("−$120", FS.body, C.loss)], C.loss).move_to([4.3, 2.7, 0])
        self.play(FadeIn(bal))
        self.play(FadeIn(wl, shift=0.2 * DOWN), run_time=0.5)
        self.play(bal.put(0, wl))
        self.play(bal.tip(100, 0))
        self.play(FadeIn(wr, shift=0.2 * DOWN), run_time=0.5)
        self.play(bal.put(1, wr))
        self.play(bal.tip(100, 120))
        self.wait(0.6)

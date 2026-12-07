"""Demo: a bid level as a queue; our order joins at the back, a FIFO trade eats the front, then a pro-rata split."""
from primitives.market.queue_level import QueueLevel
from vkit.diagrams import *

PREVIEW = [3.3, 4.3, 5.9, 99]


class QueueLevelDemo(Scene):
    def construct(self):
        h = heading("One price level = a queue")
        lv = QueueLevel([300, 1200, 600, 2500, 900], x0=-5.6, y=-0.2, width=lambda s: 0.05 * s ** 0.5 + 0.2)
        t = arrow([-5.6, -1.0, 0], [3.0, -1.0, 0], C.dim, 2, buff=0)
        tl = T("arrival time", FS.small, C.dim).next_to(t, DOWN, buff=0.1).align_to(t, LEFT)
        self.play(FadeIn(h), lv.intro(), GrowArrow(t), FadeIn(tl))
        self.play(lv.join(500, C.sky, "ours", ours=True))
        sell = T("sell 1,000: FIFO", FS.label, C.yellow).move_to([-2.6, 1.2, 0])
        self.play(FadeIn(sell, shift=0.2 * DOWN), run_time=0.5)
        self.play(lv.eat(1000))
        self.wait(0.4)
        pr = T("pro-rata: everyone loses the same share", FS.label, C.yellow).move_to(sell)
        self.play(FadeOut(sell), FadeIn(pr), run_time=0.5)
        self.play(lv.cut(0.3, ours=(4,)))
        self.wait(0.5)
        self.play(lv.clear(), FadeOut(pr), run_time=0.5)
        self.play(lv.drop(1))
        self.wait(0.6)

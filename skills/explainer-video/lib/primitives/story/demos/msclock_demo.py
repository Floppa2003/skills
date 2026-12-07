"""Demo: replay clock with the badge left of it (×50, real time, freeze, rewind, forward); the badge under the clock
(a narrower block); the badge alone (×50 -> ×750 -> ×250 -> freeze)."""
from primitives.core.look import *
from primitives.story.msclock import MsClock

PREVIEW = [1.8, 5.2, 8.8, 99]


class MsClockDemo(Scene):
    def construct(self):
        h = T("replay clock: the badge states the clock's true speed", FS.label, C.dim).to_edge(DOWN, buff=0.75)
        mc = MsClock("10:30:00.150", date="03.03.2031")
        self.play(FadeIn(h), mc.intro(50))
        self.play(mc.play_to(0.04, 50))                      # 40 ms of data in 2 s of screen
        self.play(mc.run(1))
        self.wait(1.2)
        self.play(mc.stop())
        self.play(mc.jump(0.0))
        self.play(mc.jump(5.08))
        self.play(FadeOut(VGroup(h, mc)), run_time=0.4)

        h = T("below=True: the badge under the clock (a narrower top-right block)", FS.label, C.dim).to_edge(DOWN, buff=0.75)
        mb = MsClock("10:30:00.150", date="03.03.2031", below=True)
        self.play(FadeIn(h), mb.intro(50))
        self.play(mb.play_to(0.02, 50))
        self.play(mb.stop())
        self.wait(0.4)
        self.play(FadeOut(VGroup(h, mb)), run_time=0.4)

        h = T("the badge alone (next to a ms axis)", FS.label, C.dim).to_edge(DOWN, buff=0.75)
        b = MsClock(right=6.5, y=2.95)
        self.play(FadeIn(h), b.speed(50))
        self.play(b.speed(750))
        self.play(b.speed(250))
        self.play(b.stop())
        self.wait(0.6)

"""Demo: a 4-row ribbon of 1,200 chat records grows, gets compaction cuts, dims the past, drops the thinking cells."""
from primitives.chat.chat_ribbon import ChatRibbon
from vkit.style import *

PREVIEW = [2.4, 5.0, 6.9, 99]


class ChatRibbonDemo(Scene):
    def construct(self):
        rng = np.random.default_rng(1)
        kinds = rng.choice(["thinking", "answer", "tool_call", "tool_out", "image", "user"], 1200,
                           p=[0.25, 0.15, 0.25, 0.28, 0.03, 0.04])
        rb = ChatRibbon(kinds, y=1.2, rows=4, height=0.3, row_gap=0.42)
        small = ChatRibbon(kinds[:90], y=-2.4, width=12.4)
        self.play(rb.grow(run_time=2.2))
        for i, t in ((240, "01.03 21:40"), (610, "02.03 02:12"), (980, "03.03 22:07")):
            self.play(rb.cut(i, t), run_time=0.3)
        self.play(rb.mute(0, 981))
        self.play(small.show(), small.tick(0, "17:35 · user", C.yellow), small.tick(60, "18:34 · user", C.yellow))
        self.play(rb.light())
        self.play(rb.drop("thinking"))
        self.wait(0.5)

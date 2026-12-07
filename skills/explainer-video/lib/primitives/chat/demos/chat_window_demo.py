"""Demo: a request types in, typing dots turn into a named agent, blurred replies, a status line, scroll, dimming."""
from primitives.chat.chat_window import ChatWindow
from vkit.style import *

PREVIEW = [3.2, 5.4, 8.2, 99]


class ChatWindowDemo(Scene):
    def construct(self):
        cw = ChatWindow(title="Assistant", avatar="bot", badge="example log · UTC", height=5.8, width=7.4, y=-0.35)
        self.play(cw.intro())
        self.play(cw.type("user", "Plan a three-day hiking trip for two: what should we pack?", run_time=2.2,
                          time="22:10:02"))
        self.play(cw.typing(run_time=1.4, to=C.purple))
        self.play(cw.say("agent", "Found 12 trails, here are the best three…", name="Model A", time="22:10:09",
                         color=C.purple))
        self.play(cw.say("agent", time="22:10:16", blur=2, tag="EN", color=C.purple))
        self.play(cw.say("system", "Compacting conversation…"))
        self.play(cw.say("user", "why did you switch to English?", time="22:10:54"))
        self.play(cw.say("agent", "Sorry, by accident. Repeating in Russian.", quote=True, time="22:11:00",
                         color=C.purple))
        self.play(cw.mute(0, 1))
        self.wait(0.6)

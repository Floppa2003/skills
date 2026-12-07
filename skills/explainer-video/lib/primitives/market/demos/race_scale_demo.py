"""Demo: aggressive orders arriving at exchange B after a price move on exchange A (illustrative round numbers, a
generic three-route picture): marks one by one, a cursor sweep, the arrival histogram, three waves as bands
(microwave ~4 ms, fibre ~6 ms, public feed ~9 ms); one fibre participant's own orders (outline) and the value of an
order vs its latency with numbers and a bracket; a slow-motion run with events, rewind, a look-back window, a pause
cut short."""
from primitives.core.look import *
from primitives.market.race_scale import RaceScale

PREVIEW = [12.5, 15.5, 19.5, 99]

X = np.arange(2, 12, 0.25)                                                               # 0.25 ms bins from 2
AGG = 0.1 + 4.5 * np.exp(-((X - 4.2) / 0.3) ** 2) + 5.0 * np.exp(-((X - 6.3) / 0.5) ** 2) \
    + 2.0 * np.exp(-((X - 9.3) / 0.6) ** 2)                                             # lots per move
OWN = np.round(24 * np.exp(-np.arange(16) / 3.0) + 3 * np.exp(-((np.arange(16) - 9) / 3) ** 2))  # 0.25 ms from 6
VX = [3, 4, 5, 6, 7, 8, 9, 10, 11]
VY = [2600, 2200, 1700, 1300, 1000, 800, 600, 450, 350]                                # taker $ / day vs its latency
TITLE = "ms after the move on exchange A"


class RaceScaleDemo(Scene):
    def construct(self):
        # A. who arrives when: marks, a sweep, the arrival histogram, then the three waves
        rs = RaceScale(y=-1.7, height=2.2, x_range=(0, 12), tick=1, title=TITLE)
        self.play(rs.intro())
        self.play(rs.mark("mw", 4, "microwave", kind="hidden", side="left"))
        self.play(rs.mark("light", 5, "light in fibre", kind="thin", side="left"))
        self.play(rs.mark("fibre", 6, "fibre route", kind="us"))
        self.play(rs.run(6, ms_per_s=1.5))
        self.play(rs.clear("cursor"), rs.hist(X, AGG, label="aggressive orders at B"))
        self.play(rs.untag("mw", "light", "all"))
        self.play(rs.band("wave1", 3.7, 4.8, "microwave", kind="hidden"))
        self.play(rs.band("wave2", 5.6, 7.2, "fibre"))
        self.play(rs.band("wave3", 8.5, 10.5, "public feed", kind="late"))
        self.wait(0.6)

        # B. one fibre participant's own orders, then the value of a place in the race
        self.play(rs.fade("all", factor=0.3), rs.untag("wave1", "wave2", "wave3", "fibre"))
        self.play(rs.hist(6 + 0.25 * np.arange(len(OWN)), OWN, key="own", color=C.text, style="outline",
                          label="one participant:\nmost in the first 1 ms", at=1.8))
        self.play(rs.mark("median", 6.5, "median 6.5 ms", kind="us"))
        self.wait(0.4)
        self.play(rs.clear("all", "own", "median", "wave1", "wave2", "wave3", "mw", "light", "fibre"),
                  rs.curve(VX, VY, at=1.5, label="taker's $ per day:\nupper bound"))
        for x, s in [(4, "2200 $/day"), (6, "1300"), (9, "600")]:
            self.play(rs.curve_text(x, s), run_time=0.4)
        self.play(rs.curve_bracket(4, 9, "≈ −70%"))
        self.wait(0.6)
        self.play(FadeOut(rs), run_time=0.5)

        # C. slow motion: events land under the cursor; rewind; look-back window; a pause cut short
        r6 = RaceScale(y=-1.0, height=0.5, x_range=(0, 12), tick=1, title=TITLE)
        self.play(r6.intro())
        self.play(r6.run(3.7, ms_per_s=4, events=[dict(ms=0, label="move on A", kind="accent", side="right", key="mv")]))
        self.play(r6.run(4.8, ms_per_s=0.5, events=[dict(lo=3.7, ms=4.8, label="microwave wave", kind="hidden", key="w1")]))
        self.play(r6.untag("w1"), r6.run(9, ms_per_s=1, events=[
            dict(lo=5.6, ms=7.2, label="fibre wave", kind="other", key="w2", side="left"),
            dict(ms=9, label="public feed", kind="accent", key="pub")]))
        self.play(r6.rewind())
        self.play(r6.run(4.8, ms_per_s=4, events=[dict(lo=3.7, ms=4.8, label="microwave wave", kind="hidden", key="w1")]))
        self.play(r6.untag("w1"), r6.span(2.3, 4.8, "quiet 2.5 ms", kind="window", key="win", back=True))
        self.play(r6.span(4.8, 10.8, "pause 6 ms", kind="us_dashed", key="pause"))
        self.play(r6.untag("win"), r6.run(9, ms_per_s=1, events=[
            dict(lo=5.6, ms=7.2, kind="other", key="w2"), dict(ms=9, kind="accent", key="pub")]))
        self.play(r6.span_to("pause", 9, "lifted early"))
        self.wait(1.0)

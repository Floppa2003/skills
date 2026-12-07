"""Demo: daily PnL panels on one scale + running total; a waterfall table of two days; a ladder of estimates with
reference bands, a range whisker, a band rung and a 'noise' bracket; a market maker's monthly PnL decomposition laid out
as a dimmed skeleton first, rungs lit one by one (all numbers illustrative)."""
from primitives.charts.money_ladder import MoneyLadder, same_scale, waterfall
from primitives.core.look import *

PREVIEW = [7.4, 16.4, 24.2, 99]

B1 = [1200, 300, 600, 400, 300, -1300, -2000]
B2 = [500, 300, 400, 300, 800, 400, 300]
DAYS = ["1", "2", "3", "4", "5", "6", "7"]
SPLIT = {"day 6": [("spread", -3500), ("inventory", 1500), ("fees and\nrebates", 700)],
         "day 7": [("spread", -4100), ("inventory", 2300), ("fees and\nrebates", -200)]}
TOTAL = {"day 6": -1300, "day 7": -2000}                                   # = B1 of days 6 and 7
HIST = [dict(label="closest to prod", value=1000, kind="bt", lo=900, hi=1100, text="+1.0"),
        dict(label="fixes + limits", value=2500, kind="bt", lo=2350, hi=2650, text="+2.3–2.5"),
        dict(label="+ co-location", value=3800, kind="bt", band=True, lo=2800, hi=3800, text="+2.8–3.8",
             ends=("2 ms", "0.1 ms"), note="upper edge optimistic")]
WEEK = [dict(label="prod", value=-500, text="−0.50"),
        dict(label="backtest\nof the week", value=-400, kind="bt", lo=-1200, hi=300, text="−0.4…−0.6",
             note="without one bad minute"),
        dict(label="fixes\n+ limits", value=1300, kind="bt", lo=800, hi=1800, text="+1.2–1.3"),
        dict(label="+ lower fees", value=2000, kind="bt", lo=1500, hi=2500, text="+1.9–2.0"),
        dict(label="+ co-location", value=3200, kind="bt", band=True, lo=2600, hi=3200, text="+2.6–3.2")]
# a market maker's month, thousand $: what the quotes earn and where it goes
PARTS = [("spread\ncaptured", 60000), ("maker\nrebates", 12000), ("adverse\nselection", -38000),
         ("exchange\nfees", -9000), ("hedging", -7000), ("inven-\ntory", -4000), ("infra-\nstructure", -6000),
         ("other", -2000)]


class MoneyLadderDemo(Scene):
    def construct(self):
        # A. two daily panels on one scale, a reference line, then the running total
        h = heading("Prod by day, $ per day")
        day = lambda v: [dict(label=d, value=x) for d, x in zip(DAYS, v)]
        b1, b2 = same_scale([dict(rungs=day(B1), x=-3.2, width=6.6, title="book 1", value_idx=[0, 5, 6]),
                             dict(rungs=day(B2), x=4.45, width=4.1, title="book 2", value_idx=[4])],
                            vmax=3400, bar_width=0.4)
        self.play(FadeIn(h), b1.intro(), b2.intro())
        self.play(b1.ref_line(3000, "notebook backtest: 3.0k"))
        self.play(b1.show_all(lag=0.25), b2.show_all(lag=0.25))
        self.play(b1.clear_refs())
        cum = np.cumsum(B1)
        self.play(b1.cum_line(cum, labels={4: "+2.8k", 6: "−0.5k"}, name="cumulative", spill=1.8))
        self.wait(0.6)
        self.play(FadeOut(VGroup(h, b1, b2)), run_time=0.5)

        # B. waterfall table: two bad days, one row per beat, both columns on one scale
        h = heading("Two bad days, $")
        rows = lambda d: [dict(r, sep=r is w[-1]) for w in [waterfall(SPLIT[d], "day total", total=TOTAL[d])]
                          for r in w]
        d15, d16 = same_scale([dict(rungs=rows("day 6"), x=-2.775, width=7.25, label_width=2.1, title="day 6"),
                               dict(rungs=rows("day 7"), x=3.975, width=4.85, labels=None, title="day 7")],
                              horizontal=True, connect=True)
        self.play(FadeIn(h), d15.intro(), d16.intro())
        for i in range(4):
            self.play(d15.show(i), d16.show(i))
        self.wait(0.6)
        self.play(FadeOut(VGroup(h, d15, d16)), run_time=0.5)

        # C. history ladder -> collapses into reference bands on the week ladder (same scale, same place)
        hist = MoneyLadder(HIST, unit="k", width=12.6, top=3.1, bottom=-3.25, title="History, 200 days",
                           caption="$k per day")
        week = MoneyLadder(WEEK, unit="k", width=12.6, top=3.1, bottom=-3.25, title="The last week",
                           caption="$k per day", value_size=FS.label)
        self.play(hist.intro())
        for i in range(3):
            self.play(hist.show(i))
        self.wait(0.5)
        self.play(FadeOut(hist), week.intro(),
                  week.ref_band(2800, 3800, "history + co-lo: 2.8–3.8", where="inside", source=hist.bar[hist.main[2]]),
                  week.ref_band(2300, 2500, "history: 2.3–2.5", where="below", source=hist.bar[hist.main[1]]),
                  run_time=1.6)
        self.play(week.show(0))
        self.play(week.show(1))
        self.play(week.bracket(0, 1, "within noise"))
        for i in range(2, 5):
            self.play(week.show(i))
        self.wait(1.0)
        self.play(*[FadeOut(m) for m in self.mobjects], run_time=0.5)

        # D. waterfall from a forecast to the total: the whole plan dimmed first, each rung lit as it is told
        rungs = waterfall(PARTS, "net", total=6000)
        rungs[0]["base"] = 0.0
        ml = MoneyLadder(rungs, unit="k", caption="$k", width=13.0, top=2.6, bottom=-3.3, connect=True,
                         loss_outline=True, value_size=FS.subtitle, label_size=FS.small)    # labels: auto -> bottom
        self.play(FadeIn(heading("A market maker's month")), ml.intro(), ml.skeleton(), ml.show(0))
        for i in range(1, len(rungs)):
            self.play(ml.show(i, run_time=0.8))
        self.play(ml.highlight(2))                      # the biggest cost
        self.wait(1.0)

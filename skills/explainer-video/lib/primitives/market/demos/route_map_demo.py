"""Demo: market data site A -> relay -> site B (the latency film's map, model delays): badges, a pulse with stamps,
the cut at the relay, fast vs slow long legs racing (6 ms lag), provider switch, sums; the old direct route; the
straight line with light in fibre / vacuum / a microwave link, whose pulses drop pips on a RaceScale below."""
from primitives.core.look import *
from primitives.market.race_scale import RaceScale
from primitives.market.route_map import RouteMap

PREVIEW = [12.0, 22.0, 26.0, 42.0]
MS = NB + "ms"
NODES = {"a": dict(at=(-4.5, 0), name="site A", sub="exchange A", color=C.orange),
         "relay": dict(at=(1.8, 0.55), name="relay", ring=True),
         "b": dict(at=(4.5, 0), name="site B", sub="exchange B", color=C.sky)}
PATHS = {"fast": dict(a="a", b="relay", bulge=0.6, tag="≈35" + MS),
         "slow": dict(a="a", b="relay", bulge=-0.6, dashed=True, tag="≈41" + MS, tag_side=-1),
         "rb": dict(a="relay", b="b", bulge=0.15, tag="≈15" + MS, tag_at=0.64),
         "old": dict(a="a", b="b", bulge=-2.2, color=C.grey, width=2, tag="old direct route ≈60" + MS, tag_side=-1),
         "line": dict(a="a", b="b", color=C.grey, width=2, tag="straight line"),
         "radio": dict(a="a", b="b", bulge=-0.6, color=C.purple, dashed=True, tag="microwave ≈40" + MS,
                       tag_side=-1, tag_at=0.36)}
ROUTES = {"fast": dict(legs=("fast", "rb"), times=(35.0, 50.0)), "slow": dict(legs=("slow", "rb"), times=(41.0, 56.0)),
          "old": dict(legs=("old",), times=(60.0,)), "fibre": dict(legs=("line",), times=(45.0,)),
          "vacuum": dict(legs=("line",), times=(30.0,), dashed=True), "radio": dict(legs=("radio",), times=(40.0,))}


class RouteMapDemo(Scene):
    def construct(self):
        rm = RouteMap(NODES, PATHS, ROUTES, y=0.9)
        self.play(rm.intro("fast", "rb", tags=False))
        self.play(rm.badges({"a": ("exchange time", "exchange record"), "relay": ("relay stamp", "receive time")}))
        self.play(rm.pulse("fast", stamps={"fast": {"relay": "≈35" + MS, "b": "≈50" + MS}}))
        self.play(rm.clear_stamps(), rm.cut("relay", "active", "rb"))
        self.play(rm.tags("rb"))
        self.play(rm.show("slow"), rm.tags("fast"))
        self.play(rm.pulse("fast", "slow", stamps={"fast": {"b": "≈50" + MS}, "slow": {"b": "≈56" + MS}}))
        self.play(rm.clear_stamps(), rm.switch("slow", "fast"))
        self.play(rm.pulse("active"))
        self.play(rm.switch("fast", "slow"))
        self.play(rm.totals([("≈35 + ≈15 ≈50" + MS, C.orange, False), ("≈41 + ≈15 ≈56" + MS, C.orange, True)]))
        self.wait(0.6)
        # orders go by the old direct route (white pulse) while the data takes the active leg
        self.play(rm.hide("totals", "badges"), rm.untag("fast", "slow"), rm.show("old", tag="orders ≈60" + MS))
        self.play(rm.pulse("active", "old", colors={"old": C.text}, stamps={"fast": {"relay": "≈35" + MS}}))
        self.play(rm.clear_stamps(), rm.hide("slow", "old"))
        # the straight line, the light and a microwave link; pulses drop pips on a race scale below
        r2 = RaceScale(y=-2.45, height=0.6, x_range=(25, 65), top=-0.6, title="ms after the exchange A move")
        self.play(rm.rename("a", "data centre"), rm.fade("fast", "rb", "relay", factor=0.2), rm.show("line"), r2.intro())
        self.play(rm.pulse("fibre", race=r2, events={"fibre": dict(label="light in fibre 45", kind="thin")}))
        self.play(rm.pulse("vacuum", race=r2, events={"vacuum": dict(label="vacuum 30", kind="other_dashed")}))
        self.play(rm.show("radio", tag="microwave link\nnear the straight line"), r2.untag("thin@45"))
        self.play(rm.pulse("vacuum", "radio", "fibre", race=r2, events={"radio": dict(label="≈40", kind="hidden")},
                           stamps={"radio": {"b": "≈40" + MS}}))
        self.wait(0.6)
        self.play(rm.clear_stamps(), FadeOut(r2),
                  rm.only("fast", "rb"), rm.rename("a", "site A"))
        self.play(rm.pulse("fast", stamps={"fast": {"b": "≈50" + MS}}))
        self.wait(0.8)

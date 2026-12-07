"""Demo: six model variants climb towards (and past) a dashed production line."""
from primitives.charts.ablation_ladder import AblationLadder
from vkit.diagrams import *

PREVIEW = [99]


class AblationLadderDemo(Scene):
    def construct(self):
        st = AblationLadder((0.098, 0.117), n=6, ref=0.115, ref_label="production · 0.115", y_label="score · validation")
        self.play(st.intro())
        for name, v, note in [("v1", 0.100, "baseline"), ("v2", 0.104, "+ more data"), ("v3", 0.108, "+ wider"),
                              ("v4", 0.112, "+ longer context"), ("v5", 0.113, "+ dropout"), ("v6", 0.116, "+ ensemble")]:
            self.play(st.add_step(name, v, note, color=C.grey if name == "v5" else None), run_time=0.9)
        self.play(st.highlight(5))
        self.wait(0.5)

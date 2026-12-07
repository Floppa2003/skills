"""Bars grow + morph to a second metric, the one heading line swapped in place (headline), line chart with a dashed
plateau marker (no heading over a full-frame chart), a camera push-in that is restored before the end."""
from vkit.charts import *
from vkit.sync import SyncScene
from primitives.core.look import approx_text


class Ch02Charts(SyncScene):
    SCENE_ID = "ch02_charts"

    def construct(self):
        self.chapter(2, "What the data says")                    # the card title becomes the heading

        b = bars([0.94, 0.71, 0.38, 0.12], ["< 1 min", "1–10 min", "10–60 min", "> 1 h"], fmt=pct, colors=C.sky,
                 caption="pass rate")
        self.play_at("bars", self.headline("Pass rate by task length"), b.grow())
        self.wait_until("cost")
        self.play(self.headline("Share of compute by task length"),
                  b.morph([0.03, 0.12, 0.30, 0.55], caption="share of compute"), run_time=1.2)
        self.play(b.highlight(3, color=C.orange), run_time=0.8)   # both fit the 2.2 s from "cost" to "lines"

        x = [1, 2, 4, 8, 16, 32, 64]
        lc = line_chart({"pass@k": (x, [0.52, 0.64, 0.74, 0.82, 0.87, 0.89, 0.90])}, log_x=True,
                        x_ticks=[(v, str(v)) for v in x], y_range=(0.4, 1.0), y_ticks=[0.4, 0.6, 0.8, 1.0],
                        y_fmt=pct, x_label="attempts per task", colors=[C.sky], width=9.0)   # room for the end label
        self.wait_until("lines")
        self.play(FadeOut(b), self.headline(None), run_time=0.6)         # the chart fills the frame: no heading
        self.play(lc.intro())
        self.play(lc.draw(run_time=self.until("plateau")))
        line = DashedLine(lc.c2p(1, 0.9), lc.c2p(64, 0.9), color=C.gold, stroke_width=3)
        lab = approx_text("plateau ≈ " + pct(0.9), FS.label, C.gold).next_to(line, UP, buff=0.15).align_to(line, LEFT)
        self.play(Create(line), FadeIn(lab))
        self.play(self.camera.frame.animate.scale(0.6).move_to(lab), run_time=1.2)
        self.play(self.camera.frame.animate.move_to(ORIGIN).set(width=FW), run_time=1.0)
        self.end()

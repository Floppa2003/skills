"""Cold open: no chapter card, the voice starts at t = 0. Shows counter + stacked bar + Transform continuity."""
from vkit.charts import *
from vkit.sync import SyncScene


class Ch00ColdOpen(SyncScene):
    SCENE_ID = "ch00_cold_open"

    def construct(self):
        c = counter(87.3, fmt=lambda v: fmt(v, 1) + L["pct"], size=120)
        self.play_at("score", c.count(run_time=2.0))
        self.play(highlight(c, C.gold, run_time=0.8))

        sb = stacked_bar([52, 31, 17], ["real skill", "lucky retries", "leaked tests"], [C.sky, C.yellow, C.orange])
        self.play_at("crack", c.animate.scale(0.5).to_edge(UP, buff=0.8), sb.intro(), run_time=0.8)
        for i in range(3):                       # the three fills share the time left before "question" (any voice speed)
            self.play(sb.fill(i, run_time=max(0.3, self.until("question", -0.3) / (3 - i))))

        q = T("Which story is true?", FS.title, C.gold)
        self.wait_until("question")
        self.play(FadeOut(sb, shift=0.3 * DOWN), ReplacementTransform(c, q), run_time=1.0)
        self.end()

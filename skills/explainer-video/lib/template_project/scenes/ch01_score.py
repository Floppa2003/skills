"""Chapter card -> formula box with a coloured part and a callout -> two-column scoreboard; word-level beat."""
from vkit.diagrams import *
from vkit.sync import SyncScene


class Ch01Score(SyncScene):
    SCENE_ID = "ch01_score"

    def construct(self):
        self.chapter(1, "How a score is born", "and where it can lie")      # the card title lands as the heading

        fb = formula_box(r"\text{score} = ", r"\frac{\text{passed}}{\text{attempted}}", label="the whole definition")
        self.play_at("formula", FadeIn(fb, shift=0.2 * UP))
        den = fb.formula[1][-9:]                                   # "attempted" glyphs of the second part
        self.wait_until("denominator")
        c = callout("trouble lives here", den, DR, C.orange)
        self.play(den.animate.set_color(C.orange), GrowArrow(c[0]), FadeIn(c[1]))

        sb = Scoreboard([("check", C.gain, "fixed seeds", None), ("shield", C.gain, "hidden tests", "no peeking")],
                        [("skull", C.loss, "best-of-N retries", "only the best run counts")],
                        titles=("honest", "inflating"), top=1.6)   # rows are placed at build time: set top=, don't move it
        self.wait_until("board")
        self.play(FadeOut(VGroup(fb, c), shift=0.3 * UP), sb.intro(), run_time=1.0)
        self.play_at("good", sb.show("earn", 0))
        self.play_at(self.word("hidden", after="good"), sb.show("earn", 1), run_time=0.8)
        self.play_at("bad", sb.show("pay"))
        self.end()

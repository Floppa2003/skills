"""Demo: an agent's context fills request by request, sorts into roles, gets compacted, files are re-read."""
from primitives.chat.context_stack import ContextStack
from vkit.style import *

PREVIEW = [2.8, 6.6, 9.6, 99]


class ContextStackDemo(Scene):
    def construct(self):
        rng = np.random.default_rng(3)
        st = ContextStack(x=-2.2, vmax=400e3, refs=[(400e3, "window 400k", C.dim, False), (368e3, "compaction ≈ 368k", C.text, True)])
        self.play(st.intro())
        self.play(st.push(("system", 9899, "tool descriptions 9,899"), ("system", 5001, "system prompt 5,001"),
                          ("user", 29, "«Hi! First message…» ≈ 30"), run_time=1.6))
        steps = [[("thinking", rng.integers(200, 2500)), ("answer", rng.integers(50, 400)),
                  ("tool_call", rng.integers(100, 900)), ("tool_out", rng.integers(300, 9000)),
                  ("image", rng.integers(0, 2) * rng.integers(1000, 4000)), ("user", rng.integers(0, 2) * 60)]
                 for _ in range(60)]
        f = 340e3 / sum(t for st_ in steps for _, t in st_)                      # end just below the compaction line
        steps = [[(r, t * f) for r, t in st_] for st_ in steps]
        self.play(st.grow_steps(steps, run_time=4))
        self.play(st.sort_kinds())
        self.wait(0.4)
        self.play(st.highlight("tool_out"))
        self.play(st.highlight())
        self.play(st.crush(8808, "summary ≈ 9k", "≈ 9k", first=("image", "thinking")))
        self.play(st.push(("tool_out", 21e3, "files re-read 21k"), ("tool_out", 14e3, "logs 14k"), drop=True))
        self.wait(0.6)

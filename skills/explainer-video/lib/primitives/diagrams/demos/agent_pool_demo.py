"""Demo: a shelf of 5 agents gets a brief and reports back; a ring of 15 agents with weighted peer links."""
from primitives.diagrams.agent_pool import AgentPool
from vkit.style import *

PREVIEW = [3.4, 99]


class AgentPoolDemo(Scene):
    def construct(self):
        sh = AgentPool(5, labels=["backtests", "", "model", "", "dashboards"], hub_label="orchestrator", top_label="user")
        self.play(sh.intro())
        self.play(sh.spawn(0, 1, 2, 3, 4))
        self.play(sh.send(2, chip="brief"), sh.sleep(1, 3))
        self.play(sh.send(2, back=True), sh.wake(1))
        self.wait(0.3)
        self.play(FadeOut(sh))
        rng = np.random.default_rng(4)
        pg = AgentPool(15, layout="ring", hub_label="orchestrator", y=-0.2)
        self.play(pg.intro())
        self.play(pg.spawn(*range(15)))
        self.play(pg.send(0), run_time=0.6)
        self.play(pg.send(0, back=True), run_time=0.6)
        pairs = {(i, (i + d) % 15) for i in range(15) for d in (1, 2, 5) if rng.random() < 0.6}
        self.play(pg.peers([(i, j, int(rng.integers(1, 30))) for i, j in pairs]))
        self.play(pg.badge(0, "+13"), pg.sleep(4, 5, 6))
        self.wait(0.5)

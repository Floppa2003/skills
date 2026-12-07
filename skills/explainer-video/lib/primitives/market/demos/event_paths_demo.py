"""Demo: mean mid of one commodity future on two exchanges around large trades on exchange A (illustrative round
numbers): A moves 3 bps at once, the move needs 6 ms over fibre to reach exchange B (light in vacuum: 4 ms), then
B catches up."""
from primitives.market.event_paths import EventPaths
from vkit.diagrams import *

PREVIEW = [4.0, 99]


def paths():
    tau = np.arange(-10, 30.01, 0.2)
    sig = lambda t, c, w: 1 / (1 + np.exp(-(t - c) / w))
    noise = np.convolve(np.random.default_rng(3).normal(0, 0.05, tau.size + 30), np.ones(31) / 31, "same")[:len(tau)]
    a = 0.3 - 2.8 * sig(tau, 0.6, 0.3) - 0.2 * sig(tau, 8, 3) + noise
    b = 0.1 + (a - 0.1) * sig(tau, 6.6, 0.3) + 0.6 * noise
    return tau, a, b


class EventPathsDemo(Scene):
    def construct(self):
        tau, a, b = paths()
        A, B = "exchange A", "exchange B"
        ep = EventPaths(tau, {A: (a, C.orange), B: (b, C.sky)}, x_range=(-10, 30), y_range=(-4.2, 1.0),
                        x_ticks=[(-10, "−10 ms"), (0, "trade on A"), (10, "+10"), (20, "+20"), (30, "+30 ms")],
                        y_ticks=[-3, -2, -1, 0], y_label="mean mid, bps", legend_at=(23.5, -1.0))
        h = heading("Mean price around large trades on A")
        self.play(FadeIn(h), ep.intro())
        self.play(ep.draw(A, -10, 0), ep.draw(B, -10, 0), run_time=1.0, rate_func=linear)
        self.play(ep.draw(A, 0, 5.6), run_time=1.0)
        self.play(ep.move(-2, 0.3, -2.7, "−3.0 bps", C.orange, guide=4), run_time=0.7)
        self.play(ep.latency(0.6, 6.6, -3.3, "A → B over fibre: 6 ms", C.orange), run_time=0.9)
        self.play(ep.latency(0.6, 4.6, -3.8, "light in vacuum: 4 ms", C.purple, dashed=True), run_time=0.9)
        self.play(ep.draw(B, 0, 5.6), ep.note("B still flat", -5.6, 0.75), run_time=0.8)
        self.play(ep.mark(6.6, b[83], "B catches up", label_at=(12.4, 0.75)), run_time=0.6)
        self.play(ep.draw(A, 5.6, 30), ep.draw(B, 5.6, 30), run_time=1.0)
        self.wait(0.6)

"""Demo: lead-lag of two price series (illustrative): the mid on exchange B repeats the mid on exchange A 6 ms later;
sliding B against A, the correlation of their increments peaks at +6 ms."""
from primitives.charts.xcorr_align import XcorrAlign
from primitives.core.look import *

PREVIEW = [5.0, 99]


def prices():
    rng = np.random.default_rng(5)
    dt, n, lag = 0.1, 1200, 6.0
    steps = rng.normal(0, 1, n) * (rng.random(n) < 0.08)                 # sparse jumps, a tick-like path
    a = np.cumsum(np.convolve(steps, np.ones(4) / 4, "same"))
    b = np.roll(a, int(lag / dt)) + rng.normal(0, 0.15, n)               # B = A delayed by 6 ms + noise
    return a, b, dt


class XcorrAlignDemo(Scene):
    def construct(self):
        a, b, dt = prices()
        xa = XcorrAlign(a, b, dt=dt, names=("exchange A", "exchange B"), lags=(-10, 10), unit="ms",
                        window=(15, 95), ticks=[-10, -5, 0, 5, 10], lag_label="shift of B", width=9.6)
        self.play(FadeIn(heading("Who leads: slide B against A")), xa.intro())
        self.play(xa.slide(-10, run_time=0.8))
        self.play(xa.slide(10, run_time=4.0))
        self.play(xa.slide(xa.best, run_time=1.0))
        self.play(xa.peak(f"B lags A by {xa.best:.0f} ms"))
        self.wait(0.6)

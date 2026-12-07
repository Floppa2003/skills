"""Replay clock + ONE playback-speed badge (slow motion ×50, real time, freeze, rewind) that cannot disagree.

    from primitives.story.msclock import MsClock, speed_badge
    mc = MsClock("10:30:00.150", date="03.03.2031")          # «03.03.2031 · 10:30:00.150 UTC», top right; .t = data s
    self.play(mc.intro(50))                                   # clock + «slow motion ×50»
    self.play(mc.play_to(0.4, 50), chart.reveal(...))          # data +0.4 s in 20 s of screen
    self.play(mc.run(1)); self.wait(3); self.play(mc.stop())    # real-time updater for 3 s, then «freeze»
    self.play(mc.jump(0.0))                                    # ◀◀ «rewind»
    b = MsClock(right=6.5, y=2.95); self.play(b.speed(750))    # the badge alone (next to a ms axis)

The badge states the speed the steps really drive the data tracker with (×50 = 1 s on screen per 20 ms of data), and
the clock runs linearly on that same tracker. Speeds: a factor (50 -> «slow motion ×50», 1 -> «real time»), "back" /
"fwd" (◀◀ / ▶▶ «rewind»), "stop" (❚❚ «freeze»), None (no badge). Words: words= {"real", "back", "fwd", "stop"} over
the defaults of the project language (en / ru); the factor text is vkit's L["slowmo"]. Every badge has one pill
height, icon size and baseline, so switching in place never jumps. The badge sits 0.35 left of the clock, centred
on its line; below=True: under the clock, right-aligned, 0.16 below (a narrower block; the clock row sits at the top, so a
screen with a clock keeps its heading short or hides it); t0=None: the badge alone, right edge at `right`.
.t = the data tracker (seconds); tracker= shares one (e.g. a replay's). run() ticks it from an updater on the
MsClock itself, so the MsClock must be on screen.

Source: latency film, common/msclock.py MsClock FROZEN v1b (2026-10-18); badge words made arguments
with en / ru defaults 2026-11-11.
"""
from primitives.core.look import *
from vkit.config import LANG

WORDS = {"en": dict(real="real time", back="rewind", fwd="fast forward", stop="freeze"),
         "ru": dict(real="реальное время", back="перемотка", fwd="перемотка", stop="стоп-кадр")}


def speed_badge(speed, words=None):
    """Speed badge in the vkit slowmo() look: a factor (50 -> «slow motion ×50», 1 -> «real time»), "back" / "fwd"
    (◀◀ / ▶▶), "stop" (❚❚). words: overrides of WORDS[lang]."""
    w = {**WORDS.get(LANG, WORDS["en"]), **(words or {})}
    text = w["real"] if speed == 1 else w[speed] if speed in w else f"{L['slowmo']} ×{fmt(speed, 1 if speed % 1 else 0)}"
    t = T(text, FS.small, C.dim)
    asc, desc, _ = line_metrics(FS.small)
    h = T("0", FS.small).height
    if speed in ("back", "fwd"):
        tri = lambda: Triangle().set_stroke(width=0).set_fill(C.dim, 1).rotate(PI / 2 if speed == "back" else -PI / 2)
        ic = VGroup(*[tri().scale_to_fit_height(0.92 * h) for _ in range(2)]).arrange(RIGHT, buff=-0.03)
    elif speed == "stop":
        ic = VGroup(*[Rectangle(width=0.07, height=h) for _ in range(2)]).arrange(RIGHT, buff=0.07)
        ic.set_stroke(width=0).set_fill(C.dim, 1)
    else:
        ic = icon("timer", 1.35 * h, C.dim)
    yc = baseline(t) + (asc - desc) / 2                    # middle of the line box
    ic.move_to([t.get_left()[0] - 0.14 - ic.width / 2, yc, 0])
    ph = asc + desc + 0.22
    r = RoundedRectangle(width=t.get_right()[0] - ic.get_left()[0] + 0.4, height=ph, corner_radius=ph / 2,
                         stroke_color=C.faint, stroke_width=1.5, fill_color=C.panel, fill_opacity=1)
    return VGroup(r.move_to([(ic.get_left()[0] + t.get_right()[0]) / 2, yc, 0]), VGroup(ic, t))


class MsClock(VGroup):
    """Clock t0 + data seconds at the top right (right edge at `right`, centre at y) + the speed badge.
    Steps: intro(speed), speed(speed), play_to(d1, factor), run(factor, until), stop(), jump(d1)."""

    def __init__(self, t0=None, date=None, tracker=None, size=FS.body, right=6.6, y=3.15, below=False, tz="UTC",
                 words=None):
        super().__init__()
        self.t = ValueTracker(0.0) if tracker is None else tracker          # never `tracker or`: falsy at 0
        self.now, self._tick, self.below, self.words = None, None, below, words
        self.clock = VGroup() if t0 is None else clock(t0, tz=tz, date=date, tracker=self.t, size=size)
        if t0 is not None:
            self.clock.shift([right - self.clock.get_right()[0], y - self.clock.get_center()[1], 0])
        self.badge, self.pin = VGroup(), VectorizedPoint([right, y, 0])
        self.add(self.pin, self.clock, self.badge)

    def _badge(self, speed):
        b, ck = speed_badge(speed, self.words), self.clock
        if not len(ck):
            return b.shift(self.pin.get_center() - b.get_right())
        if self.below:
            return b.next_to(ck, DOWN, buff=0.16).align_to(ck, RIGHT)
        return b.shift(ck.get_left() + 0.35 * LEFT - b.get_right())

    def speed(self, speed, run_time=0.3):
        """The badge changes to `speed` (cross-fade, right edge fixed); None: it fades out."""
        self.now = speed
        new = [] if speed is None else [self._badge(speed)]
        return step(self, out(self.badge, *self.badge), *[into(self.badge, FadeIn(b), b) for b in new],
                    run_time=run_time)                                      # step(): the clock keeps running

    def intro(self, speed=None, run_time=0.6):
        """The clock fades in, with the badge for `speed`."""
        return intro_step(self, FadeIn(self.clock, suspend_mobject_updating=False), self.speed(speed),
                          run_time=run_time)

    def play_to(self, d1, factor, rate_func=linear):
        """Data time runs linearly from now to d1 at `factor` (run_time = data span x factor); the badge switches to
        that factor first if it shows another speed. Call it right before playing it."""
        rt = abs(d1 - self.t.get_value()) * factor
        run = self.t.animate(run_time=rt, rate_func=rate_func).set_value(d1)
        return AnimationGroup(run, *([self.speed(factor)] if factor != self.now else []), suspend_mobject_updating=False)

    def run(self, factor, until=None):
        """From now on data time runs at `factor` (an updater on .t: it ticks through any later play() / wait()) up to
        `until`; -> the badge change. stop() freezes it."""
        hi = np.inf if until is None else until
        self._halt()
        self._tick = lambda _, dt: self.t.set_value(min(hi, self.t.get_value() + dt / factor))
        self.add_updater(self._tick)
        return self.speed(factor)

    def _halt(self):
        if self._tick is not None:
            self.remove_updater(self._tick)
            self._tick = None

    def stop(self, run_time=0.3):
        """Data time stops (run()'s updater goes); the badge says «freeze»."""
        self._halt()
        return self.speed("stop", run_time)

    def jump(self, d1, run_time=0.8):
        """Fast rewind / forward to d1 (◀◀ / ▶▶ by direction; no speed is claimed)."""
        self._halt()
        return AnimationGroup(self.speed("back" if d1 < self.t.get_value() else "fwd"),
                              self.t.animate(run_time=run_time).set_value(d1), suspend_mobject_updating=False)

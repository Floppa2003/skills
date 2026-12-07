"""Chat window: bubbles that scroll, typing dots, a message typed in letter by letter, status lines.

    from primitives.chat.chat_window import ChatWindow, bubble, typing_dots
    cw = ChatWindow(title="work chat", avatar="bot", badge="example log")     # every word is an argument
    self.play(cw.intro())
    self.play(cw.type("user", "why did you switch to English?", run_time=2))  # caret types it in
    self.play(cw.typing(run_time=1.5))                                         # agent's dots wave (replaced by next say)
    self.play(cw.say("agent", "Sorry, by accident.", time="22:11:00", name="GPT-5.2"))
    self.play(cw.say("agent", blur=2, tag="EN"))                              # 2 grey bars = unreadable text
    self.play(cw.say("system", "Compacting conversation…"))                   # centred status line in the flow
    self.play(cw.mute(0, 1)); self.play(cw.light(0))                           # dim / restore bubbles by index

Speakers: `colors` maps who -> edge colour (default user = gold, agent = sky); "user" sits on the right, anyone else on
the left, "system" is a centred line. A bubble's head row (above it, aligned to its side): name (in the speaker's
colour), monospace time, tag pill. quote=True puts a blurred quoted line (bar + grey bar) before the text. New bubbles
enter at the bottom; when the flow overflows, the bubbles leaving at the top fade in place, the rest scroll up to the top,
then the new one fades in (nothing ever slides over the title bar). type(..., words=[(start, end), ...]) syncs the typing to
narration word times (seconds from the step start, one pair per word of the text).
Standalone pieces: bubble(text, color, side=...) (same look, no window) and typing_dots(color) with .wave(run_time).
Methods (return animations): intro(), say(), type(), typing(), mute(*i), light(*i). Parts: .box, .title, .pill, .rule,
.bubbles (only bubbles on screen); .bubble(i) = VGroup(head, body), body = VGroup(rect, content).

Source: agent-pool film (common/ap.py ChatWindow + the staged scroll and quoted line of
scenes/ch00_cold_open.py Chat, 2026-10-18) merged with the benchmark film (common/chat.py Bubble,
typing_dots + the typed-in request and colour-mixing dots of scenes/ch00_cold_open.py, 2026-10-09); adapted 2026-11-11.
"""
from primitives.story.fades import fade_to
from vkit.diagrams import *

SPEAKERS = dict(user=C.gold, agent=C.sky)


def _bar(w):
    return RoundedRectangle(width=w, height=0.13, corner_radius=0.065).set_fill(C.faint, 1).set_stroke(width=0)


def bubble(text="", color=C.sky, width=5.4, size=FS.small, side=LEFT, name=None, time=None, tag=None, blur=0,
           quote=False, fill=0.07, italic=False):
    """Speech bubble: rounded rect with a `color` edge and a light tint, wrapped text, optional head row above.
    blur = number of grey bars instead of text; quote = a quoted blurred line first. Returns VGroup(head, body) with
    .head, .body, .rect, .content."""
    rows = [VGroup(Line(0.13 * UP, 0.13 * DOWN).set_stroke(C.dim, 3), _bar(0.55 * width)).arrange(RIGHT, buff=0.15)] \
        if quote else []
    kw = dict(slant=ITALIC) if italic else {}
    rows += [T(s, size, C.text, **kw) for p in text.split("\n") for s in wrap(p, size, width - 0.44).split("\n")] if text else []
    rows += [_bar((width - 0.5) * (0.55 if k == blur - 1 and k else 0.93)) for k in range(blur)]
    content = VGroup(*rows).arrange(DOWN, buff=0.13, aligned_edge=LEFT)
    rect = RoundedRectangle(width=content.width + 0.44, height=content.height + 0.32, corner_radius=0.16)
    rect.set_stroke(color, 2.2).set_fill(color, fill)
    body = VGroup(rect, content.move_to(rect))
    head = VGroup(*([T(name, FS.tiny, color)] if name else []), *([TT(time, FS.tiny, C.dim)] if time else []),
                  *([pill(tag, C.dim)] if tag else [])).arrange(RIGHT, buff=0.15)
    if len(head):
        head.next_to(body, UP, buff=0.08).align_to(body, side)
    g = VGroup(head, body)
    g.head, g.body, g.rect, g.content = head, body, rect, content
    return g


def typing_dots(color=C.dim, r=0.07):
    """Three dots in a small bubble. .wave(run_time=1.2, to=None): the dots bounce in a wave; to=colour mixes the
    edge and dots into it over the step (an anonymous agent becomes a known one)."""
    d = VGroup(*[Dot(radius=r, color=color) for _ in range(3)]).arrange(RIGHT, buff=0.14)
    box = RoundedRectangle(width=d.width + 0.6, height=0.6, corner_radius=0.28, stroke_color=color, stroke_width=2,
                           fill_color=C.panel, fill_opacity=1)
    g = VGroup(box, d.move_to(box))
    g.dots = d

    def wave(run_time=1.2, to=None):
        c0, c1 = ManimColor(color), ManimColor(to or color)

        def f(m, a):
            col, ph = c0.interpolate(c1, a), a * run_time
            box.set_stroke(col)
            for i, x in enumerate(d):
                x.set_fill(col).set_y(box.get_y() + 0.16 * box.height * max(0, np.sin(TAU * (1.3 * ph - 0.22 * i))))
        return UpdateFromAlphaFunc(g, f, run_time=run_time, rate_func=linear)
    g.wave = wave
    return g


class ChatWindow(VGroup):
    def __init__(self, width=6.6, height=5.6, title="", avatar=None, badge=None, x=0.0, y=-0.25, size=FS.small,
                 colors=None, title_size=FS.small):
        super().__init__()
        self.size, self.items, self.colors, self._cur, self._dots = size, [], dict(SPEAKERS, **(colors or {})), None, None
        self.box = panel(width, height).move_to([x, y, 0])
        t = T(title, title_size, C.text if avatar else C.dim)
        if avatar:
            ring = Circle(radius=0.24).set_stroke(C.dim, 2)
            t = VGroup(VGroup(ring, icon(avatar, 0.3, C.text).move_to(ring)), t).arrange(RIGHT, buff=0.2)
        self.title = t.move_to(self.box.get_corner(UL) + [0.3 + t.width / 2, -0.38, 0])
        self.pill = pill(badge, C.dim).next_to(self.box, UP, buff=0.12).align_to(self.box, RIGHT) if badge else VGroup()
        self.rule = Line(self.box.get_corner(UL) + [0.2, -0.74, 0], self.box.get_corner(UR) + [-0.2, -0.74, 0])
        self.rule.set_stroke(C.grid, 1.5)
        self.bubbles, self.over = VGroup(), VGroup()
        self.add(self.box, self.title, self.pill, self.rule, self.bubbles, self.over)

    def _area(self):
        b = self.box
        return b.get_left()[0] + 0.3, b.get_right()[0] - 0.3, b.get_top()[1] - 0.9, b.get_bottom()[1] + 0.22

    def _make(self, who, text, color, **kw):
        l, r, _, _ = self._area()
        if who == "system":
            t = T(text, self.size, color or C.dim, slant=ITALIC)
            ln = [Line(ORIGIN, 0.7 * RIGHT).set_stroke(C.grid, 1.5) for _ in range(2)]
            return VGroup(ln[0].next_to(t, LEFT, buff=0.18), t, ln[1].next_to(t, RIGHT, buff=0.18))
        return bubble(text, color or self.colors.get(who, C.sky), 0.78 * (r - l), self.size,
                      RIGHT if who == "user" else LEFT, **kw)

    def _enter(self, who, b, enter):
        """Place b at the bottom of the flow (in place of waiting dots); scroll if needed -> list of sequential beats."""
        l, r, top, bot = self._area()
        seq = []
        if self._dots is not None:
            self._cur = self._dots.get_top()[1]
            seq.append(out(self.bubbles, self._dots, run_time=0.3))
            self.items.remove(self._dots)
            self._dots = None
        y = top if self._cur is None else self._cur
        b.move_to([0, y - b.height / 2, 0])
        b.set_x(r - b.width / 2 if who == "user" else (l + r) / 2 if who == "system" else l + b.width / 2)
        self._cur = b.get_bottom()[1] - 0.24
        over = max(0.0, bot - b.get_bottom()[1])
        if over > 0:
            gone = [m for m in self.items if m.get_top()[1] + over > top + 0.02]
            stay = [m for m in self.items if m not in gone]
            over = top - (stay[0] if stay else b).get_top()[1] if gone else over    # close the gap left by `gone`
            b.shift(over * UP)
            self._cur += over
            if gone:
                seq.append(out(self.bubbles, *gone))
            if stay:
                seq.append(AnimationGroup(*[m.animate.shift(over * UP) for m in stay]))
            self.items = stay
        self.items.append(b)
        seq.append(into(self.bubbles, enter, b))
        return seq

    def say(self, who, text="", time=None, name=None, tag=None, blur=0, quote=False, dim=False, color=None,
            run_time=0.8):
        """New bubble at the bottom of the flow (who = a key of colors, "user" on the right, or "system")."""
        b = self._make(who, text, color, **({} if who == "system" else
                                            dict(name=name, time=time, tag=tag, blur=blur, quote=quote)))
        if dim:
            b._base, b._lvl = b.copy(), 0.4
            b.fade(0.6)
        return step(self, *self._enter(who, b, FadeIn(b, shift=0.2 * UP)), lag_ratio=0.6, run_time=run_time)

    def type(self, who, text, run_time=2.0, words=None, name=None, time=None, color=None):
        """The bubble opens with a caret and the text types in letter by letter: linearly over run_time, or on
        narration word times `words` = [(start, end), ...] (seconds from the typing start, one pair per word)."""
        b = self._make(who, text, color, name=name, time=time)
        rows = b.content
        glyphs = [g for row in rows for g in row]
        row_of = [row for row in rows for _ in row]
        caret = Line(UP * 0.17, DOWN * 0.17, color=C.text, stroke_width=2.5)
        times, counts = [0.0, run_time], [0, len(glyphs)]
        if words is not None:
            times, counts, c = [0.0], [0], 0
            for (s, e), w in zip(words, text.split()):
                times, counts, c = times + [s, e], counts + [c, c + len(w)], c + len(w)

        def f(m, a):
            k = int(np.interp(a * times[-1], times, counts))
            for i, g in enumerate(glyphs):
                g.set_opacity(1 if i < k else 0)
            x = glyphs[k - 1].get_right()[0] + 0.06 if k else glyphs[0].get_left()[0]
            caret.move_to([x, (row_of[k - 1] if k else rows[0]).get_y(), 0])
        f(None, 0)
        seq = self._enter(who, b, AnimationGroup(FadeIn(b.head), FadeIn(b.rect, scale=0.92)))
        return Succession(AnimationGroup(*seq, lag_ratio=0.6, run_time=0.4), into(self.over, FadeIn(caret, run_time=0.1)),
                          UpdateFromAlphaFunc(b, f, run_time=times[-1], rate_func=linear),
                          out(self.over, caret, run_time=0.2), group=self)

    def typing(self, who="agent", run_time=1.5, color=None, to=None):
        """Typing dots at the bottom of the flow wave for run_time (to = colour they turn into, e.g. the agent's
        colour once it is named); the next say() or type() replaces them."""
        d = typing_dots(color or C.dim)
        b = VGroup(VGroup(), d)
        seq = self._enter(who, b, FadeIn(d, shift=0.15 * UP))
        self._dots = b
        return Succession(AnimationGroup(*seq, lag_ratio=0.6, run_time=0.4), d.wave(run_time, to), group=self)

    def mute(self, *idx, level=0.35, run_time=0.6):
        """Dim bubbles by index in the current flow (negative = from the end)."""
        return step(self, *[fade_to(self.items[i], level) for i in idx], run_time=run_time)

    def light(self, *idx, run_time=0.6):
        return self.mute(*idx, level=1.0, run_time=run_time)

    def bubble(self, i):
        return self.items[i]

    def intro(self, run_time=0.8):
        return step(self, FadeIn(self.box), FadeIn(self.title), FadeIn(self.pill), Create(self.rule), run_time=run_time)

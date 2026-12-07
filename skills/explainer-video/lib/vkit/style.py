"""Shared look: palette (C), fonts, font sizes (FS), text helpers (T, M, TT), the heading line, locale-aware number
formatting, layout constants, chapter card, formula box, callouts, pills, legends, icons.

    from vkit.style import *      # re-exports manim; sets background colour, TeX template, registers bundled fonts

Cheat-sheet with examples: prompts/library_api.md
"""
import manimpango
import numpy as np
from manim import *

from vkit.config import FONTS, ICONS, LANG
from vkit.tex import TEMPLATE

for _f in sorted(FONTS.glob("*.[ot]tf")):        # bundled fonts: no system install / fontconfig setup needed
    manimpango.register_font(str(_f))


class C:
    """Palette. Surfaces/text are fixed; accents are neutral names - give them meanings once per project
    (in the scene guide, e.g. "ours = C.sky, competitor = C.orange, baseline = C.grey") and never reuse a colour
    for a different meaning."""
    # surfaces and text
    bg = "#0F0F14"         # frame background
    panel = "#17171F"      # card / formula box fill
    grid = "#2A2A35"       # panel outlines, grid lines
    faint = "#4D4D5A"      # thin rules, axes, separators
    dim = "#9A9AA8"        # secondary text
    text = "#ECECEC"       # main text
    white = "#FFFFFF"
    # accents
    teal = "#3FC1A5"
    salmon = "#F0776B"
    yellow = "#F9DC5C"     # attention / "the thing that moves now"
    gold = "#F0A830"       # winner / special status (+ crown icon)
    blue = "#5B9CF5"
    grey = "#A3A8B3"
    pink = "#E86A92"
    purple = "#B48CF2"     # hidden / implied / virtual things (good with dashed outlines)
    sky = "#58C4DD"
    orange = "#FF9447"
    red = "#F25C54"
    green = "#7DCB6E"
    sand = "#D9B68C"
    # money / good-bad: colour-blind safe (the user is red-green colour-blind); never encode meaning by red vs green
    gain = "#58C4DD"       # = sky
    loss = "#FF9447"       # = orange


SERIES = [C.blue, C.orange, C.text, C.yellow, C.purple, C.sky, C.sand, C.grey]   # default series order (CVD-safe first 4)
SERIF, SANS, MONO, UI = "CMU Serif", "CMU Sans Serif", "JetBrains Mono", "Inter"


class FS:
    """Font sizes at 1080p (never go below FS.tiny on screen)."""
    huge = 72      # chapter titles, hero numbers
    title = 56
    subtitle = 40
    body = 34
    label = 28
    small = 24
    tiny = 22


config.background_color = C.bg
config.tex_template = TEMPLATE

# layout (frame is 14.22 x 8 units; 1 unit = 135 px at 1080p)
FW, FH = config.frame_width, config.frame_height
MARGIN = 0.5                    # keep content this far from the frame edge
CONTENT_TOP = FH / 2 - 1.0      # top of the default content area (charts are centred between it and CONTENT_BOTTOM)
CONTENT_BOTTOM = -FH / 2 + MARGIN
HEAD_Y = 3.05                   # baseline of the one heading line (top centre); its glyphs span y ~ 2.94 .. 3.44
HEAD_GAP = 0.6                  # content stays this far below the heading (top <= ~2.3); VKIT_LAYOUT=1 flags closer

# ----------------------------------------------------------------------------------------------- text


def T(text, size=FS.body, color=C.text, weight=NORMAL, font=SERIF, **kw):
    """CMU Serif text. kw go to manim Text (slant=ITALIC, t2c={"word": C.gold}, line_spacing=...)."""
    return Text(text, font=font, font_size=size, color=color, weight=weight, **kw)


def M(*tex, size=FS.body, color=C.text, **kw):
    """MathTex with the project template; several strings -> separately colourable parts: M("a", "+b")[1]."""
    return MathTex(*tex, font_size=size, color=color, **kw)


def TT(text, size=FS.small, color=C.text, **kw):
    """Monospace (JetBrains Mono): timestamps, code, tables of digits (digits don't jitter when they change)."""
    return Text(text, font=MONO, font_size=size, color=color, **kw)


def heading(text, size=FS.subtitle, color=C.text):
    """The screen's ONE heading line, top centre, baseline at HEAD_Y (every heading sits on the same line). In a
    SyncScene it is the chapter title (chapter()) and then the slide headings (self.headline(text) swaps it in
    place); outside one: Retitle(h, heading("new")). Content stays HEAD_GAP below it (top <= ~2.3)."""
    h = T(text, size, color)
    h.shift(UP * (HEAD_Y - baseline(h)))
    h.is_heading = True                          # the layout QA measures the clearance under it
    return h


class Retitle(Animation):
    """Swap a heading (or any mobject) in place: the old one fades out, then the new one fades in, no letter morph.
    self.play(Retitle(head, heading("new")), run_time=0.8); the same mobject takes any number of later Retitles."""

    def __init__(self, head, new, **kw):
        self.old, self.new = head.copy(), new
        super().__init__(head, **kw)

    def interpolate_mobject(self, alpha):
        a = self.rate_func(alpha)
        if a >= 1:
            self.mobject.become(self.new)
        elif a < 0.5:
            self.mobject.become(self.old).fade(2 * a)
        else:
            self.mobject.become(self.new).fade(2 - 2 * a)
        if a >= 0.5:                                 # become() keeps attributes: the QA names the new text
            self.mobject.original_text = getattr(self.new, "original_text", None)


# ---------------------------------------------------------------------------------- number formatting
NNBSP = " "   # narrow no-break space (Russian thousands separator, number-unit gap)
MINUS = "−"
LOCALE = {
    "ru": dict(dec=",", thou=NNBSP, group_from=1e4, pct=NNBSP + "%", k=NNBSP + "тыс.", chapter="ГЛАВА",
               slowmo="замедление", units=(("ч", 3600), ("мин", 60), ("с", 1), ("мс", 1e-3), ("мкс", 1e-6), ("нс", 1e-9))),
    "en": dict(dec=".", thou=",", group_from=1e3, pct="%", k="k", chapter="CHAPTER",
               slowmo="slow motion", units=(("h", 3600), ("min", 60), ("s", 1), ("ms", 1e-3), ("µs", 1e-6), ("ns", 1e-9))),
}
L = LOCALE[LANG]


def fmt(x, nd=0, sign=False):
    """Locale number with a real minus. ru: fmt(12345.6, 1) -> '12 345,6', fmt(1250) -> '1250' (grouping from 5
    digits); en: '12,345.6', '1,250'. fmt(3, sign=True) -> '+3'."""
    r = round(x, nd)
    s = f"{abs(r):,.{nd}f}" if abs(r) >= L["group_from"] else f"{abs(r):.{nd}f}"
    s = s.replace(",", "\0").replace(".", L["dec"]).replace("\0", L["thou"])
    return (MINUS if r < 0 else "+" if sign and r > 0 else "") + s


def pct(x, nd=0, sign=False):
    """Fraction -> percent: pct(0.1234, 1) -> '12,3 %' (ru) / '12.3%' (en)."""
    return fmt(100 * x, nd, sign) + L["pct"]


def usd(x, nd=0, sign=False):
    """usd(12.5, 2) -> '$12,50', usd(-1500) -> '−$1500'."""
    s = fmt(x, nd, sign)
    return s[0] + "$" + s[1:] if s[0] in "+" + MINUS else "$" + s


def kusd(x):
    """Dollars in thousands: kusd(208e3) -> '$208 тыс.' (ru) / '$208k' (en)."""
    return usd(x / 1e3) + L["k"]


def plural(n, one, few, many):
    """Russian plural: plural(2, "файл", "файла", "файлов") -> "файла". In English: one if n == 1 else many."""
    n = abs(int(n))
    if LANG != "ru":
        return one if n == 1 else many
    return one if n % 10 == 1 and n % 100 != 11 else few if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14 else many


def tex_num(x, nd=0, sign=False):
    """fmt() for MathTex: tex_num(12345.6, 1) -> '12\\,345{,}6' (ru)."""
    return fmt(x, nd, sign).replace(",", "{,}").replace(NNBSP, r"\,").replace(MINUS, "-")


# ------------------------------------------------------------------------------------- small pieces


def panel(width, height, color=C.grid, fill=C.panel):
    """Rounded card background. Faded in together with its content it may draw on top: give it z_index=-1."""
    return RoundedRectangle(width=width, height=height, corner_radius=0.18,
                            stroke_color=color, stroke_width=1.5, fill_color=fill, fill_opacity=1)


def pill(text, color=C.dim, size=FS.tiny, filled=False):
    """Small rounded tag: pill("beta", C.purple). filled=True -> solid colour with dark text."""
    t = T(text, size, C.bg if filled else color)
    h = T("Hy", size).height + 0.16
    r = RoundedRectangle(width=t.width + 0.32, height=h, corner_radius=h / 2, stroke_color=color, stroke_width=1.5,
                         fill_color=color, fill_opacity=1 if filled else 0.14)
    return VGroup(r, t.move_to(r))


def baseline(text):
    """y of the text baseline (median glyph bottom), for aligning words with/without descenders."""
    return float(np.median([g.get_bottom()[1] for g in text.submobjects]))


def align_baselines(texts, y=None):
    """Shift Text mobjects vertically so their baselines match (y defaults to the first one's baseline)."""
    y = baseline(texts[0]) if y is None else y
    for t in texts:
        t.shift(UP * (y - baseline(t)))
    return texts


def legend(items, size=FS.small, direction=RIGHT, buff=0.45, line=False):
    """Colour key: legend([("ours", C.sky), ("baseline", C.grey)]). line=True -> line swatches (for line charts)."""
    xh = T("x", size).height
    rows = VGroup()
    for name, c in items:
        t = T(name, size, C.dim)
        s = (Line(LEFT * 0.2, RIGHT * 0.2, color=c, stroke_width=5) if line else
             RoundedRectangle(width=0.26, height=0.26, corner_radius=0.05, stroke_width=0, fill_color=c, fill_opacity=1))
        s.next_to(t, LEFT, buff=0.14).set_y(baseline(t) + xh / 2)
        rows.add(VGroup(s, t))
    rows.arrange(direction, buff=buff, aligned_edge=LEFT if direction[1] else ORIGIN)
    if not direction[1]:
        align_baselines([r[1] for r in rows])
        for r in rows:
            r[0].set_y(baseline(r[1]) + xh / 2)
    return rows


def arrow(start, end, color=C.dim, width=3, buff=0.1, **kw):
    """Thin arrow with a small tip; start/end are points or mobjects."""
    return Arrow(start, end, buff=buff, stroke_width=width, color=color, tip_length=0.16,
                 max_tip_length_to_length_ratio=0.3, max_stroke_width_to_length_ratio=10, **kw)


def callout(text, target, direction=UR, color=C.dim, dist=0.9, size=FS.small):
    """Label placed `dist` away from target in `direction` with an arrow pointing at it.
    Returns VGroup(arrow, label); animate with FadeIn(c[1]), GrowArrow(c[0])."""
    label = T(text, size, color).next_to(target, direction, buff=dist)
    a = arrow(label.get_critical_point(-np.sign(direction)), target.get_critical_point(np.sign(direction)), color=color)
    return VGroup(a, label)


def highlight(mob, color=C.yellow, buff=0.1, run_time=1.2):
    """Flash a rectangle around mob (nothing stays on screen)."""
    return Circumscribe(mob, color=color, buff=buff, run_time=run_time, stroke_width=3)


def underline(mob, color=C.yellow, buff=0.08, width=3):
    """Persistent underline: self.play(Create(underline(word)))."""
    return Line(mob.get_corner(DL), mob.get_corner(DR), color=color, stroke_width=width).shift(DOWN * buff)


def frame_box(mob, color=C.yellow, buff=0.15, width=2.5):
    """Persistent rounded box around mob: self.play(Create(frame_box(x)))."""
    return SurroundingRectangle(mob, color=color, buff=buff, corner_radius=0.1, stroke_width=width)


def formula_box(*tex, label=None, size=FS.subtitle, color=C.text, stroke=C.faint):
    """Framed MathTex with an optional caption below. Parts: box.formula (MathTex), box.frame, box.caption.
    formula_box(r"\\text{score} = \\frac{\\text{passed}}{\\text{total}}", label="definition")"""
    f = M(*tex, size=size, color=color)
    fr = SurroundingRectangle(f, buff=0.32, corner_radius=0.14, stroke_color=stroke, stroke_width=2,
                              fill_color=C.panel, fill_opacity=1)
    g = VGroup(fr, f)
    g.formula, g.frame, g.caption = f, fr, None
    if label:
        g.caption = T(label, FS.small, C.dim).next_to(fr, DOWN, buff=0.2)
        g.add(g.caption)
    return g


def clear_screen(scene, run_time=0.8):
    """Fade out everything currently on screen (end of a chapter): self.play(clear_screen(self)).
    Excludes the moving-camera frame (it joins scene.mobjects once animated)."""
    frame = getattr(scene.camera, "frame", None)
    return FadeOut(Group(*[m for m in scene.mobjects if m is not frame]), run_time=run_time)


# ------------------------------------------------------------------------------------------------ chapter card


def _spaced(text, size, color, spacing=2600, weight="normal"):
    return MarkupText(f'<span letter_spacing="{spacing}" weight="{weight}">{text}</span>', font=SERIF,
                      font_size=size, color=color)


class ChapterCard(VGroup):
    """Chapter title card: spaced gold 'CHAPTER N', a thin rule, big title, optional dim subtitle."""

    def __init__(self, n, title, subtitle=None):
        super().__init__()
        self.kicker = _spaced(f"{L['chapter']} {n}", FS.label, C.gold)
        self.title = T(title, FS.huge if len(title) < 26 else FS.title)
        self.rule = Line(LEFT, RIGHT, stroke_width=2, color=C.faint).set_width(max(self.title.width, 4) + 0.8)
        self.sub = T(subtitle, FS.body, C.dim) if subtitle else VGroup()
        self.add(self.kicker, self.rule, self.title, self.sub)
        self.kicker.next_to(self.rule, UP, buff=0.32)
        self.title.next_to(self.rule, DOWN, buff=0.42)
        self.sub.next_to(self.title, DOWN, buff=0.38)
        self.move_to(ORIGIN + 0.15 * UP)

    def intro(self):
        return LaggedStart(FadeIn(self.kicker, shift=0.15 * DOWN), GrowFromCenter(self.rule),
                           Write(self.title, run_time=1.4), FadeIn(self.sub, shift=0.15 * UP), lag_ratio=0.35)

    def outro(self, head=None):
        """Fade the card; with head=heading(title) the title flies into the heading line at the top."""
        if head is None:
            return FadeOut(self, shift=0.3 * UP)
        return AnimationGroup(FadeOut(VGroup(self.kicker, self.rule, self.sub)), FadeTransform(self.title, head))


def chapter_card(n, title, subtitle=None):
    """card = chapter_card(3, "How the score is computed", "and why it lies")
    self.play(card.intro()); ...; self.play(card.outro(heading("How the score is computed")))"""
    return ChapterCard(n, title, subtitle)


# ---------------------------------------------------------------------------------------------- icons
ICONS_ALIASES = {   # short name -> Lucide file in vkit/icons (ISC licence); any raw file name also works.
    # Add more with: python tools/get_icons.py <lucide-name> ... (https://lucide.dev/icons)
    "person": "user", "crowd": "users", "office": "building", "bank": "landmark", "rocket": "rocket",
    "lightning": "zap", "robot": "bot", "stack": "layers", "wall": "arrow-right-to-line", "stopwatch": "timer",
    "knife": "slice", "coin": "circle-dollar-sign", "spreadsheet": "sheet", "warning": "triangle-alert",
    "chart": "chart-line", "bars": "chart-column", "up": "trending-up", "down": "trending-down", "news": "newspaper",
    "cross": "x", "tower": "radio-tower",
}


def icon(name, size=0.8, color=C.text, fill=0.0, width=None):
    """Line icon (Lucide) restyled to the palette. size = height of the 24x24 icon box, so all icons share
    optical size. fill = fill opacity of closed shapes (crown/coin look good with 0.25-1). width = stroke width
    (default scales with size). icon("crown", 0.5, C.gold, fill=1), icon("robot", 1.0, C.sky)."""
    m = SVGMobject(str(ICONS / f"{ICONS_ALIASES.get(name, name)}.svg"), height=size)
    m.remove(m[0])                                  # invisible 24x24 frame used only for sizing
    m.set_fill(color, opacity=fill).set_stroke(color, width=width or max(2.0, 6.5 * size))
    for s in m.get_family():
        s.cap_style, s.joint_type = CapStyleType.ROUND, LineJointType.ROUND
    return m


def crown(size=0.42, color=C.gold):
    """Solid gold crown (winner / leader badge)."""
    return icon("crown", size, color, fill=1, width=max(1.5, 3 * size))

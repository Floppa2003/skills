"""Shared look helpers: one dash style, buy/sell triangles, flashes without an end dot, text on true baselines.

    from primitives.core.look import *      # = vkit.charts + vkit.diagrams (manim, style, step plumbing) + the below

Every primitive may build on this module (it depends on vkit only); scenes import names explicitly or with *.
Colours are always arguments with neutral vkit defaults: no colour carries a film meaning here.
- Dashes (one look everywhere: DASH_LEN 0.12, DASH_RATIO 0.55, DASH_W 3; FILL_BT 0.12 faint fill under a dashed
  outline): dashed(mob, color), dashed_line(a, b), dashed_box(w, h) -> VGroup(fill, outline), solid_box(w, h),
  dashed_series(line_chart, *names) (dashed lines in a vkit line_chart: backtest / virtual series),
  hatch(w, h, color) (45-degree hatch). Build dashed things at their FINAL size: the dash count is fixed at build.
- Markers: tri_up / tri_down (buy ▲ / sell ▼ as geometry: CMU Serif has no ▲), trade_marker(side, size, color,
  virtual=False) (virtual: dashed outline + faint fill).
- Flashes: flash(mob) (transient yellow outline that leaves no dot), PassingFlash (ShowPassingFlash that hides
  once done: use it for any passing flash, e.g. along a path).
- Steps: intro_step(owner, *anims) (step() for intro(): the owner joins the scene when the step starts, not when the
  play starts), transient(parent, anim, *mobs, then=None) (mobs live in parent only while anim runs), appear(parent,
  mob), swap_into(src_parent, src, dst_parent, dst) (a piece of one diagram morphs into a piece of another),
  dim_to(mob, factor) (RELATIVE opacity: faint fills / dashes keep their look; 1 restores).
- Text on true baselines: baseline(text) (highest bottom of letters / digits that sit on the line; vkit's median
  lifts «прод» / «day,» by 0.03-0.06), align_baselines(texts), line_metrics(size) -> (ascent, descent, step),
  text_block("a\\nb", size, color, edge) (lines one step apart on true baselines; its box is pinned to the font's
  ascent / descent, so blocks placed alike share baselines: use it instead of vkit text_lines()), put_text(m, p, edge).
- Maths symbols at text size (CMU Serif has no ≈ ≥ ≤): sym(r"\\approx", size), sym_gap(text, size),
  sym_text(r"\\geq", "+0.1 bps"), approx("34 ms"), approx_text("old route ≈56 ms") (every «≈» typeset by TeX).
- Text over lines: halo(text) (C.bg copy behind: lines never touch the glyphs; NEVER set_stroke(background=True) on
  text: it notches neighbouring glyphs, «4,0» reads «4.0»), plate(text) (opaque C.bg box), HNum (vkit Num with a
  proper halo / plate).
- Geometry: Frame(center) (local -> scene mapping that follows moves of a component), inframe(m, edge=EDGE) (shift
  sideways into |x| <= edge), hits(a, b, dx, dy) (two (x0, x1, y0, y1) boxes closer than dx / dy).
- Numbers: kusd1(-2345) -> '−$2.3k' (vkit kusd rounds to whole thousands), ms(50.5) -> '50.5 ms' (locale unit),
  bps(0.14) -> '+0.14 bps'. NB = narrow no-break space (number-unit gap).

Source: latency film, common/palette.py (2026-10-18, its V-art rounds: baselines, ≈ size, flash dot,
halo notches); film colour meanings (P.*) and red/green-safe kit wrappers dropped, made generic 2026-11-11.
"""
from vkit.charts import *
from vkit.diagrams import *
from vkit.style import baseline as _kit_baseline

DASH_LEN, DASH_RATIO, DASH_W = 0.12, 0.55, 3.0     # dash length (units), dash share of a period, stroke width
FILL_BT = 0.12                                      # faint fill under a dashed outline (backtest / virtual)
EDGE = 6.55                                         # labels stay inside |x| <= EDGE (frame margin 0.5 + a hair)
NB = NNBSP
HALO = 8                                            # halo stroke width (px) of the C.bg copy behind a text
PAD = 0.06                                          # plate padding (units)

# ----------------------------------------------------------------------------------------------- dashes


def dashed(mob, color=None, width=DASH_W, opacity=1.0):
    """Dashed copy of mob's outline(s) in the one dash look (no fill): dashed(Line(a, b), C.orange)."""
    col = color or mob.get_stroke_color()
    out = VGroup(*[DashedVMobject(m, num_dashes=max(1, round(m.get_arc_length() * DASH_RATIO / DASH_LEN)),
                                  dashed_ratio=DASH_RATIO) for m in mob.family_members_with_points()])
    return out.set_stroke(col, width, opacity).set_fill(opacity=0)


def dashed_line(start, end, color=C.dim, width=DASH_W):
    """Straight dashed line between two points (one dash look)."""
    return dashed(Line(start, end), color, width)


def _shape(width, height, corner):
    return (RoundedRectangle(width=width, height=height, corner_radius=corner) if corner else
            Rectangle(width=width, height=height))


def dashed_box(width, height, color=C.text, fill=FILL_BT, stroke=DASH_W, corner=0.0):
    """Backtest / virtual block: faint fill + dashed outline. -> VGroup(fill, outline)."""
    shape = _shape(width, height, corner)
    return VGroup(shape.copy().set_stroke(width=0).set_fill(color, fill), dashed(shape, color, stroke))


def solid_box(width, height, color=C.text, opacity=1.0, corner=0.0):
    """Real / prod block: solid fill, no outline."""
    return _shape(width, height, corner).set_stroke(width=0).set_fill(color, opacity)


class _Dashes(VGroup):
    """Dashed polyline that still answers get_start() / get_end() (LineChart.draw() reads them)."""

    def get_start(self):
        return self.submobjects[0].get_start()

    def get_end(self):
        return self.submobjects[-1].get_end()


def dashed_series(lc, *names):
    """Make series `names` of a vkit line_chart dashed (one dash look), in place, before it is drawn -> lc.
    lc = dashed_series(line_chart({"prod": (x, y1), "backtest": (x, y2)}, colors=...), "backtest")"""
    for k in names:
        old = lc.lines[k]
        new = _Dashes(*dashed(old, lc.colors[k], old.get_stroke_width()).submobjects[0].submobjects)
        lc.submobjects[lc.submobjects.index(old)] = new
        lc.lines[k] = new
    return lc


def hatch(w, h, color=C.grey, gap=0.12, width=1.5, opacity=0.55):
    """45-degree hatch, lines `gap` apart, clipped to a w x h box centred at the origin (each line drawn once)."""
    d, g = gap * np.sqrt(2), VGroup()
    for c in np.arange(-h + d / 2, w, d):
        x0, x1 = max(c, 0.0), min(c + h, w)
        if x1 - x0 > 0.02:
            g.add(Line([x0 - w / 2, x0 - c - h / 2, 0], [x1 - w / 2, x1 - c - h / 2, 0]))
    return g.set_stroke(color, width, opacity)

# ---------------------------------------------------------------------------------------------- markers


def tri_up(size=0.24, color=C.text, fill=1.0):
    """Buy marker (▲ as geometry): filled triangle of height `size`."""
    return Triangle().set_stroke(color, 0).set_fill(color, fill).scale_to_fit_height(size)


def tri_down(size=0.24, color=C.text, fill=1.0):
    """Sell marker (▼ as geometry)."""
    return tri_up(size, color, fill).rotate(PI)


def trade_marker(side, size=0.24, color=C.text, virtual=False):
    """side "buy" / "bid" -> ▲, "sell" / "ask" -> ▼; virtual=True: faint fill + dashed outline."""
    m = (tri_up if side in ("buy", "bid") else tri_down)(size, color, FILL_BT * 2 if virtual else 1.0)
    return VGroup(m, dashed(m, color, 2.0)) if virtual else m

# ---------------------------------------------------------------------------------------------- flashes


class PassingFlash(ShowPassingFlash):
    """ShowPassingFlash that leaves nothing behind: its last frame is a zero-length curve, which cairo draws as a dot
    that would stay until the play ends (Succession legs, longer plays) -> hidden once done."""

    def interpolate_mobject(self, alpha):
        super().interpolate_mobject(alpha)
        if alpha >= 1:
            self.mobject.set_stroke(opacity=0)


def flash(mob, color=C.yellow, buff=0.12, run_time=1.0):
    """Transient outline around mob (nothing stays, not even an end dot; buff keeps it off the mob's own edges)."""
    return PassingFlash(SurroundingRectangle(mob, color=color, buff=buff, stroke_width=3), time_width=0.3,
                        run_time=run_time)

# ------------------------------------------------------------------------------------------------ steps


def intro_step(owner, *anims, **kw):
    """step() for a component's intro(): the owner joins the scene when this step starts, not when the play starts
    (a plain step's owner shows at full opacity during a Wait before it in a Succession). A later step of the same
    component in the same Succession still adds it at the play's start: play intro() on its own there."""
    a = step(owner, *anims, introducer=True, **kw)
    setup = a._setup_scene

    def _setup(scene):
        if owner not in scene.get_mobject_family_members():
            scene.add(owner)
        setup(scene)
    a._setup_scene = _setup
    return a


def transient(parent, anim, *mobs, then=None):
    """mobs join `parent` when anim starts and leave it when anim ends (pulse heads, flashes); then() runs after."""
    anim = into(parent, anim, *mobs)
    clean = anim.clean_up_from_scene

    def _clean(scene):
        clean(scene)
        parent.remove(*mobs)
        if then is not None:
            then()
    anim.clean_up_from_scene = _clean
    return anim


def appear(parent, mob, anim=None, **kw):
    """mob joins `parent` when the animation starts (default FadeIn): nothing shows up at build time."""
    return into(parent, anim or FadeIn(mob, **kw), mob)


def swap_into(src_parent, src, dst_parent, dst, **kw):
    """src (a piece inside group src_parent) turns into dst; at the end dst sits in dst_parent and src is gone (a bar
    of one diagram becomes a bar of the next one). Plays as a Transform; nothing is re-parented before it starts."""
    anim = Transform(src, dst.copy(), **kw)
    setup, clean = anim._setup_scene, anim.clean_up_from_scene

    def _setup(scene):
        src_parent.remove(src)
        scene.add(src)
        setup(scene)

    def _clean(scene):
        clean(scene)
        scene.remove(src)
        dst_parent.add(dst)
    anim._setup_scene, anim.clean_up_from_scene = _setup, _clean
    return anim


def dim_to(mob, factor, **kw):
    """Animate every part of mob to `factor` x its ORIGINAL opacity (1 = restore). Relative, so faint fills and
    dashed outlines keep their look (set_opacity would flatten them). Start values are read when it starts."""
    parts = mob.family_members_with_points()
    for m in parts:
        if not hasattr(m, "_op0"):
            m._op0 = (m.get_fill_opacity(), m.get_stroke_opacity())
    st = []

    def upd(_, a):
        if not st:
            st.extend((m.get_fill_opacity(), m.get_stroke_opacity()) for m in parts)
        for m, (f0, s0) in zip(parts, st):
            m.set_fill(opacity=f0 + (m._op0[0] * factor - f0) * a, family=False)
            m.set_stroke(opacity=s0 + (m._op0[1] * factor - s0) * a, family=False)
    return UpdateFromAlphaFunc(mob, upd, **kw)

# --------------------------------------------------------------------------------------------- numbers


def kusd1(x, sign=False):
    """Thousands of dollars with ONE decimal (vkit kusd() rounds to whole thousands): '−$2.3k' / '−$2,3 тыс.'."""
    return usd(x / 1e3, 1, sign) + L["k"]


def ms(x, nd=1):
    """Milliseconds with the locale unit: ms(50.5) -> '50.5 ms' / '50,5 мс'; ms(60, 0) -> '60 ms'."""
    return fmt(x, nd) + NB + next(u for u, v in L["units"] if v == 1e-3)


def bps(x, nd=2, sign=True):
    """Basis points: bps(0.14) -> '+0.14 bps'."""
    return fmt(x, nd, sign) + NB + "bps"

# ----------------------------------------------------------------------------------- text on baselines
_DESC = set("друфцщДЦЩgjpqyQ")          # letters that hang under the baseline in CMU Serif (0.06-0.08 at FS.label)


def baseline(text):
    """y of a Text's baseline: the highest bottom among its letters and digits that sit on the line. Descenders and
    every other glyph (, ; ( ) + − « $ ...: some hang, some float) are ignored, so «прод» / «day,» and «backtest»
    share a line (vkit's median glyph bottom lifts them by 0.03-0.06). vkit's median when no glyph qualifies, when
    ligatures break the glyph <-> character match («fi»), and for anything that is not a Text."""
    chars = [c for c in text.text if not c.isspace()] if isinstance(text, Text) else []
    ys = [g.get_bottom()[1] for g, c in zip(text, chars) if (c.isalpha() or c.isdecimal()) and c not in _DESC]
    return max(ys) if ys and len(chars) == len(text) else _kit_baseline(text)


def _first_text(m):
    """The first Text inside m (approx_text() rows are groups of TeX + Text)."""
    return m if isinstance(m, Text) else next(t for t in m.get_family() if isinstance(t, Text))


def align_baselines(texts, y=None):
    """Shift texts vertically so their baselines match (y defaults to the first one's)."""
    y = baseline(texts[0]) if y is None else y
    for t in texts:
        t.shift(UP * (y - baseline(t)))
    return texts


_MET = {}


def line_metrics(size):
    """(ascent, descent, step) of CMU Serif at `size`: ascender top above the baseline («Б», «б»), descender bottom
    under it («р»), and text_block()'s baseline step = ascent + descent + 0.03 (FS.label: 0.27 / 0.076 / 0.375)."""
    if size not in _MET:
        a, d = T("Бб", size), T("нр", size)
        asc, desc = a.get_top()[1] - baseline(a), baseline(d) - d.get_bottom()[1]
        _MET[size] = (asc, desc, asc + desc + 0.03)
    return _MET[size]


def text_block(text, size=FS.label, color=C.text, edge=ORIGIN, step=None):
    """'\\n'-separated lines on TRUE baselines, one every `step` units (default line_metrics(size)[2]); lines with «≈»
    get it typeset by TeX (approx_text). Use it instead of vkit text_lines(), which stacks bounding boxes: lines with /
    without ascenders or descenders jog by 5-12 px. Lines are aligned at x = 0 by edge (LEFT / ORIGIN / RIGHT), the
    first baseline at y = 0. Two invisible points pin the box to the font's ascent above the first baseline and its
    descent under the last one, whatever the letters, so blocks of one size and line count placed alike (next_to /
    align_to / arrange) share their baselines. -> VGroup(line 0, line 1, ..., top pin, bottom pin)."""
    asc, desc, st = line_metrics(size)
    st = st if step is None else step
    rows = text.split("\n")
    out = VGroup()
    for k, s in enumerate(rows):
        t = approx_text(s, size, color)
        out.add(t.shift([-t.get_critical_point(edge)[0], -k * st - baseline(_first_text(t)), 0]))
    return out.add(VectorizedPoint([0, asc, 0]), VectorizedPoint([0, -(len(rows) - 1) * st - desc, 0]))


def put_text(m, p, edge=LEFT, size=FS.small):
    """Text m with its `edge` side at p.x and its digit middle at p.y (labels on one line with marks)."""
    return m.shift([p[0] - m.get_critical_point(edge)[0], p[1] - baseline(m) - T("0", size).height / 2, 0])

# ----------------------------------------------------------------------------------- maths symbols at text size
_SYM = {}


def sym(tex, size=FS.label, color=C.text):
    """TeX symbol (≈ ≥ ≤ ×) matched to TEXT of `size`: MathTex draws 0.75 x smaller than Text at one font size, so it
    is scaled to the text's «+» and centred on the maths axis of a baseline at y = 0 (x centred on 0).
    On a text t's line: sym(r"\\approx").shift(UP * baseline(t))."""
    if size not in _SYM:
        t = T("x+x", size)
        _SYM[size] = (t[1].height / M("+", size=size).height, t[1].get_center()[1] - baseline(t))
    k, axis = _SYM[size]
    return M(tex, size=size, color=color).scale(k).move_to(UP * axis)


def sym_gap(text, size=FS.label):
    """Gap between a TeX symbol and the text after it: 0.14 at FS.label before a sign (the long CMU minus would touch
    the ≈: «≈ −13» read «≈—13»), else 0.09; scales with size."""
    return (0.14 if text[:1] in "−+" else 0.09) * size / FS.label


def sym_text(tex, text, size=FS.label, color=C.text, buff=None):
    """A maths symbol before text on one baseline: sym_text(r"\\geq", "+0.1 bps"). -> VGroup(symbol, text)."""
    t = T(text, size, color)
    s = sym(tex, size, color).shift(UP * baseline(t))
    return VGroup(s.next_to(t, LEFT, buff=sym_gap(text, size) if buff is None else buff, coor_mask=RIGHT), t)


def approx(text, size=FS.label, color=C.text):
    """'≈ 35 ms' (≈ typeset by TeX): approx(ms(35, 0))."""
    return sym_text(r"\approx", text, size, color)


def approx_text(s, size=FS.label, color=C.text):
    """One line of text where every «≈» is typeset by TeX: approx_text("old route ≈56 ms"). A plain T() if there is
    none. Parts share the first text's baseline."""
    if "≈" not in s:
        return T(s, size, color)
    head, *rest = s.split("≈")
    parts = ([T(head.strip(), size, color)] if head.strip() else []) + [approx(r.strip(), size, color) for r in rest]
    g = VGroup(*parts).arrange(RIGHT, buff=T("x x", size).width - T("xx", size).width)
    ref = baseline(_first_text(parts[0]))
    for q in parts:
        q.shift(UP * (ref - baseline(_first_text(q))))
    return g

# ------------------------------------------------------------------------------- text over lines: halo / plate


def halo(m, width=HALO):
    """Text with a C.bg copy BEHIND it (fill + wide stroke): lines passing behind never touch the glyphs.
    -> VGroup(copy, m)."""
    return VGroup(_back(m, width), m)


def _back(m, width):
    """C.bg copy of m with a wide stroke; round joins (miter joins shoot spikes from sharp glyph corners)."""
    b = m.copy().set_fill(C.bg, 1).set_stroke(C.bg, width)
    for s in b.get_family():
        s.joint_type = LineJointType.ROUND
    return b


def plate(m, pad=PAD):
    """Opaque C.bg box behind m: a line crossing the text breaks cleanly around it. -> VGroup(box, m)."""
    box = Rectangle(width=m.width + 2 * pad, height=m.height + 2 * pad).set_stroke(width=0).set_fill(C.bg, 1)
    return VGroup(box.move_to(m), m)


class HNum(Num):
    """vkit Num with a proper halo (a C.bg copy behind the glyphs; Num(back=) notches them) and true baselines.
    plate=PAD: an opaque C.bg box behind the text instead (a number that sits on a line); switch later with
    n.plate = PAD; n.set(n.s, force=True). Same API as Num: HNum("0", FS.title, C.text, ORIGIN).set("+2.5")."""

    def __init__(self, s, size=FS.small, color=C.text, edge=LEFT, back=HALO, plate=0.0, **kw):
        self.plate = plate
        super().__init__(s, size, color, edge, back=back, **kw)

    def _render(self, s):
        key = (s, self.plate)
        if key not in self.cache:
            t = T(s, **self.kw)
            p = self.plate
            box = Rectangle(width=t.width + 2 * p if p else 1e-4, height=t.height + 2 * p if p else 1e-4)
            self.cache[key] = VGroup(box.set_stroke(width=0).set_fill(C.bg, 1).move_to(t),
                                     _back(t, self.back), t)
        g = self.cache[key].copy().scale(self.k())
        t, p = g[2], self.pin.get_center()
        return g.shift([p[0] - t.get_critical_point(self.edge)[0], p[1] - baseline(t), 0])

# -------------------------------------------------------------------------------------------- geometry


class Frame:
    """Local -> scene mapping that follows moves and uniform scaling of a component (two anchor points kept inside
    the component group). f = Frame(center); group.add(f.o, f.u); f.p(x, y) -> scene point; f.s -> scale."""

    def __init__(self, center=ORIGIN):
        self.o, self.u = VectorizedPoint(np.array(center, float)), VectorizedPoint(np.array(center, float) + RIGHT)

    @property
    def s(self):
        return float(np.linalg.norm(self.u.get_center() - self.o.get_center()))

    def p(self, x, y=0.0):
        return self.o.get_center() + self.s * np.array([x, y, 0.0])


def inframe(m, edge=EDGE):
    """Shift m sideways so that it stays within |x| <= edge."""
    return m.shift(RIGHT * (max(0.0, -edge - m.get_left()[0]) - max(0.0, m.get_right()[0] - edge)))


def hits(a, b, dx=0.3, dy=0.1):
    """Boxes a, b = (x0, x1, y0, y1) come closer than dx sideways and dy vertically."""
    return a[0] < b[1] + dx and b[0] < a[1] + dx and a[2] < b[3] + dy and b[2] < a[3] + dy

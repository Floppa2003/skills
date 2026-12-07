# vkit: library cheat-sheet (Manim Community 0.21)

Exact signatures of any vkit module or primitive: `tools/oav <project> api vkit.sync` / `api charts/money_ladder`
(constructor, methods with one-line docs, the demo's calls; `--doc` adds the module docstring).

```python
# scenes/ch03_x.py   (env: source <repo>/env.sh <project>  ->  VKIT_PROJECT, PYTHONPATH=<repo>:<project>:<project>/scenes)
from vkit.charts import *        # = manim + vkit.style + charts   (vkit.diagrams also re-exports everything)
from vkit.diagrams import *
from vkit.sync import SyncScene
```

Importing `vkit.style` does four things:
- sets the background `#0F0F14`;
- sets the TeX template (Latin + Cyrillic);
- registers the bundled fonts;
- reads `config.toml` (`lang`) for number formatting.

**Conventions (all components)**
- Every component is a VGroup with named parts. Its methods **return** animations; nothing changes on screen until you play them.
  ```python
  b = bars(...)
  self.play_at("mark", b.grow())
  self.play(b.morph(new), run_time=2)
  ```
- Build a step right before playing it: steps read the component's current state.
- `VGroup` takes only VMobjects: an `ImageMobject`, `Mobject` or `PMobject` (sky dots, icons as images) raises; use
  `Group`. Fade everything: `*[FadeOut(m) for m in self.mobjects]` (or `clear_screen(self)`), not `FadeOut(VGroup(*self.mobjects))`.
- `run_time=` on `play` / `play_at` rescales any returned animation.
- Default placement: centred in the content area (between `CONTENT_BOTTOM` and `CONTENT_TOP`) at a full-frame size. Move with `.move_to` / `.shift` / `.next_to`. Prefer `width=` / `height=` kwargs to `.scale()`, which shrinks fonts below 22 px.

## SYNC (`vkit/sync.py`)

```python
class Ch01Score(SyncScene):            # a MovingCameraScene
    SCENE_ID = "ch01_score"            # reads audio/timings/ch01_score.json into self.T
    def construct(self):
        self.chapter(1, "Title", "subtitle")           # card in the lead-in (lead >= 3.0 s); its title lands as the heading
        #   self.chapter(1, "Title", card=False)        # no card: the title fades in as the heading (lead 0.7 s)
        self.play_at("mark", self.headline("Slide heading"))   # swaps the ONE heading line in place (crossfade)
        self.play(self.headline(None))                 # hide it (full-screen moment, camera move); headline(text) brings it back
        self.play_at("mark", FadeIn(x))                # wait until the mark, then play
        self.play_at("mark", anim, offset=0.3)         # 0.3 s after the mark
        self.wait_until("mark2")
        self.play(anim, run_time=self.until("mark3"))  # ends exactly at mark3 (call until() AFTER waiting)
        self.play_at(self.word("sixteen", after="mark3"), Indicate(n))   # on the spoken word (TTS spelling)
        self.end()                                     # fade everything in the 1 s tail; duration = audio
```

- `self.t("mark")` → seconds.
- `self.now` → current scene time (a property).
- `self.T["paragraphs"]`, `self.T["words"]`, `self.T["duration"]`.
- A late mark prints `[sync] <scene>: late for 'mark' by X s`.
- **One heading line per screen**, no corner tag: the chapter title and the slide headings share one slot at the top
  centre (baseline `HEAD_Y` = 3.05). Never put a second title line under it.
- `VKIT_LAYOUT=1` (the `qa` table's layout column) also flags anything that sticks to the heading: a shape or text whose
  top is closer than `HEAD_GAP` = 0.6 under the heading's bottom, within the heading's width. Content top <= ~2.3 while
  a heading is shown.

## STYLE (`vkit/style.py`)

**Colours (`C.*`, hex strings)**
- Surfaces: `bg`, `panel` (card fill), `grid` (outlines), `faint` (rules, axes), `dim` (secondary text), `text`, `white`.
- Accents: `teal`, `salmon`, `yellow` (attention), `gold` (winner, + crown), `blue`, `grey`, `pink`, `purple` (hidden/virtual, dashed), `sky`, `orange`, `red`, `green`, `sand`.
- Money: `gain` (= sky), `loss` (= orange): colour-blind safe. Never let `red` vs `green` carry meaning (the user is red-green colour-blind).
- `SERIES` = default chart series order (blue, orange, text white, yellow, purple, ...).
- Assign meanings per project in the scene guide; never reuse a colour for two meanings.

**Fonts**
- `SERIF` = "CMU Serif" (default, the 3b1b look), `SANS` = "CMU Sans Serif", `MONO` = "JetBrains Mono", `UI` = "Inter".

**Sizes (font_size at 1080p)**
- `FS.huge` 72, `FS.title` 56, `FS.subtitle` 40, `FS.body` 34, `FS.label` 28, `FS.small` 24, `FS.tiny` 22 (the minimum).

**Layout**
- The frame is 14.22 × 8 units (`FW`, `FH`); 1 unit = 135 px at 1080p.
- `MARGIN` = 0.5; `CONTENT_TOP` = 3.0 (no heading); `CONTENT_BOTTOM` = −3.5; with a heading: content top <= ~2.3 (`HEAD_Y`, `HEAD_GAP`).

**Text**
```python
T(text, size=FS.body, color=C.text, weight=NORMAL, font=SERIF, **kw)   # Text; kw: slant=ITALIC, t2c={"word": C.gold}
M(*tex, size=FS.body, color=C.text)       # MathTex; several strings = separately colourable parts: M("a", "+b")[1]
                                          # words inside math: M(r"\text{passed}")
TT(text, size=FS.small)                   # monospace: timestamps, code, digit tables (no jitter when digits change)
heading(text, size=FS.subtitle)           # the one heading line (top centre); in a SyncScene use self.headline(text)
Retitle(head, heading("new"))             # swap any mobject in place (fade out, fade in; no letter morph)
baseline(text); align_baselines([t1, t2]) # align words with/without descenders in a row
```

**Numbers**
- They follow `config.toml lang`: `ru` uses a decimal comma and a narrow-space thousands separator from 5 digits; `en` uses `1,250.5`. Both use a real minus sign.
```python
fmt(12345.6, 1)        # '12,345.6' (en) / '12 345,6' (ru);  fmt(3, sign=True) -> '+3'
pct(0.1234, 1)         # '12.3%' / '12,3 %'
usd(-1500)             # '−$1,500'
kusd(208e3)            # '$208k' / '$208 тыс.'
dur(1.5e-3, 1)         # '1.5 ms' / '1,5 мс'   (h, min, s, ms, µs, ns)
plural(n, one, few, many)   # Russian plural rule; English: one if n == 1 else many
tex_num(x, nd)         # fmt() for use inside M()
L                      # locale dict (L["pct"], L["chapter"], ...)
```

**Pieces**
```python
chapter_card(n, title, subtitle) -> ChapterCard; .intro(), .outro(heading(title))    # used by SyncScene.chapter()
formula_box(*tex, label=None, size=FS.subtitle)   # framed MathTex; .formula .frame .caption
callout(text, target, direction=UR, color=C.dim, dist=0.9)   # VGroup(arrow, label): GrowArrow(c[0]), FadeIn(c[1])
highlight(mob, color=C.yellow)     # Circumscribe flash (nothing stays)
underline(mob, color) / frame_box(mob, color)   # persistent: self.play(Create(...))
arrow(start, end, color=C.dim, width=3)         # thin consistent Arrow (points or mobjects)
pill(text, color, filled=False)    # rounded tag
legend([(name, colour), ...], direction=RIGHT, line=False)
panel(w, h)                        # rounded card background (z_index=-1 if faded in with content)
clear_screen(self)                 # FadeOut of everything except the camera frame
icon(name, size=0.8, color=C.text, fill=0.0)    # Lucide line icon; size = height of the 24x24 box
crown(size=0.42)                   # solid gold crown
```

**Icons**
- Short names: `person`, `crowd`, `office`, `bank`, `rocket`, `lightning`, `robot`, `stack`, `wall`, `stopwatch`, `knife`, `coin`, `spreadsheet`, `warning`, `chart`, `bars`, `up`, `down`, `news`, `cross`, `tower`.
- Any file in `vkit/icons/` also works by its own name: `brain`, `check`, `clock`, `crown`, `eye`, `gauge`, `ghost`, `hourglass`, `layers`, `microscope`, `scale`, `scissors`, `shield`, `skull`, `target`, `timer`, `x`, `zap`, …
- More: `python tools/get_icons.py flask-conical cpu database` (from lucide.dev).

## CHARTS (`vkit/charts.py`)

**Small helpers**
```python
nice_ticks(lo, hi, n=5); ramp(C.sky, C.yellow, C.orange, n=6); hhmm(s, t0="14:00")
Num(s, size, color, edge=LEFT)     # live re-renderable text: n.set("12.3%"); used by counters/readouts
GrowBar(mob, edge=DOWN)            # animation: bar stretches out of one edge
Plot(x_range, y_range, width=9.6, height=4.4, log_x=False, x_ticks=(), y_ticks=None, x_label=None, y_label=None,
     y_fmt=None, grid=True, zero_line=True)     # bare axes; p.c2p(x, y) (vectorised), p.x2s, p.y2s, p.box(), p.intro()
```
- Ticks are a list of values or `(value, "label")` pairs.
- On a log axis, a tick at 0 adds a fake "0" slot with an axis break.

**1. Bars**
```python
b = bars(values, labels, horizontal=False, colors=None, fmt=fmt, signed=False, *, names=None, caption=None,
         width=None, height=None, vmax=None, thickness=0.62, x_label=None)
pb = paired_bars(a, b, labels, ("runs", "cost"), fmt=pct)
```
- `values`: one list (one series) or a list of lists (series × categories).
- `signed=True`: `C.gain` / `C.loss` by sign around a zero baseline.
- Parts: `.bars[s][i]`, `.vals[s][i]`, `.cats[i]`, `.caption`.
- Animations:
  - `.grow(series=None)`;
  - `.morph(values, caption=…)` (the value axis rescales unless `vmax=` was given);
  - `.highlight(i, color=None)` (dims the others) / `.reset()`.
- For two series: `self.play(pb.grow(0)); self.play(pb.grow(1))`.

**2. Parts of a whole**
```python
sb = stacked_bar(parts, labels, colors, width=11.6, height=1.1)
w  = waffle(parts, labels, colors)          # 10x10 grid
```
- `stacked_bar`: labels go inside when they fit, otherwise on a staircase below with leaders. Animations: `.intro()`, `.fill(i)`, `.fill_all()`.
- `waffle`: animations `.intro()`, `.fill(i)`, `.fill_all()`.

**3. Lines**
```python
lc = line_chart({name: (x, y) | (x, y, lo, hi)}, log_x=False, x_ticks=(), *, y_ticks=None, x_range=None,
                y_range=None, colors=None, labels="end", y_fmt=None, x_label=None, y_label=None)
```
- `labels="end"`: names at the line ends, de-overlapped.
- Animations: `.intro()` (axes), `.draw(*names, run_time)`, `.focus(*names)` / `.unfocus()`.
- Parts: `.lines[name]`, `.dots[name]`, `.bands[name]`, `.tags[name]`.

**4. Histogram (pre-binned)**
```python
h = histogram(edges, counts, log_x=True, x_ticks=(), x_range=None, color=C.blue, density=None)
```
- Animations: `.grow()`, `.region(x0, x1, color, label)`, `.marker(x, label)`, `.clear()`.
- `.quantile(q)` returns the x of a quantile.

**5. Counter and clock**
```python
c = counter(value, fmt=fmt, prefix="", suffix="", size=FS.huge, color=C.text)
ck = clock("13:59:59.500", tz="UTC", date="03.03.2031", tracker=None)
slowmo(100)
```
- `counter`: `.count(to=None, run_time=2)` counts up and fades in on first use.
- `clock`: run it with `ck.count(1.0, run_time=10, rate_func=linear)`, or share a tracker with a raster or time series (`tracker=r.t`).
- `slowmo(100)` is the badge "slow motion ×100"; put it under the clock.

**6. Profile snapshots**
```python
cp = curve_plot(x, [snap0, snap1], labels, change=False, step=None, step_label=None, y_fmt=None, chg_scale=1)
```
- Animations: `.draw()`, `.morph(k, caption=…, ghost=True)`, `.show_step()`.
- `change=True` adds a lower panel of change bars; `step=(edges, levels)` overlays a dashed step function.

**7. Time series**
```python
ts = time_series(t, y, t_ticks=(), events=[(t, "label")], readout=lambda v: fmt(v, 1))
```
- Animations: `.intro()`, `.show_events()`, `.reveal(t_end, run_time, rate_func=linear)` (the cursor rides the tip), `.draw()`.

**8. Event raster ("rain")**
```python
r = raster(t, rows, sizes, flag, order=[key, None, ...], labels=None, t_range=None, t_ticks=())
```
- One row per key; dot area ∝ size; `colors=(C.gain, C.loss)`: [0] if the flag is True, else [1].
- Animations: `.intro()`, `.reveal(t_end, run_time)` (dots pop as the cursor passes).

## DIAGRAMS (`vkit/diagrams.py`)

**Plumbing for your own components**
```python
step(owner, *anims, **kw)       # AnimationGroup bound to the component (playing it never re-parents its pieces)
into(parent, anim, *mobs)       # mobs join `parent` only when the animation STARTS (nothing shows up early)
out(parent, *mobs, anim=None)   # fade mobs out and detach them from `parent`
```

**Helpers**
```python
wrap(text, size, width)         # greedy word wrap -> "\n"-joined lines
text_lines(text, size, color, edge=ORIGIN)   # "\n" text as a VGroup of lines
path_arrow(start, end, d0=RIGHT, d1=RIGHT, dashed=False, bend=0.8)   # smooth Bezier arrow
glow(mob, color)                # soft halo (put it behind mob)
```

**Components**
- `MoneyFlow(nodes, flows)`:
  - nodes: an icon in a ring plus a label;
  - streams: bands with width ∝ amount and coins flowing along them; several sources can merge at a junction;
  - animations: `.intro()`, `.flow(name)`, `.note(node, text)`, `.focus(node)`. See the docstring for the spec format.
- `ProfileCard(name, period, lines, icon, role, color)` + `profile_row(cards)`:
  - collapsed cards side by side;
  - `.expand()` grows a card into a large one, `.line()` / `.lines()` reveal checkmark bullets, `.collapse()` puts it back.
- `Scoreboard(left_rows, right_rows, titles, top=2.55)`: two columns, `C.gain` and `C.loss`; rows `(icon, colour, text, note)`.
  - Animations: `.intro()`, `.show("earn" | "pay", i=None)`.
  - Rows are placed at build time: set `top=` rather than moving the group.
- `Layers(labels, colors, icons)`: two translucent planes; `.intro()`, `.glow(i)`, `.calm()`, `.meet(text)`, `.merge(text)`, `.apart()`.

## Writing a project component (pattern)

```python
class Leaderboard(VGroup):
    def __init__(self, rows):
        super().__init__(); self.rows = VGroup(*[...]); self.over = VGroup(); self.add(self.rows, self.over)
    def intro(self):
        return step(self, LaggedStart(*[FadeIn(r, shift=0.2 * RIGHT) for r in self.rows], lag_ratio=0.1))
    def badge(self, i, text):              # new pieces join only when the animation starts
        b = pill(text, C.gold, filled=True).next_to(self.rows[i], RIGHT)
        return step(self, into(self.over, FadeIn(b, scale=0.8)))
```

- Methods return animations and never change the screen at build time.
- Keep the geometry defaults full-frame.
- Add a demo scene and a cheat-sheet entry.

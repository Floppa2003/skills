"""Money ladder / waterfall: $ bars on one fixed scale that appear one by one, signed numbers that never overprint.

    from primitives.charts.money_ladder import MoneyLadder, same_scale, waterfall
    ml = MoneyLadder([dict(label="prod", value=-300),
                      dict(label="backtest\\nof the week", value=-250, kind="bt", lo=-900, hi=300,
                           text="−0.2…−0.4", note="without one bad minute"),
                      dict(label="+ co-location", value=2800, kind="bt", band=True, lo=2200, hi=2800)],
                     unit="k", caption="$k per day", title="The week")
    self.play(ml.intro()); self.play(ml.show(0)); self.play(ml.show(1)); self.play(ml.bracket(0, 1, "noise"))
    self.play(ml.ref_band(1800, 2000, "history: 1.8–2.0")); self.play(ml.cum_line(cum, labels={4: "+2.5k"}))

The sign is never a colour: bars go up / down (right / left) from the zero line and carry a signed number; one bar
colour (color=, default C.text). kind="prod" = solid fill, kind="bt" (backtest / virtual) = dashed outline + faint
fill: dash only when both share the chart. unit="usd": '+1200'; unit="k": thousands '+2.8' (or fmt=); the unit itself
goes in caption= (right end of the title row; default none). ONE number size per chart: the largest of FS.title /
FS.subtitle / FS.label (<= value_size) at which no text comes closer than 0.08 to other ink and 0.25 sideways to
another text; else ValueError (never a silent overprint: shorten labels / text=, value_idx, unit="k", wider chart,
horizontal=True). Texts carry a halo; a number that a reference edge runs through gets an opaque plate.
Vertical (default): rungs side by side; labels (and notes under them) in ONE row, under the zero line when none of the
ladder's own bars goes below zero, else under the lowest ink. horizontal=True: rungs are rows, labels right-aligned
in a left column (label_width; labels=None drops it: the right panel of a row-aligned pair), numbers past the bar ends.

Rung keys: label (wrapped to <= label_lines lines in its slot, else ValueError), value, kind ("prod" | "bt"), text
(final number text instead of fmt(value); a range «+1.8–2.0» / «−0.2…−0.4» counts its first number, then the rest
fades in: +0.35 s), approx=True (TeX ≈ before the number), note (C.dim, under the label, <= note_lines lines), lo / hi
(range whisker, skipped when < 0.25 units), band=True (range rung: bar to lo + faint band lo..hi; value = far edge),
ends=(text_lo, text_hi) (labels at a band's edges), side=True (number beside the bar end), base (bar starts there:
waterfall()), sep=True (gap + thin rule before the rung, e.g. a total), attach=dict(same keys, w=0.62) (narrow block
next to the rung, shown by attach(i)).
Steps (caller's rung index i; all return animations): intro(), skeleton() (every label dimmed in place first; show(i)
lights it), show(i, source=None), show_all(lag), attach(i),
morph(i, value, text, label), highlight(*i), reset(), ref_line(value, label, kind, where), ref_band(lo, hi, label,
where, kind), clear_refs(), cum_line(values, labels={i: text}, name, spill), bracket(i0, i1, label), clear(keep=None).
show(i, source=(other, k)) + other.clear(keep=k): rung k of another ladder morphs into rung i (one story, two charts).
Parts: .bar[j] .val[j] (HNum) .lab[j] .deco[j] with j = .main[i] / .side[i]; .zero .caption .title .refs .lines .tags.
same_scale([dict(rungs=..., x=..., title=...), ...], **shared) -> ladders on ONE scale (side by side: one label row).
waterfall(parts, total_label, total=None) -> rungs of floating bars (use connect=True).
Placement by kwargs only (x, width, top, bottom): the chart fits itself inside; top=3.1 puts the title in the
heading position. Several references in one step: add the upper one first. A cumulative line next to per-day refs:
clear_refs() first (ValueError if the line would run through a text on screen).

Source: a market-making film, common/money.py MoneyLadder v1a.2 (2026-10-18, ~10 V-art rounds: one number
size, no overprint, true baselines, range counting, morph through zero); captions / labels made arguments, CSV loader
dropped, 2026-11-11.
"""

import re

from primitives.core.look import *

PROD_FILL = 0.85        # big solid-white blocks look heavy at 1.0
BAND_FILL = 0.06        # range bands / reference bands: fainter than a backtest bar's FILL_BT
SEP = 0.3               # extra gap before a rung with sep=True (a thin rule sits in it)
TXT = ("num", "note", "end")
LAB = ("lab", "lnote")                                  # the label row (checked in _collide only under the axis)


def kfmt(x, nd=1, sign=True):
    """Thousands without the unit (the unit goes in a caption): kfmt(2771) -> "+2.8", kfmt(-462) -> "−0.5"."""
    return fmt(x / 1e3, nd, sign)


UNITS = {"usd": lambda v: fmt(v, 0, sign=True), "k": kfmt}


def _values(rungs):
    """Every value a rung list reaches (bar ends, whisker / band ends, attached blocks)."""
    out = []
    for r in rungs:
        for q in (r, r.get("attach")):
            if q:
                b = q.get("base", 0.0)
                out += [b, b + q["value"], q.get("lo", b), q.get("hi", b)]
    return out


def _wh(text, size):
    """Nominal (width, height) of text_block(text, size): ascent + descent + one step per extra line, whatever the
    letters. Labels, notes, band-end labels and the title are text_blocks placed by their baselines (rows never jog);
    free single labels (ref_line / ref_band, cum_line, bracket) keep their ink boxes."""
    asc, desc, step = line_metrics(size)
    return max(T(s, size).width for s in text.split("\n")), asc + desc + text.count("\n") * step


def _band(size, h, yb):
    """(bottom, top) of a text block of nominal height h at `size` whose middle baseline is yb: one line sits ON yb
    (a table row label / note shares its number's baseline), more lines straddle it."""
    asc, desc, _ = line_metrics(size)
    t = yb + (h + asc - desc) / 2
    return t - h, t


VOWELS = set("aeiouyAEIOUYаеёиоуыэюяАЕЁИОУЫЭЮЯ")


def _hyph(text, size, width):
    """Greedy wrap like vkit wrap(), but a word wider than the line is hyphenated: the longest head that fits the
    current line, cut V|CV or VC|CV (else after any vowel), a vowel on each side: ско-рость, inven-tory."""
    rows, cur, words = [], "", text.split()
    while words:
        w = words.pop(0)
        cand = f"{cur} {w}".strip()
        if T(cand, size).width <= width:
            cur = cand
            continue
        if cur and T(w, size).width <= width:            # fits on a line of its own: no hyphen
            rows.append(cur)
            cur = w
            continue
        V = lambda c: c in VOWELS
        ok = [j for j in range(len(w) - 2, 1, -1) if w[j].isalpha() and w[j] not in "ьъй" and VOWELS & set(w[j:])
              and VOWELS & set(w[:j])]
        good = [j for j in ok if (V(w[j - 1]) and not V(w[j]) and V(w[j + 1]))          # V|CV: ско-рость
                or (not V(w[j - 1]) and not V(w[j]) and V(w[j - 2]) and V(w[j + 1]))]    # VC|CV: inven-tory
        fits = lambda js: next((j for j in js if T(f"{cur} {w[:j]}-".strip(), size).width <= width), None)
        j = fits(good) or fits([j for j in ok if V(w[j - 1])])                           # else after any vowel
        if j is None and cur:                            # no head fits after cur: start a new line with the word
            rows.append(cur)
            cur = ""
            words.insert(0, w)
            continue
        rows.append(f"{cur} {w[:j]}-".strip() if j else w)
        cur = ""
        if j:
            words.insert(0, w[j:])
    return "\n".join(rows + ([cur] if cur else []))


def _crosses(box, pts, pad=0.0):
    """Does the polyline sampled at pts (N, 2) pass through box (l, b, r, t) grown by pad?"""
    l, b, r, t = box
    return bool(np.any((pts[:, 0] > l - pad) & (pts[:, 0] < r + pad) & (pts[:, 1] > b - pad) & (pts[:, 1] < t + pad)))


class MoneyLadder(VGroup):
    """$/day bars on one fixed scale (vmin..vmax: all rungs unless given). Rungs appear one by one, nothing rescales.
    Parts (once shown), keyed by bar index j = .main[i] (rung i) or .side[i] (its attached block): .bar[j],
    .val[j] (HNum), .lab[j] (label + note), .deco[j] (whisker / band ends / ≈); always: .zero, .caption, .title,
    .refs (reference lines / bands, behind the bars), .lines (cum / connector / separator / bracket), .tags (labels).
    Steps: intro(), skeleton(factor), show(i, source=None), show_all(), attach(i), morph(i, value, text, label), highlight(*i), reset(),
    ref_line(value, label), ref_band(lo, hi, label), clear_refs(), cum_line(values, labels, name), bracket(i0, i1,
    label), clear(keep=None).
    labels (vertical): "auto" = under the zero line when none of the ladder's OWN bars / whiskers goes below zero
    (the scale may be shared) and no number comes down to the labels (a waterfall's small last rungs), else ONE row
    under the lowest ink; "axis" / "bottom" force it ("axis" with an overprint: ValueError); None = no labels.
    caption: the unit, right-aligned in the title row (at the chart's right edge + 0.3, the frame margin at most);
    ValueError if it does not keep 0.25 from the title (never a row under the title: it would read as a rung's unit).
    value_idx: rungs that get a number (default all; dense panels number only the bars that matter).
    connect=True: thin rule from each bar's end to the next bar's start (waterfall).
    loss_outline=True: prod bars of negative rungs are outlined with a faint fill (solid = plus, outline = minus).
    slot(i): scene point of rung i on the zero line, also before it is shown.
    length (value-axis length) and y0 (scene y of the local origin) are normally left to same_scale()."""

    def __init__(self, rungs, width=11.0, x=0.0, top=2.3, bottom=-3.45, horizontal=False, length=None, vmin=None,
                 vmax=None, y0=None, unit="usd", fmt=None, caption="", title=None, labels="auto", label_width=None,
                 label_lines=2, note_lines=3, value_idx=None, value_size=FS.title, label_size=FS.label,
                 connect=False, bar_width=None, color=C.text, loss_outline=False):
        super().__init__()
        self.R, self.main, self.side = [], [], {}       # all bars; caller rung i -> R index; i -> attached block
        for k, r in enumerate(rungs):
            self.main.append(len(self.R))
            self.R.append(dict(r, base=r.get("base", 0.0), kind=r.get("kind", "prod"), w=1.0))
            if "attach" in r:
                a = r["attach"]
                self.side[k] = len(self.R)
                self.R.append(dict(a, base=a.get("base", 0.0), kind=a.get("kind", "prod"), w=a.get("w", 0.62),
                                   of=self.main[-1]))
        vals = _values(rungs)
        self.olo = min(0.0, *vals)                       # the ladder's own lowest value: picks the label row
        self.lo = self.olo if vmin is None else vmin
        self.hi = max(0.0, *vals) if vmax is None else vmax
        self.f = fmt or UNITS[unit]
        self.n, self.W, self.col, self.connect, self.hz = len(self.R), width, color, connect, horizontal
        self.loss_outline = loss_outline
        self.mode = None if labels is None else "col" if horizontal else \
            labels if labels != "auto" else ("bottom" if self.olo < 0 else "axis")
        self.row = self.mode in ("axis", "bottom")      # vertical label row (notes go under the labels)
        self.vidx = set(range(self.n)) if value_idx is None else \
            {self.main[k] for k in value_idx} | set(self.side.values())
        self.ls, self.xv, self._meas, self._taken, self._lab_t, self._pre = label_size, 0.0, {}, [], None, {}
        self.d2 = T("0", FS.label).height / 2            # band-end labels: digit middle on the edge
        self._lines, self._reflab = label_lines, []
        self.lw = (label_width or 0.36 * width) if horizontal and self.mode else 0.0
        tx = (self.lw + (0.3 if self.lw else 0)) / 2 if horizontal else 0.0
        cw = T(caption, FS.label).width if caption else 0.0
        cr = min(x + width / 2 + 0.3, 6.6)              # caption's right edge: the frame margin at most
        if title and caption and x + tx + T(title, FS.subtitle).width / 2 + 0.25 > cr - cw:
            raise ValueError(f"MoneyLadder: title {title!r} and caption {caption!r} do not fit on one row "
                             f"(>= 0.25 apart): shorten the title, or caption=''")
        self.title = text_block(title, FS.subtitle).move_to([x + tx, top - 0.3, 0]) if title else VGroup()
        self.caption = VGroup()
        if caption:                                      # the unit: right end of the title row, never under it
            self.caption = cap = T(caption, FS.label, C.dim)
            cap.shift([cr - cap.get_right()[0], 0, 0])
            if title:
                cap.shift([0, baseline(self.title[0]) - baseline(cap), 0])
            else:
                cap.set_y(top - 0.22)
        # the drawing starts 0.15 under the title row, its texts (numbers, tags) 0.4 under it (vertical)
        row = [m.get_bottom()[1] for m in (self.title, self.caption) if len(m)]
        self._head = head = (top - min(row) + 0.15) if row else 0.0
        self._tgap = 0.25 if row and not horizontal else 0.0
        # category axis: slots left to right (vertical) or rows top to bottom (horizontal, local y = -u)
        self.U = top - bottom - head - 0.2
        nsep = sum(1 for r in self.R if r.get("sep"))
        slot = ((self.U if horizontal else width) - nsep * SEP) / sum(r["w"] for r in self.R)
        self.bw = bar_width or (min(0.55, 0.5 * slot) if horizontal else min(1.3, 0.56 * slot))
        u = 0.0 if horizontal else -width / 2
        for r in self.R:
            if r.get("sep"):
                r["sep_u"] = u + SEP / 2
                u += SEP
            r["slot"] = slot * r["w"]
            r["cu"] = r["bu"] = u + r["slot"] / 2
            r["bw"] = self.bw * (0.55 if "of" in r else 1.0)
            u += r["slot"]
        for r in self.R:                                 # a rung and its attached block lean towards each other
            if "of" in r:
                m = self.R[r["of"]]
                m["bu"] = m["cu"] + m["slot"] / 2 - m["bw"] / 2 - 0.07
                r["bu"] = r["cu"] - r["slot"] / 2 + r["bw"] / 2 + 0.07
        for r in self.R:
            r["lab_w"] = self.lw if horizontal else 0.9 * r["slot"]
        tries = [(label_size, False)] + ([(FS.small, False)] if label_size > FS.small else []) \
            + [(min(label_size, FS.small), True)]       # a label too wide: FS.small for all, then hyphenation
        for k, (z, hy) in enumerate(tries if self.mode else tries[:1]):
            try:
                labs = [self._wrap(r["label"], z, r["lab_w"], label_lines, hy, f"rung {i} label")
                        if self.mode else "" for i, r in enumerate(self.R)]
                break
            except ValueError:
                if k == len(tries) - 1:
                    raise
        self.ls = z
        for r, lab in zip(self.R, labs):
            r["lab"] = lab
            r["lab_wh"] = _wh(lab, z) if self.mode else (0.0, 0.0)
            if horizontal and r["lab_wh"][1] > 0.95 * r["slot"]:
                raise ValueError(f"MoneyLadder: label {r['label']!r} is taller than its row ({r['slot']:.2f}): "
                                 f"shorter label, wider label_width or fewer rows")
            r["ends_wh"] = [_wh(s, FS.label) for s in r.get("ends", ())]
            r["lnote"] = self.row and not r.get("side")  # label-row note (side numbers keep theirs under them)
        for k, r in enumerate(self.R):
            if not r.get("note"):
                r["note_txt"] = r["note_wh"] = None
                continue
            w = r["lab_w"]
            if r["lnote"]:                               # neighbours with no note and no more label lines: 1.1 x slot
                nb = [self.R[j] for j in (k - 1, k + 1) if 0 <= j < self.n]
                if all(not (q.get("note") and q["lnote"]) and q["lab"].count("\n") <= r["lab"].count("\n")
                       for q in nb):
                    w = 1.1 * r["slot"]
            r["note_txt"] = self._wrap(r["note"], FS.label, w, note_lines, what=f"rung {k} note") if r["lnote"] \
                else r["note"]
            r["note_wh"] = _wh(r["note_txt"], FS.label)
        # one number size and the value-axis length
        self._avail = avail = (width - self.lw - (0.3 if self.lw else 0)) if horizontal else top - bottom - head
        sizes = [z for z in (FS.title, FS.subtitle, FS.label) if z <= value_size]
        modes = [self.mode] + (["bottom"] if labels == "auto" and self.mode == "axis" else [])
        for self.mode in modes:                          # "auto": labels under the axis if nothing overprints them
            if any(self._try(z, length, z == sizes[-1]) for z in sizes):
                break
        else:
            raise ValueError(f"MoneyLadder: even at FS.label something overprints or does not fit (fix: unit='k', "
                             f"shorter text=, value_idx, a bigger chart); length={length}, avail={avail:.2f}")
        fy = y0 if y0 is not None else top - head - (0.1 if horizontal else self._ext[1])
        self.F = Frame([x, fy, 0])
        self._vlim = (bottom - fy, top - head - (self._tgap or 0.05) - fy)  # free-spot search: under the title row
        z0 = self._val(0)
        a, b = self._u_span()
        self.zero = Line(self.F.p(*self._pt(a, z0)), self.F.p(*self._pt(b, z0)), stroke_color=C.faint, stroke_width=2)
        self.refs, self.bars, self.lines, self.texts, self.tags = VGroup(), VGroup(), VGroup(), VGroup(), VGroup()
        self.bar, self.val, self.lab, self.deco = {}, {}, {}, {}
        self.add(self.F.o, self.F.u, self.refs, self.zero, self.caption, self.title, self.bars, self.lines,
                 self.texts, self.tags)

    # ------------------------------------------------------------------------------------------ geometry
    def _pt(self, u, w):
        """Local (x, y) of category position u and value-axis coordinate w."""
        return (w, -u) if self.hz else (u, w)

    def _rect(self, u0, u1, w0, w1):
        """Local box (l, b, r, t) of the region u0..u1 x w0..w1."""
        return (w0, -u1, w1, -u0) if self.hz else (u0, w0, u1, w1)

    def _u_span(self):
        return (-0.1, self.U + 0.1) if self.hz else (-self.W / 2 - 0.1, self.W / 2 + 0.1)

    def _val(self, v):
        """Value-axis local coordinate of a dollar value (vertical: y, 0 = vmin; horizontal: x)."""
        return (v - self.lo) * self.ks + self.xv

    def _scale(self, L):
        self.L, self.ks = L, L / (self.hi - self.lo)
        for r in self.R:
            r["whisk_on"] = "hi" in r and not r.get("band") and (r["hi"] - r["lo"]) * self.ks >= 0.25

    def _fit(self, vs, length):
        """Number size vs: value-axis length (given, or the largest that keeps everything inside self._avail) and
        the drawing's extent along the value axis (self._ext). False if it does not fit."""
        if vs not in self._meas:
            self._meas[vs] = (T("0", vs).height, sym(r"\approx", vs).width,
                              [T(self._final(i), vs).width if i in self.vidx else 0.0 for i in range(self.n)])
        self.h0, aw, nws = self._meas[vs]
        for i, (r, w) in enumerate(zip(self.R, nws)):
            r["nw"], r["ax"] = w, (aw + sym_gap(self._final(i), vs)) if r.get("approx") else 0.0
        self.vs, self.xv = vs, 0.0
        self.drop = (0.2 + self.h0) if self.olo < 0 and not self.hz else 0.0  # numbers under the lowest down-bar
        if length is None:
            lo_, hi_ = 0.1, self._avail
            for _ in range(22):
                mid = (lo_ + hi_) / 2
                e = self._ext_at(mid)
                lo_, hi_ = (mid, hi_) if e[1] - e[0] <= self._avail else (lo_, mid)
            length = lo_
        e = self._ext = self._ext_at(length)
        if self.hz:                                      # leftmost ink at the bar area's left edge
            self.xv = -self.W / 2 + self.lw + (0.3 if self.lw else 0) - e[0]
        return e[1] - e[0] <= self._avail + 0.05

    def _try(self, vs, length, last):
        """Number size vs works: fits, and at the longest value axis (or a bit shorter: collisions are not monotone in
        the length) nothing overprints; horizontal: bars keep >= 45 % of the bar area unless vs is the last resort."""
        if not self._fit(vs, length):
            return False
        for L in ([length] if length else [self.L * f for f in (1, 0.92, 0.84, 0.76, 0.68, 0.6)]):
            self._fit(vs, L)
            if not self._collide() and (not self.hz or last or self.L >= 0.45 * self._avail):
                return True
        return False

    def _ext_at(self, L):
        self._scale(L)
        B = [q for q in self._boxes() if not (self.hz and q[0] == "lab")]
        k = 2 if self.hz else 3
        return min(0.0, min(q[k] for q in B)), max(L, max(q[k + 2] + (self._tgap if q[0] in TXT else 0) for q in B))

    def _ends(self, i):
        """(start, near, far) values of rung i's bar: the bar runs start..near, a band near..far (band rungs)."""
        r = self.R[i]
        a, up = r["base"], r["value"] >= 0
        if r.get("band"):
            return a, (r["lo"] if up else r["hi"]), (r["hi"] if up else r["lo"])
        return a, a + r["value"], a + r["value"]

    def _num_end(self, i):
        """Value where rung i's number sits: the bar / band end, or beyond its whisker (+0.12 units)."""
        r = self.R[i]
        far, up = self._ends(i)[2], r["value"] >= 0
        if not r["whisk_on"] or (r.get("side") and not self.hz):
            return far
        return (max(far, r["hi"]) + 0.12 / self.ks) if up else (min(far, r["lo"]) - 0.12 / self.ks)

    def _pin(self, i, w, up):
        """Num pin (local point, edge) for a number at value-axis coordinate w: centred above / below the end
        (vertical; far enough that band-end labels keep 0.1 clear), or 0.15 right / left of the end with digits
        centred on the row (horizontal); a ≈ goes first."""
        r = self.R[i]
        if self.hz:
            return (w + (0.15 + r["ax"] if up else -0.15), -r["bu"] - self.h0 / 2), (LEFT if up else RIGHT)
        if r.get("side"):                                # beside the bar end, to its right
            return (r["bu"] + r["bw"] / 2 + 0.12 + r["ax"], w - self.h0 / 2), LEFT
        off = max([0.2] + [h / 2 + 0.2 for _, h in r["ends_wh"]])
        return (r["bu"], w + (off if up else -off - self.h0)), ORIGIN

    def _ink(self):
        """Local boxes (kind, bar index, l, b, r, t) of everything every rung draws except its label: bar, band,
        whisker, band-end labels, number (with its ≈), note beyond the number (horizontal / no label row)."""
        out = []
        for i, r in enumerate(self.R):
            up, (a, near, far) = r["value"] >= 0, self._ends(i)
            u0, u1 = r["bu"] - r["bw"] / 2, r["bu"] + r["bw"] / 2
            out.append(("bar", i) + self._rect(u0, u1, *sorted((self._val(a), self._val(near)))))
            if r.get("band"):
                out.append(("band", i) + self._rect(u0, u1, *sorted((self._val(near), self._val(far)))))
                wm = max([w for w, _ in r["ends_wh"]], default=0.0)
                right = u1 + 0.12 + wm <= self.W / 2 + 0.25          # end labels right of the bar, else left
                for (w, h), v in zip(r["ends_wh"], (r["lo"], r["hi"])):
                    c = self._val(v)
                    if self.hz:                          # above the row, centred on the edge
                        out.append(("end", i, c - w / 2, -u0 + 0.08, c + w / 2, -u0 + 0.08 + h))
                    else:                                # beside the edge, digit middle on it
                        l = (u1 + 0.12) if right else (u0 - 0.12 - w)
                        b, t = _band(FS.label, h, c - self.d2)
                        out.append(("end", i, l, b, l + w, t))
            if r["whisk_on"]:
                out.append(("whisk", i) + self._rect(r["bu"] - 0.16, r["bu"] + 0.16, self._val(r["lo"]),
                                                     self._val(r["hi"])))
            if i in self.vidx:
                (px, py), edge = self._pin(i, self._val(self._num_end(i)), up)
                l = px - r["nw"] / 2 if edge is ORIGIN else px if edge is LEFT else px - r["nw"]
                nb = (l - r["ax"], py - 0.05, l + r["nw"], py + self.h0)
                out.append(("num", i) + nb)
                if r["note_wh"] and not r["lnote"]:
                    wn, hn = r["note_wh"]
                    if self.hz:                          # after the number, on its baseline
                        l = nb[2] + 0.15 if up else nb[0] - 0.15 - wn
                        b, t = _band(FS.label, hn, py)
                        out.append(("note", i, l, b, l + wn, t))
                    elif edge is LEFT:                   # under a side number, left-aligned
                        out.append(("note", i, nb[0], nb[1] - 0.1 - hn, nb[0] + wn, nb[1] - 0.1))
                    else:                                # beyond the number (no label row)
                        b = nb[3] + 0.12 if up else nb[1] - 0.12 - hn
                        out.append(("note", i, r["bu"] - wn / 2, b, r["bu"] + wn / 2, b + hn))
        return out

    def _lab_top(self, ink):
        """Local y of the label row's top: under the zero line ("axis") or 0.25 under the lowest ink ("bottom");
        same_scale() pins it (_lab_t) so that side-by-side panels share one row."""
        if self._lab_t is not None:
            return self._lab_t
        if self.mode == "axis":
            return self._val(0) - 0.2
        return min(self._val(self.olo) - self.drop, *[q[3] for q in ink]) - 0.25

    def _boxes(self):
        """_ink() + the labels: one row (vertical; notes under the labels, kind "lnote") or the left column."""
        out = self._ink()
        if self.mode:
            t = None if self.hz else self._lab_top(out)
            for i, r in enumerate(self.R):
                wl, hl = r["lab_wh"]
                if self.hz:                              # right-aligned, on the row's number baseline
                    right = -self.W / 2 + self.lw
                    lb, lt = _band(self.ls, hl, -r["cu"] - self.h0 / 2)
                    out.append(("lab", i, right - wl, lb, right, lt))
                    continue
                c = self._cx(r, wl)
                out.append(("lab", i, c - wl / 2, t - hl, c + wl / 2, t))
                if r["note_wh"] and r["lnote"]:                  # the label's line grid continues: first note
                    wn, hn = r["note_wh"]                        # baseline one label step under its last line
                    c, (al, _, st) = self._cx(r, wn), line_metrics(self.ls)
                    tn = t - al - (r["lab"].count("\n") + 1) * st + line_metrics(FS.label)[0]
                    out.append(("lnote", i, c - wn / 2, tn - hn, c + wn / 2, tn))
        return out

    @staticmethod
    def _cx(r, w):
        """Label-row x of a w-wide text of rung r: under its bar (it leans towards an attached block), kept 0.125
        inside its slot (two leaning neighbours stay 0.25 apart); the slot centre if it is wider than that."""
        lo, hi = r["cu"] - r["slot"] / 2 + 0.125 + w / 2, r["cu"] + r["slot"] / 2 - 0.125 - w / 2
        return r["cu"] if lo > hi else min(max(r["bu"], lo), hi)

    @staticmethod
    def _hit(p, q, gap, gx=None):
        """Do boxes p, q (l, b, r, t) come closer than gap (horizontally: gx, default gap)?"""
        gx = gap if gx is None else gx
        return p[0] < q[2] + gx and q[0] < p[2] + gx and p[1] < q[3] + gap and q[1] < p[3] + gap

    def _collide(self):
        """Does a number / note / end label come closer than 0.15 to another rung's ink (to another rung's text: 0.08,
        0.25 sideways), an end label closer than 0.1 to its own number, or a text leave the chart's sides? Labels
        under the axis ("axis"; a waterfall's low numbers reach down to it) count as texts too: 0.08 from any bar or
        number, their own rung's included (the "bottom" row sits under all ink by construction)."""
        B = self._boxes() if self.mode == "axis" else self._ink()
        txt = [q for q in B if q[0] in TXT + LAB]
        if any(t[2] < -self.W / 2 - 0.25 or t[4] > self.W / 2 + 0.25 for t in txt if t[0] in TXT):
            return True
        for p in txt:
            for q in B:
                if (p[0] in LAB) and (q[0] in LAB):      # the label row is laid out by its slots
                    continue
                if q[1] == p[1]:
                    if p[0] == "end" and q[0] == "num" and self._hit(p[2:], q[2:], 0.1):
                        return True
                    if (p[0] in LAB) != (q[0] in LAB) and self._hit(p[2:], q[2:], 0.08):
                        return True
                elif self._hit(p[2:], q[2:], 0.08 if q[0] in TXT + LAB else 0.15, 0.25 if q[0] in TXT + LAB else 0.15):
                    return True
        return False

    def _local(self, m):
        """Local box of a built mobject (caption, title)."""
        s, o = self.F.s, self.F.o.get_center()
        (l, b), (r, t) = (m.get_corner(DL)[:2] - o[:2]) / s, (m.get_corner(UR)[:2] - o[:2]) / s
        return (l, b, r, t)

    def _free(self, w, h, cands, gx=0.6, pts=None, spill=0.25, text=""):
        """First candidate centre (local x, y) where a w x h label overprints nothing (every rung, shown or not,
        caption, title, refs / labels / brackets added before, the polyline pts), keeping 0.25 (sideways: gx) from
        texts and 0.1 from ink, inside the chart (spill = slack at the sides); ValueError if there is none, naming
        the text, the first candidate and what blocks the candidates most often."""
        ink = ("bar", "band", "whisk", "strip")         # gx applies to texts; ink keeps 0.1
        B = [(q[0] in ink, q[2:], f"{q[0]} of rung {q[1]}") for q in self._boxes()] \
            + [(k in ink, b, f"{k} label") for k, b in self._taken] \
            + [(False, self._local(m), n) for m, n in ((self.caption, "caption"), (self.title, "title")) if len(m)]
        lo, hi = self._vlim
        why = {}
        for cx, cy in cands:
            p = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
            bad = ([] if p[0] >= -self.W / 2 - spill and p[2] <= self.W / 2 + spill else ["chart side"]) \
                + ([] if p[1] >= lo and p[3] <= hi else ["chart bottom / title row"]) \
                + [n for k, q, n in B if self._hit(p, q, 0.1 if k else 0.25, 0.1 if k else gx)] \
                + (["the line"] if pts is not None and _crosses(p, pts, 0.1) else [])
            if not bad:
                return cx, cy
            for n in bad:
                why[n] = why.get(n, 0) + 1
        top = ", ".join(sorted(why, key=why.get, reverse=True)[:3])
        at = f" near ({cands[0][0]:.2f}, {cands[0][1]:.2f})" if cands else ""
        raise ValueError(f"MoneyLadder: no free spot for {text!r} ({w:.1f} x {h:.1f}){at}: blocked mostly by {top} "
                         f"(shorter label, fewer references at once, clear_refs(), a bigger chart)")

    def _final(self, i):
        return self.R[i].get("text") or self.f(self.R[i]["value"])

    def _geom(self, i, a, b):
        """Scene (centre, width, height) of rung i's box from value a to value b."""
        r, s = self.R[i], self.F.s
        l, bt, rt, t = self._rect(r["bu"] - r["bw"] / 2, r["bu"] + r["bw"] / 2, *sorted((self._val(a), self._val(b))))
        return self.F.p((l + rt) / 2, (bt + t) / 2), max(rt - l, 1e-3) * s, max(t - bt, 1e-3) * s

    def _block(self, i, a, b, kind, fill=None):
        """Box of rung i from value a to value b: prod = solid, bt = dashed outline + faint fill."""
        c, w, h = self._geom(i, a, b)
        if kind == "prod" and self.loss_outline and self.R[i]["value"] < 0:     # minus: outlined, faint fill
            return Rectangle(width=w, height=h).set_stroke(self.col, 2.5).set_fill(self.col, FILL_BT).move_to(c)
        m = solid_box(w, h, self.col, PROD_FILL) if kind == "prod" else dashed_box(w, h, self.col, fill or FILL_BT)
        return m.move_to(c)

    def _bar(self, i):
        """Bar of rung i at its current value. A backtest range rung: two fills under ONE dashed outline + one dashed
        divider (two dashed edges on top of each other read as a solid line = prod)."""
        r = self.R[i]
        a, near, far = self._ends(i)
        if not r.get("band"):
            return VGroup(self._block(i, a, near, r["kind"]))
        def box(v0, v1):
            c, w, h = self._geom(i, v0, v1)
            return Rectangle(width=w, height=h).move_to(c)
        if r["kind"] == "prod":                          # backtest-only chart look: thin SOLID edges, no dashes
            return VGroup(self._block(i, a, near, "prod"),
                          box(near, far).set_stroke(self.col, 2).set_fill(self.col, BAND_FILL))
        u0, u1, wn = r["bu"] - r["bw"] / 2, r["bu"] + r["bw"] / 2, self._val(near)
        return VGroup(box(a, near).set_stroke(width=0).set_fill(self.col, FILL_BT),
                      box(near, far).set_stroke(width=0).set_fill(self.col, BAND_FILL),
                      dashed(box(a, far), self.col),
                      dashed_line(self.F.p(*self._pt(u0, wn)), self.F.p(*self._pt(u1, wn)), self.col))

    @staticmethod
    def _wrap(label, size, width, lines, hyph=False, what="label"):
        """Text wrapped to <= lines lines no wider than width at `size` (hyph: long words hyphenated); ValueError
        naming `what` if it does not fit."""
        txt = "\n".join((_hyph if hyph else wrap)(line, size, width) for line in label.split("\n"))
        rows = txt.split("\n")
        if len(rows) > lines or max(T(s, size).width for s in rows) > width:
            raise ValueError(f"MoneyLadder: {what} {label!r} needs > {lines} lines or a word is wider than {width:.2f} "
                             f"units (tried {size} px{', hyphenated' if hyph else ''}): shorten it (or label_lines= / "
                             f"note_lines= / label_width=, a wider chart)")
        return txt

    def _on_zero(self, i, final, end, up):
        """Does rung i's final number sit on the zero line (a short bar near the axis)? Then it gets a plate."""
        n = self._place_num(HNum(final, self.vs, self.col, ORIGIN).scale(self.F.s), i, end, up).set(final).text[2]
        (x0, y0, _), (x1, y1, _) = n.get_corner(DL), n.get_corner(UR)
        (a0, b0, _), (a1, b1, _) = self.zero.get_corner(DL), self.zero.get_corner(UR)
        return a0 < x1 and x0 < a1 and b0 < y1 and y0 < b1

    def _place_num(self, m, i, v, up):
        (px, py), edge = self._pin(i, self._val(v), up)
        return m.place(self.F.p(px, py), edge)

    def _put(self, text, size, color, box, edge=ORIGIN):
        """text_block(text) in local box (l, b, r, t): first baseline one ascent under the box top, lines aligned by
        edge (LEFT / ORIGIN / RIGHT) at the box's side / middle. Boxes of one row share their tops, so line k of every
        text in the row shares one baseline."""
        l, b, r, t = box
        blk = text_block(text, size, color, edge).scale(self.F.s, about_point=ORIGIN)
        return blk.shift(self.F.p((l + r + edge[0] * (r - l)) / 2, t - line_metrics(size)[0]))

    def _label(self, i, boxes):
        """Label of rung i (+ its note under it, label row) at its boxes (horizontal: right-aligned, on the row's
        number baseline)."""
        r = self.R[i]
        lab = VGroup(self._put(r["lab"], self.ls, C.text, boxes["lab"][0], RIGHT if self.hz else ORIGIN))
        if "lnote" in boxes:
            lab.add(self._put(r["note_txt"], FS.label, C.dim, boxes["lnote"][0]))
        return lab

    def _rung_boxes(self, i):
        """{kind: [local boxes]} of bar index i."""
        boxes = {}
        for q in self._boxes():
            if q[1] == i:
                boxes.setdefault(q[0], []).append(q[2:])
        return boxes

    def slot(self, i):
        """Scene point of rung i's bar centre on the zero line (for overlays before the rung is shown)."""
        r = self.R[self.main[i]]
        return self.F.p(*self._pt(r["bu"], self._val(0)))

    # --------------------------------------------------------------------------------------------- steps
    def intro(self, run_time=0.9):
        """Zero line, caption, title."""
        return intro_step(self, Create(self.zero), FadeIn(self.caption), FadeIn(self.title), lag_ratio=0.3,
                          run_time=run_time)

    def skeleton(self, factor=0.3, run_time=0.8):
        """The plan before the numbers: the label of every rung not shown yet fades in at `factor` of its opacity, in
        its final place; show(i) then lights rung i's label instead of fading it in (lists that fill with the voice)."""
        labs = []
        for i in self.main:
            if self.mode and i not in self.bar and i not in self._pre:
                lab = self._pre[i] = self._label(i, self._rung_boxes(i))
                for m in lab.family_members_with_points():       # dim_to(lab, 1.0) restores the full opacity
                    m._op0 = (m.get_fill_opacity(), m.get_stroke_opacity())
                    m.set_fill(opacity=factor * m._op0[0]).set_stroke(opacity=factor * m._op0[1])
                labs.append(lab)
        return step(self, *[into(self.texts, FadeIn(m), m) for m in labs], run_time=run_time)

    def show(self, i, source=None, run_time=1.3):
        """Rung i: bar grows out of its base, its number counts up, its label fades in; whisker / band ends / ≈
        follow. A range text («+1.8–2.0», «−0.2…−0.4») counts to its first number (the near edge) while the bar /
        band grows to its full extent, then the rest fades in after it (+0.35 s). connect=True: a thin rule first
        joins the previous bar's end to this bar; sep=True: a separator. source=(ladder, k): instead, rung k of that
        ladder (bar, number, label) moves / morphs into rung i (e.g. the opening rung becomes the history base): play
        it with ladder.clear(keep=k)."""
        return self._show(self.main[i], run_time, source)

    def _show(self, i, run_time=1.3, source=None):
        r, s = self.R[i], self.F.s
        up, a = r["value"] >= 0, r["base"]
        bar = self._bar(i)
        final, end = self._final(i), self._num_end(i)
        boxes = self._rung_boxes(i)
        num, deco = None, VGroup()
        if i in self.vidx:
            num = HNum(final, self.vs, self.col, ORIGIN, plate=PAD if r.get("plate") or self._on_zero(i, final, end, up)
                       else 0.0).scale(s)
            self._place_num(num, i, a, up).set(self.f(0))
            if r.get("approx"):                          # ≈ at the number box's left, on the number's baseline
                l, b = boxes["num"][0][:2]
                sm = sym(r"\approx", self.vs, self.col)
                x = l + sm.width / 2
                deco.add(halo(sm.scale(s, about_point=ORIGIN).shift(self.F.p(x, b + 0.05))))
        if "note" in boxes:
            e = (LEFT if up else RIGHT) if self.hz else (LEFT if r.get("side") else ORIGIN)
            deco.add(halo(self._put(r["note_txt"], FS.label, C.dim, boxes["note"][0], e)))
        for t, box in zip(r.get("ends", ()), boxes.get("end", [])):
            deco.add(halo(self._put(t, FS.label, C.text, box)))
        if r["whisk_on"]:
            p0, p1 = (self.F.p(*self._pt(r["bu"], self._val(r[k]))) for k in ("lo", "hi"))
            cap = 0.16 * s * (UP if self.hz else RIGHT)
            deco.add(VGroup(Line(p0, p1), Line(p0 - cap, p0 + cap), Line(p1 - cap, p1 + cap)).set_stroke(C.dim, 3))
        pre = self._pre.pop(i, None)                     # laid out dimmed by skeleton(): light it
        lab = pre or (self._label(i, boxes) if self.mode else None)
        self.bar[i], self.val[i], self.lab[i], self.deco[i] = bar, num, lab, deco
        r["shown"] = True
        if source is not None:
            L, k = source[0], source[0].main[source[1]]
            if num is not None:
                self._place_num(num, i, end, up).set(final)
            moves = [(L.bars, L.bar[k], self.bars, bar), (L.texts, L.val[k], self.texts, num),
                     (L.texts, L.lab.get(k), self.texts, lab)]
            seq = [AnimationGroup(*[swap_into(*m) for m in moves if m[1] is not None and m[3] is not None],
                                  run_time=run_time)]
        else:
            rng = re.match(r"([^–…]*\d[^–…]*)([–…].+)", final) if num is not None else None
            f, stop = self._first(rng[1]) if rng else (self.f, self._ends(i)[2] - a)
            wf = T(final, self.vs).width if rng else 0

            def count(m, t):                             # a range («+1.8–2.0») counts its first number (the near
                v = a + (end - a) * t                    # edge), sitting where it does in the final text
                txt = (rng[1] if rng else final) if t >= 1 else f(stop * t)
                if rng:
                    (px, py), e = self._pin(i, self._val(v), up)
                    m.place(self.F.p(px - wf * (1 + e[0]) / 2, py), LEFT)
                else:
                    self._place_num(m, i, v, up)
                m.set(txt)
                m.set_opacity(min(1, 3 * t) if any(c in "123456789" for c in txt) else 0)
            grow = (LEFT if up else RIGHT) if self.hz else (DOWN if up else UP)
            anims = [into(self.bars, GrowBar(bar, grow), bar)]
            if num is not None:
                anims.append(into(self.texts, UpdateFromAlphaFunc(num, count), num))
            if pre is not None:
                anims.append(dim_to(pre, 1.0))
            elif lab is not None:
                anims.append(into(self.texts, FadeIn(lab, shift=0.1 * (RIGHT if self.hz else DOWN)), lab))
            seq = [AnimationGroup(*anims, run_time=run_time)] + (self._reveal(num, i, rng, end, up) if rng else [])
        if len(deco):
            seq.append(into(self.texts, FadeIn(deco, run_time=0.5), deco))
        pre = []
        if r.get("sep"):
            a0, b0 = (-self.W / 2, self.W / 2) if self.hz else (self._val(self.lo) - 0.1, self._val(self.hi) + 0.1)
            p = (lambda c: self.F.p(c, -r["sep_u"])) if self.hz else (lambda c: self.F.p(r["sep_u"], c))
            rule = Line(p(a0), p(b0), stroke_color=C.faint, stroke_width=2)
            pre.append(into(self.lines, Create(rule), rule))
        if self.connect and i > 0 and self.R[i - 1].get("shown"):
            q, w = self.R[i - 1], self._val(self._ends(i - 1)[2])
            rule = Line(self.F.p(*self._pt(q["bu"] + q["bw"] / 2, w)), self.F.p(*self._pt(r["bu"] - r["bw"] / 2, w)),
                        stroke_color=C.dim, stroke_width=2)
            pre.append(into(self.lines, Create(rule), rule))
        if pre:
            seq.insert(0, AnimationGroup(*pre, run_time=0.4))
        return step(self, Succession(*seq) if len(seq) > 1 else seq[0])

    @staticmethod
    def _first(s):
        """(formatter, value) counting up to a range text's first number as written: «−0.25» -> 2 decimals."""
        x = s.strip()
        g = lambda v, nd=len(x.partition(L["dec"])[2]), sg=x[0] == "+": fmt(v, nd, sg)
        return g, float(x.replace(MINUS, "-").replace(L["thou"], "").replace(L["dec"], "."))

    def _reveal(self, num, i, rng, end, up):
        """After a range's count: the number becomes the whole text in the same place and its second part («–2.7»,
        «…−0.55») fades in, glyphs and halo together (a separate halo'd piece would notch the first part)."""
        n1 = len([c for c in rng[1] if not c.isspace()])

        def fade(m, t):
            self._place_num(m, i, end, up).set(rng[0])
            for part in m.text[1:]:                      # HNum: (plate box, halo copy, glyphs)
                part[n1:].set_opacity(t)
        return [UpdateFromAlphaFunc(num, fade, run_time=0.35)]

    def show_all(self, lag=0.5, run_time=None):
        """All rungs one after another (attached blocks wait for attach(i))."""
        return step(self, LaggedStart(*[self._show(j) for j in self.main], lag_ratio=lag,
                                      **({"run_time": run_time} if run_time else {})))

    def attach(self, i, run_time=1.0):
        """The block attached to rung i (rung key attach=...) appears: bar, number, its label."""
        return self._show(self.side[i], run_time)

    def morph(self, i, value, text=None, label=None, run_time=1.2):
        """Shown rung i (not a range rung) changes to a new value: the bar's end moves (through zero if the sign
        changes), the number counts to fmt(value) (or text) at the moving end, above / below it by the CURRENT sign;
        label= cross-fades its label (e.g. the opening rung 3,1 -> 2,0 -> 1,5)."""
        i = self.main[i]
        r = self.R[i]
        a, v0 = r["base"], r["value"]
        r["value"], r["text"] = value, text
        final = self._final(i)
        vt = lambda t: v0 + (value - v0) * t
        anims = [UpdateFromAlphaFunc(self.bar[i], lambda m, t: m.become(VGroup(self._block(i, a, a + vt(t),
                                                                                          r["kind"]))))]
        if self.val[i] is not None:
            r["nw"] = T(final, self.vs).width

            def count(m, t):
                self._place_num(m, i, a + vt(t), vt(t) >= 0)
                m.set(final if t >= 1 else self.f(vt(t)))
            anims.append(UpdateFromAlphaFunc(self.val[i], count))
        if label is not None:
            r["label"], r["lab"] = label, self._wrap(label, self.ls, r["lab_w"], self._lines, True, f"rung {i} label")
            r["lab_wh"] = _wh(r["lab"], self.ls)
            new = self._label(i, {q[0]: [q[2:]] for q in self._boxes() if q[1] == i and q[0] in ("lab", "lnote")})
            anims += [out(self.texts, self.lab[i]), into(self.texts, FadeIn(new), new)]
            self.lab[i] = new
        return step(self, *anims, run_time=run_time)

    def highlight(self, *idx, factor=0.25, keep_lines=False, run_time=0.8):
        """Every shown rung not in idx dims to `factor` of its opacity (bar, number, label, decorations; a rung's
        attached block goes with it), and so do references, lines and their labels unless keep_lines=True.
        highlight() with no index dims everything shown."""
        keep = {self.main[k] for k in idx} | {self.side[k] for k in idx if k in self.side}
        anims = [dim_to(m, 1.0 if keep_lines else factor) for m in [*self.refs, *self.lines, *self.tags]]
        for i in self.bar:
            parts = [d[i] for d in (self.bar, self.lab, self.val, self.deco) if d.get(i) is not None]
            anims += [dim_to(m, 1.0 if i in keep else factor) for m in parts]
        return step(self, *anims, run_time=run_time)

    def reset(self, run_time=0.8):
        """Undo highlight()."""
        return self.highlight(*range(len(self.main)), keep_lines=True, run_time=run_time)

    def ref_line(self, value, label=None, kind="bt", where="above", source=None, run_time=1.0):
        """Reference across the chart at `value` (e.g. the history promise), behind the bars: dashed for a backtest
        level, thin solid rule for a prod level. The label (FS.label) goes to the first free spot: vertical -
        left-aligned at the chart's left edge just above the line (where="below": under it), then further right,
        then the other side; horizontal - above the top row, then beside the line in a row.
        source=mob: the line grows out of a copy of mob (e.g. a bar of the previous ladder) instead of being drawn."""
        w0 = self._val(value)
        a, b = self._u_span()
        p0, p1 = self.F.p(*self._pt(a, w0)), self.F.p(*self._pt(b, w0))
        ln = dashed_line(p0, p1, self.col, 2.5) if kind == "bt" else Line(p0, p1, stroke_color=self.col, stroke_width=2.5)
        return self._ref(ln, Create(ln), w0, w0, label, self.col, where, source, run_time, (w0,))

    def ref_band(self, lo, hi, label=None, where="above", kind="bt", source=None, run_time=1.0):
        """Reference RANGE across the chart, as context: faint fill + two C.dim edges (kind="bt": dashed;
        kind="prod": thin solid, for a backtest-only chart), behind the bars; a band thinner than 0.25 on screen is
        the fill alone (two edges 15-18 px apart read as one double line). Label in C.dim, placed like ref_line's:
        where="above" (over the top edge) / "below" (under the bottom edge) / "inside" (between the edges, if the
        band is tall enough; no headroom needed). Two bands: label them apart (upper one above or inside, lower one
        below) and add the upper one first."""
        w0, w1 = self._val(lo), self._val(hi)
        a, b = self._u_span()
        (l, bt, rt, t), s = self._rect(a, b, w0, w1), self.F.s
        fill = Rectangle(width=(rt - l) * s, height=(t - bt) * s).set_stroke(width=0).set_fill(self.col, BAND_FILL)
        edge = (lambda p, q: dashed_line(p, q, C.dim, 2.5)) if kind == "bt" else \
            (lambda p, q: Line(p, q, stroke_color=C.dim, stroke_width=2))
        ws = (w0, w1) if (w1 - w0) * s >= 0.25 else ()
        g = VGroup(fill.move_to(self.F.p((l + rt) / 2, (bt + t) / 2)),
                   *[edge(self.F.p(*self._pt(a, w)), self.F.p(*self._pt(b, w))) for w in ws])
        return self._ref(g, AnimationGroup(FadeIn(g[0]), *[Create(e) for e in g[1:]]), w0, w1, label, C.dim, where,
                         source, run_time, ws)

    def _ref(self, g, appear, w0, w1, label, color, where, source, run_time, lines):
        """Shared part of ref_line / ref_band: lines = the values where an edge line is drawn."""
        if source is None:
            anims = [into(self.refs, appear, g)]
        else:
            src = source.copy()
            anims = [into(self.refs, Transform(src, g), src)]
        k = 2 if self.hz else 3
        for q in self._ink():                            # numbers an edge runs through get an opaque plate
            if q[0] == "num" and any(q[k] - PAD < w < q[k + 2] + PAD for w in lines):
                self.R[q[1]]["plate"] = True
                if self.val.get(q[1]) is not None:
                    self.val[q[1]].plate = PAD
                    self.val[q[1]].set(self.val[q[1]].s, force=True)
        if label:
            t = T(label, FS.label, color)
            w, h = t.width, t.height
            if self.hz:
                cands = [((w0 + w1) / 2, 0.25 + h / 2)] + [(c + d * (0.15 + w / 2), -r["cu"])
                                                            for c, d in ((w1, 1), (w0, -1)) for r in self.R]
            else:
                xs = np.arange(-self.W / 2 + w / 2, self.W / 2 - w / 2 + 1e-9, 0.2)
                ys = {"above": [w1 + 0.12 + h / 2], "below": [w0 - 0.12 - h / 2],
                      "inside": [(w0 + w1) / 2] if w1 - w0 >= h + 0.1 else []}
                order = [where] + [q for q in ("above", "below") if q != where]
                cands = [(cx, cy) for q in order for cy in ys[q] for cx in xs]
            cx, cy = self._free(w, h, cands, text=label)
            self._taken.append(("ref", (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)))
            t = halo(t.scale(self.F.s).move_to(self.F.p(cx, cy)))
            self._reflab.append(t)
            anims.append(into(self.tags, FadeIn(t), t))
        self._taken.append(("strip", self._rect(*self._u_span(), w0 - 0.03, w1 + 0.03)))
        return step(self, *anims, lag_ratio=0.5, run_time=run_time)

    def clear_refs(self, run_time=0.6):
        """Fade out every ref_line / ref_band and its label once their job is done (e.g. before cum_line: never a
        per-day reference and a cumulative line on one axis). Call it after the references have played."""
        self._taken = [q for q in self._taken if q[0] not in ("strip", "ref")]
        labs, self._reflab = self._reflab, []
        return step(self, out(self.refs, *self.refs), out(self.tags, *labs), run_time=run_time)

    def cum_line(self, values=None, labels=None, name=None, spill=0.25, run_time=1.6):
        """Running total over the rungs: a line with dots, drawn in rung order (dark edges, so it reads over white
        bars). values default to the cumulative sum; labels {i: text} (default: the last total) go to the first free
        spot around their dot that the line does not cross; name (e.g. «cumulative») labels the line itself.
        spill: how far labels may stick out of the chart's sides (free room next to the panel, e.g. 1.5 for the end
        label right of the last dot). ValueError if no spot is free, or if the line would run through a text on
        screen (a ref label: clear_refs() first)."""
        cum = np.cumsum([self.R[j]["value"] for j in self.main]) if values is None else np.asarray(values, float)
        loc = [self._pt(self.R[j]["bu"], self._val(c)) for j, c in zip(self.main, cum)]
        pts = np.vstack([np.linspace(p, q, 40) for p, q in zip(loc[:-1], loc[1:])])
        on = [q[2:] for q in self._ink() if q[0] in TXT and self.R[q[1]].get("shown")] + \
             [b for k, b in self._taken if k in ("ref", "brk")]
        if any(_crosses(b, pts) for b in on):
            raise ValueError("MoneyLadder.cum_line: the line runs through a text on screen (clear_refs() first?)")
        ln = VMobject().set_points_as_corners([self.F.p(*q) for q in loc]).set_stroke(self.col, 4)
        ln.set_stroke(C.bg, 10, background=True)
        dots = VGroup(*[Dot(self.F.p(*q), 0.09, color=self.col).set_stroke(C.bg, 3, background=True) for q in loc])
        bars = {q[1]: q[2:] for q in self._ink() if q[0] == "bar"}
        tags = VGroup()
        for k, s in (labels or {len(cum) - 1: self.f(cum[-1])}).items():
            t = T(s, FS.label, self.col)
            w, h, (x, y) = t.width, t.height, loc[k]
            dx, dy = 0.16 + w / 2, 0.18 + h / 2
            sg = -1 if k > 0 and cum[k] < cum[k - 1] else 1
            fw = (dx, 0) if self.hz else (0, dy)          # along the value axis
            sd = (0, dy) if self.hz else (dx, 0)          # across it
            l, b, r, tp = bars[self.main[k]]
            cands = [(x + sg * fw[0], y + sg * fw[1]), (x - sg * fw[0], y - sg * fw[1]), (x + sd[0], y + sd[1]),
                     (x - sd[0], y - sd[1]), (x + dx, y + dy), (x - dx, y + dy), (x + dx, y - dy), (x - dx, y - dy)]
            for j in range(1, 5):                        # further out along the value axis (e.g. under a peak,
                for c in (0, 0.4, -0.4):                 # between the two segments)
                    e = dy + 0.2 * j
                    cands += [(x + c, y - sg * e), (x + c, y + sg * e)] if not self.hz else \
                        [(x - sg * (dx + 0.2 * j), y + c), (x + sg * (dx + 0.2 * j), y + c)]
            cands += [(r + dx, y), (l - dx, y)]          # beside the rung's own bar (never on top of it)
            cands.sort(key=lambda c: np.hypot(max(0, abs(c[0] - x) - w / 2), max(0, abs(c[1] - y) - h / 2)))
            cx, cy = self._free(w, h, cands, gx=0.25, pts=pts, spill=spill, text=s)   # nearest free spot
            self._taken.append(("cum", (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)))
            tags.add(halo(t.scale(self.F.s).move_to(self.F.p(cx, cy))))
        if name:
            t = T(name, FS.label, self.col)
            w, h = t.width, t.height
            cands = []                                   # just above (else below) the line, left to right
            if self.hz:
                for (x0, y0), (x1, y1) in zip(loc[:-1], loc[1:]):
                    cands += [(max(x0, x1) + 0.2 + w / 2, (y0 + y1) / 2), (min(x0, x1) - 0.2 - w / 2, (y0 + y1) / 2)]
            else:
                for cx in np.arange(-self.W / 2 + w / 2, self.W / 2 - w / 2 + 1e-9, 0.2):
                    ys = pts[np.abs(pts[:, 0] - cx) <= w / 2 + 0.1, 1]
                    if len(ys):
                        cands += [(cx, ys.max() + 0.2 + h / 2), (cx, ys.min() - 0.2 - h / 2)]
            cx, cy = self._free(w, h, cands, gx=0.25, pts=pts, spill=spill, text=name)
            self._taken.append(("cum", (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)))
            tags.add(halo(t.scale(self.F.s).move_to(self.F.p(cx, cy))))
        return step(self, into(self.lines, AnimationGroup(Create(ln), LaggedStart(*[GrowFromCenter(d) for d in dots],
                                                                                  lag_ratio=0.2), lag_ratio=0.1),
                               ln, dots),
                    into(self.tags, FadeIn(tags), tags), lag_ratio=0.7, run_time=run_time)

    def bracket(self, i0, i1, label, run_time=0.8):
        """Vertical ladders: a C.dim bracket over rungs i0..i1 (their bars, ticks down) with its label (C.text: the
        spoken point) in the gap of the line, |— within noise —|, or above the line when it is wider than the
        span; placed over the rungs' own ink, e.g. bracket(0, 1, «within noise») over prod and the backtest."""
        a, b = self.main[i0], self.main[i1]
        l, r = self.R[a]["bu"] - self.R[a]["bw"] / 2, self.R[b]["bu"] + self.R[b]["bw"] / 2
        t = T(label, FS.label, C.text)
        w, h = t.width, t.height
        inline = w + 0.5 <= r - l                        # >= 0.13 of line on each side of the label
        W, H = (r - l, h) if inline else (max(w, r - l), h + 0.2)   # above: label + 0.08 + line with 0.12 ticks
        y = max([self._val(0)] + [q[5] for q in self._ink() if q[2] < r and q[4] > l]) + 0.12   # _free: ink 0.1
        cx, cy = self._free(W, H, [((l + r) / 2, y + H / 2 + 0.2 * k) for k in range(12)], gx=0.25, text=label)
        self._taken.append(("brk", (cx - W / 2, cy - H / 2, cx + W / 2, cy + H / 2)))
        yb = cy if inline else cy - H / 2 + 0.12
        p = lambda u, v: self.F.p(u, v)
        segs = [(l, cx - w / 2 - 0.12), (cx + w / 2 + 0.12, r)] if inline else [(l, r)]
        br = VGroup(*[Line(p(u0, yb), p(u1, yb)) for u0, u1 in segs], Line(p(l, yb), p(l, yb - 0.12)),
                    Line(p(r, yb), p(r, yb - 0.12))).set_stroke(C.dim, 2.5)
        t = halo(t.scale(self.F.s).move_to(p(cx, cy if inline else cy + H / 2 - h / 2)))
        return step(self, into(self.lines, Create(br), br), into(self.tags, FadeIn(t), t), lag_ratio=0.5,
                    run_time=run_time)

    def clear(self, keep=None, run_time=0.6):
        """Fade the whole ladder out except rung `keep`'s bar / number / label, which the next ladder takes over in
        the same play(): self.play(a.clear(keep=0), b.intro(), b.show(0, source=(a, 0)))."""
        kj = None if keep is None else self.main[keep]
        rest = lambda d: [m for j, m in d.items() if m is not None and j != kj]
        return step(self, out(self, self.zero, self.caption, self.title), out(self.refs, *self.refs),
                    out(self.lines, *self.lines), out(self.tags, *self.tags), out(self.bars, *rest(self.bar)),
                    out(self.texts, *rest(self.val), *rest(self.lab), *self.deco.values()), run_time=run_time)


def same_scale(panels, same_size=True, **kw):
    """MoneyLadders on ONE scale: the same vmin / vmax (over all panels unless given), number size, value-axis length
    and (vertical) zero line - side by side (different x: one shared label row) or one after another in the same
    place (e.g. a history ladder that collapses into ref_band()s on the next one). panels: per-panel kwargs (rungs=,
    x=, width=, title=, labels=None, ...); kw: shared kwargs (unit, top, bottom, horizontal, caption, ...). Same
    caption / title presence everywhere. same_size=False: each panel keeps its own number size. -> list.
        a, b = same_scale([dict(rungs=r1, x=-3.5, width=5.8, title="book 1"), dict(rungs=r2, x=3.5, width=5.8,
                                                                                     title="book 2")], caption="")"""
    vals = [v for p in panels for v in _values(p["rungs"])]
    kw = {"vmin": min(0.0, *vals), "vmax": max(0.0, *vals), **kw}
    vs = [kw.pop("value_size", FS.title)] * len(panels)
    while True:
        ms = [MoneyLadder(**p, value_size=z, **kw) for p, z in zip(panels, vs)]
        vs = [min(m.vs for m in ms)] * len(ms) if same_size else [m.vs for m in ms]
        lo_, hi_ = 0.1, max(m._avail for m in ms)
        for _ in range(22):
            mid = (lo_ + hi_) / 2
            ok = all([m._fit(z, mid) for m, z in zip(ms, vs)])
            if not ms[0].hz:
                ok = ok and max(m._ext[1] for m in ms) - min(m._ext[0] for m in ms) <= min(m._avail for m in ms)
            lo_, hi_ = (mid, hi_) if ok else (lo_, mid)
        for m, z in zip(ms, vs):
            m._fit(z, lo_)
        y0 = None if ms[0].hz else kw.get("top", 2.3) - max(m._head for m in ms) - max(m._ext[1] for m in ms)
        out = [MoneyLadder(**p, value_size=z, length=lo_, y0=y0, **kw) for p, z in zip(panels, vs)]
        if all(m.vs == z for m, z in zip(out, vs)):
            row = [m for m in out if m.row]
            if len({p.get("x", kw.get("x", 0.0)) for p in panels}) > 1 and row:
                t = min(m._lab_top(m._ink()) for m in row)
                for m in row:
                    m._lab_t = t
            return out
        vs = [m.vs for m in out] if not same_size else [min(m.vs for m in out)] * len(out)


def waterfall(parts, total_label, total=None, total_kind="prod", kinds=None):
    """Rungs for a waterfall split: each part floats from the running total; the last rung is the total from 0.
    total= shows the reported total when rounded parts don't add up exactly.
    waterfall([("spread", -3500), ("inventory", 1500), ("fees and rebates", 600)], "day total", total=-1400)
    -> MoneyLadder(rungs, connect=True)"""
    rungs, run = [], 0.0
    for j, (lab, v) in enumerate(parts):
        rungs.append(dict(label=lab, value=v, base=run, kind=(kinds or ["prod"] * len(parts))[j]))
        run += v
    return rungs + [dict(label=total_label, value=run if total is None else total, base=0.0, kind=total_kind)]

# Storyboard format (one file per chapter, written BEFORE the scene code)

A storyboard turns the narration of one chapter into an exact, checkable visual plan: one block per `[[mark]]`,
with the time, what is on screen, which data file and column feed it, and which colour plays which role. The director
(or the scene agent, reviewed by the director) writes it after TTS, when the mark times are known; the scene agent
codes from it and the reviewer checks the frames against it. It catches "what exactly do we show here" before any
render, and makes data provenance explicit.

File: `scenes/storyboard_<scene_id>.txt` (plain text, <= ~100 lines per chapter). Times come from
`audio/timings/<scene_id>.json` (marks) and `self.word(...)` targets (spoken words).

## Layout

```
<scene_id> «<chapter title>» — storyboard v<N> (<duration> s; marks from audio/timings/<scene_id>.json)
==================================================================================================
Visual spine: <the ONE object the chapter is built around and how it transforms, start -> end, in one paragraph>
<chapter-wide rules: headings (one line, swapped by self.headline), where the data lives>

0.0–4.0  card: self.chapter(n, "<title>", "<subtitle>") -> the title lands as the heading at 4.0.

A. <SECTION NAME>   DATA <file(s)> (<date / filter / units>)
[<mark>] <t>  <exact visual: objects, positions, sizes, values with units, which component / primitive>;
       at «<spoken word>» <t>: <sub-beat: pulse, label, counter>. facts <key in script/facts.md> = <value>.
       NB <discrepancy between narration and data, if any: report it, do not silently fix it>
[<mark>] <t>  ...

B. <NEXT SECTION>   DATA ...
...
[end] <t>  <what is on screen before self.end()>

Colour roles: <colour> = <meaning>, ... (the film's fixed mapping; never red vs green)
Primitives / components: <catalogue entries and common/ components used>
Open questions: <anything the director must decide>
```

## Rules

- **One block per mark**, in time order, named exactly like the mark; sub-beats on spoken words with their times.
- **Exact numbers with units and their source**: the data file and column (or the `facts.md` key) for every number
  shown. If narration and data disagree, write `NB` and tell the director.
- **Name the component**: vkit / catalogue primitive / `common/` class and the method that produces the beat
  (`book.intro()`, `pb.grow(1)`), so the scene agent does not invent a new visual for an existing one.
- **One visual spine per chapter**: say how the main object morphs from section to section (continuity).
- **Colour roles** listed once at the end, matching the scene guide.
- Keep it terse: fragments, not prose. It is a work document, not narration.

## Example (excerpt, order-matching film, chapter 2 "The wall", translated; model numbers)

```
[ladder] 4.00  heading «contract X · day 1, 11:09:30»; OrderBookView aggregated, asks 50.30 4100 /
       50.25 5100 / 50.20 21 300, bids 50.15 15 500 / ...; book.intro() (bars grow, best first).
[best] 10.16  at «ninety» 11.5: best-bid row flashes + label «best bid» right of «15 500».
[spread] 20.48  spread bracket «1 tick» flashes; at «ninety» 24.1 label «1 tick: 99.5 % of the time»
       (main session; facts spread_1tick = 0.995).  NB narration says 99 %.
B. MEDIAN DEPTH PROFILE   DATA data/ch02/depth_profile_levels1_5.csv (both sides pooled)
[depth] 28.45  ladder morphs: prices -> level numbers 1..5, 3+3 snapshot bars -> 5+5 median bars
       14 600 / 3900 / 2700 / 2400 / 2200 (same lots-per-unit scale), heading -> «Median: 5 levels, main session».
```

Source: the order-matching film's per-chapter storyboards (2026-10); names and numbers replaced.

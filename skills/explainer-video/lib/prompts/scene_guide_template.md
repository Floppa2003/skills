# Scene guide: rules for every scene (chapter) agent

> TEMPLATE. The director fills every `<...>`, deletes this note and saves the result as `PROJECT/script/scene_guide.md`.
> Each scene agent gets this file plus its scene id (and its storyboard, `prompts/storyboard_format.md`). Keep the rules short and concrete; add lessons from review rounds to section 6.

## 0. What we are making
- A ~<N>-minute explainer in the style of 3Blue1Brown and Veritasium, narrated in <language>, about <topic>.
- Audience: <audience>. Tone: calm, precise, visual. Every number on screen comes from real data.
- **The narration is final and already voiced.** Audio and timings are fixed. You animate to them; you never change the spoken text.
- <K> chapters are rendered separately and concatenated, each muxed with its own WAV. They must feel like one film: same components, same colours, same layout habits.

## 1. Inputs

| What | Where |
|---|---|
| Your chapter's text | `script/narration.md`, section `## [<scene_id>] …`. Spoken paragraphs carry `[[marks]]`; `>` lines are visual directions and DATA paths |
| Timings | `audio/timings/<scene_id>.json`: `duration`, `marks {name: t}`, `paragraphs [{start, end, text}]`, `words [{w, start, end}]` |
| Audio | `audio/scenes/<scene_id>.wav` |
| Core library (style, sync, charts, diagrams) | `<REPO>/prompts/library_api.md`; demo scenes in `<REPO>/template_project/scenes/` |
| Primitive catalogue (look here BEFORE coding a visual) | `<REPO>/primitives/CATALOG.md` (preview + import line per primitive) |
| Project components | `common/README.txt` (usable once `common/STATUS.txt` starts with `API FROZEN v1`) |
| Facts and data | `script/facts.md`, `data/<chapter>/README.txt` |
| Plan, visual language | `script/plan.md` (narration.md wins if they disagree) |

Run every command through `<REPO>/tools/oav <PROJECT> <cmd>` (each shell call is fresh: `$PY`, `$MANIM`, `$FFMPEG`
would be empty). It sources the env, cd's into the project and runs the tool. API of a primitive or vkit module:
`<REPO>/tools/oav <PROJECT> api <cat/name | vkit.sync>` (read it instead of the source).

## 2. Hard rules

### Files and timing
1. **One file per chapter**, `scenes/<scene_id>.py`, with one class `class ChNNName(SyncScene)` and `SCENE_ID = "<scene_id>"`.
   - Keep `construct` flat: it calls a few section methods (`self.part_intro()`, `self.part_chart()`, …).
   - Small local helpers are fine.
2. **Time only via marks**: `play_at`, `wait_until`, `until`, `word()`.
   - Never hard-code absolute seconds; offsets relative to marks are fine.
   - `self.word("sixteen", after="result")` gives the moment a word is spoken (match the TTS spelling).
   - `run_time=self.until("next")` makes a continuous motion end at a mark.
   - Call `until()` only AFTER `wait_until(...)`, never inside `play_at(...)`'s kwargs.

### Chapter structure
3. **Chapter card** (optional: the director decides per film by its length; cards need `lead` >= 3.0 s and add ~3 s
   per chapter): the first line of `construct` is `self.chapter(n, title, subtitle)` <or, without cards,
   `self.chapter(n, title, card=False)`: the title fades in as the heading, `lead` 0.7 s>. Use exactly these:
   <1. `self.chapter(1, "…", "…")` …>
   - Cold open `<ch00_…>` has no card: its first word is at t = 0.
4. **One heading line per screen.** The chapter title is the heading until a slide heading replaces it in the same slot:
   `self.headline("…")` (crossfade). `self.headline(None)` hides it for full-screen moments and camera moves. Never a
   second title line under it, never a corner tag.
5. **End**: the last line of `construct` is `self.end()`. It fades everything out during the 1-second silent tail, so the last frame is empty. Video duration must equal audio duration.

### Layout and look
6. **Layout.** The frame is 14.22 × 8 units.
   - Keep everything ≥ 0.5 from the edges.
   - Heading: `self.headline(text)` (top centre). Content stays between y = −3.5 and y ≈ 2.3 when a heading is shown:
     the layout QA flags anything closer than 0.6 under it (`HEAD_GAP`).
   - No text smaller than `FS.tiny` (22 px).
   - No clipping, no overlaps, no text over busy graphics.
   - **No line, curve, circle, arrow or edge crosses any text**, not even behind a `halo()` / `plate()`: move the label
     or the line. The QA table's `[layout]` column must be 0.
7. **Colours.** Only `C.*`, used with these meanings (never reuse a colour for something else):
   <- ours / the hero: `C.sky`>
   <- baseline / others: `C.grey`>
   <- failure / cost: `C.loss` (orange); success / gain: `C.gain` (sky). NEVER red vs green: the user is red-green colour-blind>
   <- attention / "the thing that moves now": `C.yellow`>
   <- special status / winner: `C.gold` (+ `crown()`)>
   <- hidden / virtual: `C.purple`, dashed>
8. **Text and numbers.**
   - Text only via `T`, `M`, `TT`; numbers only via `fmt`, `pct`, `usd`, `kusd`, `dur`.
   - On screen: <language>. Terms in their written form: <LLM, pass@k, …>, never the TTS spelling.
   - <Time zone / date format / units conventions.>
9. **Text economy.**
   - On-screen text is short labels, keywords and numbers (≤ ~8 words per label), never narration sentences.
   - One heading per section at most.
   - Big numbers may count up (`counter`) when the narrator says them.

### Motion and continuity
10. **Every `[[mark]]` produces a visible change.**
    - The main visual of a new idea is readable within ~0.5 s of its mark.
    - Something meaningful moves at least every ~6–8 s. No frozen screens.
11. **Continuity.**
    - Transform existing objects into the next idea rather than FadeOut + FadeIn.
    - Headings change by `self.headline("new")` (in place, no letter morph).
    - Remove what is no longer referenced. At most ~3 information groups on screen.
    - run_time 0.6–1.5 s, smooth easing.
12. **Fill the frame.**
    - Hero chart or diagram ~10–11 units wide; cards 3.5–5 units.
    - Key numbers at `FS.title`/`FS.huge`; labels ≥ `FS.label`.
13. **Accuracy.**
    - Numbers on screen must match the narration and the data files.
    - If a direction and the data disagree, show the data and report it.
    - If the narration is wrong, report it (you can't change it).
14. **Camera.** `self.camera.frame` can be animated, but use moves sparingly. Hide the heading during a move (`self.headline(None)`) and restore the frame (`self.camera.frame.animate.move_to(ORIGIN).set(width=FW)`) before it returns.

### Process
15. **Do not edit `<REPO>/vkit/`, `<REPO>/primitives/` or `common/`**; other agents depend on them.
    - If a feature is missing, write a small local helper in your scene file and list it in the report.
    - If a library has a bug, work around it locally and report it.
16. **Render dirs.** Always render with your own `--media_dir <PROJECT>/media/<scene_id>`. Other agents render in parallel.
17. **Shell safety.**
    - Never use `rm` with a variable path (`rm -f $D/*`). You don't need deletions: tools overwrite (`-y`); use a new literal directory for each frame strip.
    - The shell is zsh: `$LIST` is not word-split (write the ids literally), quote globs. No bare `ffmpeg` (use `$O <PROJECT> ffmpeg`), no `drawtext` filter.
    - Never print or copy API keys.
18. Keep `scenes/STATUS_<scene_id>.txt` updated: done %, stages, remaining time.

## 3. Render and QA loop (mandatory, at least 3 full iterations)

```bash
O=<REPO>/tools/oav
$O <PROJECT> qa <scene_id>          # BLOCKS until done; one table: lint, [sync] late, [layout], pops, video - audio
#  -> renders/qa/<scene_id>/contact.png + native-size PNG per mark (1.2 s after it); log: renders/qa/<id>/log.txt
$O <PROJECT> frames <scene_id> --settled          # native-size frame when each step has finished (next mark - 0.1 s)
$O <PROJECT> cvd renders/qa/<scene_id>/contact.png   # what a red-green colour-blind viewer sees
```
Never run it in the background and wait with `pgrep` / `sleep` loops: it returns when the render is done.

**What to look at:**
- `contact.png` AND the native-size per-mark PNGs (Read tool), and the `--settled` ones.
- Check: clipping, overlaps, ghosts, text size and alignment, colour meanings, clutter, empty or frozen screens.
- Check: does the frame show what the narrator says at that moment?

**Motion:** for transitions and complex animations, dense strips for popping or jumps:

```bash
$O <PROJECT> frames <scene_id> --strip            # 6 frames per mark (-0.2 ... +1.3 s), one row per mark -> strips/
$O <PROJECT> at <scene_id> <mp4> morph_01 --span <t0> <t1> 10    # every 0.1 s in a window -> morph_01/sheet.png
```

**Sync:** every `[sync] … late` warning must be fixed (shorten run_times or merge plays). For partial checks, `-n a,b` renders only animations a..b and `-s` saves the last frame.

**Final:**
- Render once at `-qh` (1080p60) and copy it to `renders/final/<scene_id>.mp4`.
- Preview with audio:
  ```bash
  $O <PROJECT> ffmpeg -y -i renders/final/<id>.mp4 -i audio/scenes/<id>.wav -c:v copy -c:a aac -shortest renders/preview/<id>.mp4
  ```
- `$O <PROJECT> frames <scene_id> renders/final/<id>.mp4` and look at it.

## 4. Report (≤ 40 lines)
- Scene file and class.
- Paths: final mp4, preview, contact sheet.
- `-qh` render time.
- Deviations from the `>` directions, and why.
- Data or narration discrepancies.
- Local helpers worth moving into `common/`.
- Known issues.

## 5. Look and feel
- **3Blue1Brown:**
  - dark calm background, generous margins;
  - smooth easing, objects morph into the next idea;
  - colour carries meaning, formulas in TeX;
  - one idea at a time; numbers count up at key moments.
- **Veritasium:**
  - concrete real examples (real runs, real logs, real timestamps);
  - the question comes before the answer;
  - reveal step by step, exactly in sync with the narrator.
- **Real-data moments are the heart of the video:** <list the hero moments per chapter>.

## 6. Lessons from review rounds (the director appends here; apply everywhere)
1. Fill the frame (see 12).
2. Appear on the mark (see 10).
3. Separate label lanes for adjacent blocks; de-overlap end-of-line labels; check the native-size PNGs.
4. No half-faded leftovers under new text: finish the FadeOut first, or Transform.
5. `self.play(a, b, run_time=X)` overrides the run_time of EVERY animation in the call; mix durations via separate plays, `Succession` or `LaggedStart`.
6. `self.remove(*group)`, not `self.remove(group)`, after plays. Panels faded in with content: `z_index=-1`.
7. Label only the elements that matter; long rows of numbers are unreadable.
8. Never `Transform` between two different texts (letters morph into garbage): cross-fade (`primitives.story.fades.crossfade_text`, or `story/retitle` for headings). When a readout changes format, re-lay the whole line at once: no text over text even for a few frames.
9. Text reaches full opacity within 0.5 s of its mark; a number never appears bare (its panel and label come with it); a heading alone is not a frame (the section's first object arrives within ~0.5 s).
10. Never show an empty box waiting for content for more than ~1 s; never leave the frame mostly empty for more than ~2 s during a cross-fade.
11. Hero size: the object the voice talks about takes >= 60 % of the frame width or height. Text-only slides and icon diagrams: centre the composition, fill ~60-70 % of the frame height.
12. Lists / tables that fill with the voice: lay out the whole skeleton dimmed (~0.3) first, light each row as the voice reaches it. Highlights live only while the voice talks about their object.
13. Several lines on one chart differ by more than shade (width, dash, brightness); each label in its line's colour at the line end. The viewer is red-green colour-blind: gold ~ orange and blue ~ purple also look alike (`tools/cvd_sheet.py`).
14. Real-data moments carry a small "real data" pill (or the date / run); every invented or stylised picture says "scheme".
15. Continuous updaters are time-based (dt), so `wait` / `wait_until` render motion, not frozen frames. Always render with `--disable_caching`.
16. After a hero chart finishes drawing, hold it >= 2 s before any transition. Never FadeOut a group that holds members not shown yet (one-frame pop: `tools/flash_check.py`).
17. <the director appends new lessons here>

# Writing the plan and the narration

## 1. Story: the Veritasium formula

The rule: **create curiosity before you satisfy it.** Do not open with everything you know. Open with what the viewer *thinks* they know, then show the gap.

The formula and its parts are adapted from [andal1bttu/veritasium-tutorial](https://github.com/andal1bttu/veritasium-tutorial) (MIT); install it as a skill if you want the full worksheets.

The formula itself is V = (M + (Q → E)) × (A + B):

| | Planning question | Example (benchmark video) |
|---|---|---|
| **M**, misconception | What does the viewer wrongly assume? | "A higher leaderboard score means a better model." |
| **Q**, question | What one question exposes the gap? | "If two models both score 87 %, why does one fail in production?" |
| **E**, explanation (delayed) | What resolves it, both conceptually and concretely? | Retries, contamination and task mix move the score more than skill. |
| **A**, A-plot | The main thread that moves forward | One real task followed from prompt to grade |
| **B**, B-plots | Examples, comparisons and failures that break fatigue | Same model, seeds fixed vs not; a leaked test |
| **V**, value | What can the viewer explain or do at the end? | Read a leaderboard critically; know three questions to ask |

**Structure**
1. **Hook (≤ 15 s):** a surprising real result or contradiction, plus the misconception.
2. **Question (≤ 15 s):** one clear central question.
3. **Promise:** show the outcome without explaining it.
4. **Chapters:** A-plot steps alternate with B-plot interruptions.
5. **Nested questions:** one primary question plus a few secondary ones. Open each one only after the previous one is closed.
6. **Finale:** return to the opening misconception and state the transferable principle in one sentence the viewer will remember.

**Honesty rule.** The misconception must be real, common and consequential. Never withhold a simple answer just to pad the runtime; delay the answer only while the material in between adds evidence.

**Plan document** (`script/plan.md`):
- the audience and what the viewer knows before and after;
- the M/Q/E/A/B/V table and the nested questions;
- the chapter table: id, title, minutes, number of marks, essence, **visual hero**, data;
- the visual language: what each colour means, how the main objects look (e.g. "a run = a horizontal bar, length ∝ tokens; failures are red slices").

## 2. Narration file format (`script/narration.md`)

```markdown
## [ch01_score] How a score is born

> Visual: formula box; "attempted" turns red with a callout. DATA: data/ch01/scores.csv
[[formula]]A benchmark score is simple: tasks passed, divided by tasks attempted. [[denominator]]The trouble lives in the denominator.

[[board]]Some things make the number honest. [[good]]Fixed seeds and hidden tests.[[pause:0.8]]
```

**Sections and lines**
- `## [scene_id] Title`:
  - one section per chapter;
  - the scene id is used for file names (`scenes/<id>.py`, audio, renders);
  - the Title becomes the chapter name in the MP4.
- Paragraphs are separated by a blank line.
- Each paragraph is one TTS request (one breath of thought, 1–4 sentences).
- Lines starting with `>` or `<!--` are not spoken. Use `>` for the storyboard: what is on screen and the data file. Scene agents work from them.

**Marks**
- `[[mark]]` = the instant the picture must react: the start time of the next character.
- Place a mark **right before the word** the visual is about.
- Put one at the start of every paragraph that introduces a new visual.
- Rhythm: one mark every ~5–10 s. A 3-minute chapter has ~15–25 marks.
- Mark names are short snake_case and unique within a scene.

**Pauses**
- `[[pause:0.8]]` = silence after the paragraph (default `pause` in `config.toml`).
- Use pauses after a punchline, before a reveal and where an animation needs room.

## 3. Writing for the ear

- **Sentence length.** Short sentences, one claim each. Spoken, not written: "So who pays?" beats "The question of payment arises."
- **Concrete first, then general.** First a real example with real numbers, then the rule.
- **Speak numbers the way people say them.** Round them unless the precision is the point: "about nine in ten", not "89.7 percent".
- **Inflected languages.** Write numbers with case endings out in words.
- **Signpost.** "Here is the trick." "Now watch the second bar." The viewer's eyes follow the voice.
- **Pace.**
  - ~14–15 characters/s ≈ 150 words/min for a calm explainer voice.
  - A 42-minute video is ~35k characters.
  - Chapters of 2–5 min; a cold open of 1–2 min with no chapter card.
- **Terms.** Write terms in their written form (LLM, pass@k, SWE-bench). Add their spoken form to `config.toml [tts] say` only if the TTS misreads them. Subtitles and the screen always use the written form.
- **The finale.** Callback to the opening image, then the principle in one sentence, then stop. No "thanks for watching" filler.

## 4. Fact sheet (`script/facts.md`)

One line per number that appears in the narration or on screen:
- the value as spoken;
- the exact value;
- the source (file + column/query, or URL + date);
- which chapter and mark it belongs to.

Scene agents read numbers from the data files listed in the `>` lines and cross-check them with facts.md. Any mismatch is reported to the director, never silently "fixed" on screen.

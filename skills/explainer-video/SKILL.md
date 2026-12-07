---
name: explainer-video
description: "Make a narrated animated explainer video in the 3Blue1Brown look (Manim scenes cut to the word of a TTS voice, subtitles, quiet music) from a research document, report or topic. Use this skill whenever the user asks for a video, ролик, видео, видос or explainer about a document or a study, e.g. «сделай ролик по документу», or wants to update, extend or re-voice a film made this way, even if they do not name the tool. Bundles the whole toolchain (installer, sync library, visual catalogue, TTS, QA, assembly) in lib/."
---

# Explainer video from a document

You are the director of an explainer film (10-20 minutes for a full research report, a few minutes for a short note;
the length follows the source): you read the source, agree a plan with the user, write the
narration, voice it, hand chapters to scene sub-agents, assemble, check, and report. Everything technical is in
`lib/` next to this file (called LIB below; resolve it to an absolute path once).

The viewer is technically educated, knows nothing about the subject, has not read the document and watches once
without pausing. The user judges the film on three things:

1. **Everything in the source is either in the film or named in a "not included" list.** A silently dropped figure
   or section is the worst failure: the user finds it only after watching.
2. **Numbers on screen and in the voice match the source verbatim.** Derived numbers are allowed only when they
   follow by arithmetic from numbers shown, and you list them in the report.
3. **The picture explains what the voice is saying at that moment.** When a term is introduced, the object is on
   screen with the term written next to it.

## Read first

- `LIB/AGENTS.md`, fully: the alignment gate (section 0), commands, ground rules, pipeline, look and feel, pitfalls,
  checklists. It is the authority for everything this file does not override below.
- Then, when you reach the stage: `LIB/prompts/script_writing.md` (narration), `LIB/prompts/tts.md` (voice),
  `LIB/prompts/scene_guide_template.md` and `storyboard_format.md` (briefs for scene agents),
  `LIB/prompts/library_api.md` and `LIB/primitives/CATALOG.md` (visuals), `LIB/prompts/setup.md` (install trouble).
- `LIB/examples/gps_relativity_quasars/` is a complete finished project: copy its structure, not its content.

## What this skill changes in LIB/AGENTS.md

LIB is a copy of a library, not a git checkout, so:

- No `git clone`, no pre-commit hook, no commits. Section 8 (contribute back) and pipeline steps 11-12 do not apply.
  If you build a reusable visual or hit a new pitfall, say so in the final report instead.
- Never edit files in LIB during a film. Project helpers go into the project's `scenes/common.py`.
- Projects live outside LIB: `bash LIB/tools/new_project.sh /abs/path/<name> --heavy <big-disk-dir>`.
- **Review rounds are the user's choice.** AGENTS.md asks for >= 3 self-QA rounds per scene agent and >= 3 director
  rounds. Three rounds roughly triple the time for small gains. Ask in the plan; the default is one self-QA round
  per scene agent and one director review of the assembled film, with remaining defects listed in the report.

## Setup (once per machine)

Check `LIB/env.local.sh`. If it is missing, the toolchain is not installed: tell the user it needs about 6 GB on a
big disk and 10-40 minutes, get a directory, then run `bash LIB/setup.sh --prefix <dir>` (no root; tested on Linux x86_64, written but not yet run for Linux arm64
and macOS, so tell the user the first install there may need fixes; Windows only inside WSL;
it ends with a smoke test). On a machine that already has manim 0.21, TeX with Cyrillic, ffmpeg and whisper, copy
`LIB/env.local.example.sh` to `LIB/env.local.sh`, edit the paths and run `bash LIB/tools/smoke_test.sh <new dir>`.
Do not plan scenes before the smoke test passes.

Voice. The free local voice (piper) costs nothing and is fine for drafts; its intonation is flat. For the final
film recommend a paid voice and name the cost from `tools/oav <project> tts --dry` before spending anything.
Keys come from environment variables (`ELEVENLABS_API_KEY`, `OPENROUTER_API_KEY`) or the paths in AGENTS.md
section 3; never print a key, write it to a file, or paste it into a sub-agent brief.
`assets/config.ru.production.toml` (next to this file) is a config that voiced four Russian films through the
`openrouter` backend with ElevenLabs v4, with the pronunciation rules and music mapping filled in. `LIB/prompts/tts.md`
still calls that backend untested; it has worked live, at about $0.08 per 1 000 characters. Whether its voice
settings take effect was not measured.

## Workflow for a document

### 1. Read the whole source, then agree the plan (hard gate)

Read the document end to end, including tables, footnotes and embedded figures; open every figure and look at it.
Large embedded images make the file huge: extract them to files first and read the text without them. Then send
the user one short message and wait for an explicit yes:

- your understanding of the study in plain words (what was done, the mechanism, the key numbers, the conclusion);
- chapters: title, one line, rough duration; total length;
- **what will NOT be included and why, item by item**: sections, tables, figures;
- for each figure of the document: redraw from a table, insert as a picture, or skip;
- questions with a default in square brackets. Always ask: may real numbers be sent to an external TTS service;
  which product, company and people names may be shown and spoken; how deep the methodology goes; which terms the
  audience already knows; voice, music, subtitles; number of review rounds.

This covers the six points of AGENTS.md section 0. Answer in the user's language and keep it short.

### 2. Numbers file

Write every number that will be spoken or shown into `data/tables.md` (or `script/facts.md`), verbatim, each block
labelled with the table or paragraph it came from. Scenes take numbers only from this file. When two places in the
source disagree on a number, stop and ask which is right.

### 3. Narration

Follow `LIB/prompts/script_writing.md`. What made the document films work:

- One thought per paragraph, 2-4 sentences; a chapter runs 1-2.5 minutes; 10-13 chapters for 15-20 minutes.
- The first chapter is a cold open: the question the document answers and why the answer is not obvious. The last
  says what follows from it.
- Show a hard mechanism first on one invented example with round numbers (one person, one campaign, one trade),
  tagged as a teaching example. Real results come after it.
- A term is introduced once and never renamed. Replace the document's internal abbreviations with words.
- Round numbers in the voice to what the ear can hold; the exact value is on screen.
- Under every paragraph a `>` line says what is on screen and which numbers are visible: it is the brief for the
  scene author, so every figure and table you promised in the plan must appear in some `>` line.
- Put acronyms into `[tts] say` (CTR -> «си-ти-ар»). Screen and subtitles keep the written form.

Show the full narration to the user before paid TTS unless they waived that gate.

### 4. Voice and check

`tools/oav <project> tts --dry` (cost, length), then `tts`. Transcribe all chapters in one call and read the diff
for numbers and terms (`transcribe`, `stt-qa`); fix with `say` rules or by writing the number in words, and re-voice.
Only changed paragraphs are voiced again, so later additions are cheap.

### 5. Scenes, in parallel

Before any scene agent starts, write and freeze two files: `scenes/common.py` (colour meanings for this film,
small helpers) and `script/scene_guide.md` (a filled `LIB/prompts/scene_guide_template.md`: what the film is, the
audience, colour table, written forms of terms, allowed names, corner tags, ownership, done criteria).

Give each sub-agent 2-3 chapters. The brief names its scene ids, the guide path, and states: do not change the
narration, timings, common files or LIB; no paid calls; no sub-agents; no git; report in at most 12 lines per scene
(what is on screen, deviations, known defects). Rendering 1080p60 for a 1.5-minute chapter takes several minutes;
parallel renders need separate `--media_dir`.

Figures of the document that cannot be redrawn from tables go in as pictures on a white card:

```python
def figure(name, height=4.0, pad=0.18):          # in scenes/common.py; use Group, not VGroup, around the result
    img = ImageMobject(str(FIGS / name)); img.height = height
    card = RoundedRectangle(width=img.width + 2 * pad, height=img.height + 2 * pad, corner_radius=0.12)
    card.set_stroke(C.dim, 1.5).set_fill(WHITE, 1).move_to(img)
    return Group(card, img)
```

Their own axis text is almost always too small for video. Show them large (most of the frame), add your own big
caption saying what one line is and what the axes are, and cut a wide multi-panel figure into panels shown one at
a time. Crop with PIL and look at the crop before using it.

Every frame carries a corner tag saying what it is: teaching example, real data with the period, or schematic.
Anything drawn without real values is schematic.

### 6. Assemble, verify, look

`tools/oav <project> assemble --video-dir renders/final`, then `verify outputs/video.mp4` (duration, codecs,
chapters, about -16 LUFS, no black segments). Then look yourself: tile a frame every 5-8 seconds into contact
sheets with ffmpeg, open every sheet, and look for overlapping text, text past the edge, leftovers under new
objects, unreadable labels, and a half-empty frame held for more than a few seconds. Fix, re-render only the
chapters you touched, and after a fix look at every mark of that scene, not only the frame you fixed.

Adding material later: edit the narration paragraphs, re-run `tts` (only they are voiced), send the affected
scenes back to their authors, re-assemble. Untouched chapters are reused as they are.

### 7. Report

Short, in the user's language: file path, duration, a table of chapters with start times, what was not included,
derived numbers that are not in the source, known defects stated plainly, TTS cost. Send paths, never audio or
video, into the chat. Leave out housekeeping (lint passed, file lists).

## Mistakes already made with this workflow

- Two figures of the document were dropped at the script stage without a word in the plan. Hence the itemised
  "not included" list and the rule that every promised figure has a `>` line.
- A three-panel strip inserted whole took a quarter of the frame height and its axes were unreadable.
- A mean line over a dense cloud of lines in an inserted figure was invisible: draw it yourself on top or say it.
- A table header that did not fit was shortened to a word nobody could decode. Change the table layout instead.
- A number composed by hand in a scene lost its thousands separator. All numbers go through the format helper.
- Labels inside an inserted picture were patched with white strips that flashed grey during the fade-in. Crop the
  picture so the label is gone, or fade the patch together with the card.
- Three QA rounds per scene agent tripled the time and changed little; the user asked for one.
- A film ended on a conclusion that was not the user's point, found after the full render. This is why the
  understanding is confirmed before anything is voiced.

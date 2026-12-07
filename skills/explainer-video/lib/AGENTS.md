# AGENTS.md: rules for any agent making a video in this repo

You make 3Blue1Brown / Veritasium-style explainer videos: Manim scenes cut to the word of a TTS narration.
Read this file fully before doing anything. Long reference material lives in `prompts/`.

## 0. Align with the user BEFORE any heavy work (hard gate, outranks everything below)

Heavy work = spawning scene agents, rendering, paid TTS / music. Before ANY of it, and not in parallel with it,
the director (the main agent) agrees with the user on all six points and gets an explicit "yes":

1. **Plan**: the story arc and the chapter list, a few lines each.
2. **Audience**: who watches it.
3. **Explain boundary**: ask explicitly which concepts / terms must be explained and which the audience already knows.
4. **Context**: ask explicitly which background to give and which to leave out.
5. **Length**: the approximate duration, agreed BEFORE the detailed script, voice or render. Not to the second,
   but by order: 1 min, 5 min, half an hour, an hour or more are different films. Think yourself how long the film
   really needs to be for this content, this context and this audience (what must be explained from scratch costs
   minutes), propose a figure with the reason, and get the user's agreement. If the script later comes out more
   than ~30 % away from the agreed length (a production voice reads slower than the free one), say so and
   re-agree: cut, or accept the new length.
6. **Your understanding of the subject**: understand the research deeply (what was done, why, the mechanism, the key
   numbers and what they mean, the conclusion). Write it to the user in plain words. Anything you are not 100 % sure
   about is a question to the user, not a guess. No heavy work until the user confirms the understanding is right.

Why: a wrong understanding found after rendering costs a full re-voice and re-render. Real case (a market
film, 2026-11): the first cut ended on a conclusion that was not the user's point at all. It was caught only after
the full render. Same for length: without an agreed figure the result can be far from what the user expected.

## 1. Quick start

```bash
git clone <repo-url> explainer-video && cd explainer-video
bash setup.sh --prefix /big/disk/oav      # fresh Linux, no root: envs, TeX, whisper, piper TTS, env.local.sh, git hook, smoke test
#   (a machine with ready envs: copy env.local.example.sh to env.local.sh and edit the paths instead)
git config core.hooksPath tools/hooks      # pre-commit hook: secrets, mass deletions, real names (setup.sh does it)
bash tools/new_project.sh my_video [--heavy DIR]   # projects/my_video/ from template_project/; heavy dirs -> DIR or $OAV_HEAVY/my_video/
```

**Every command goes through `tools/oav <project> <cmd>`** (a dir, or a name under `projects/`): each agent shell call
is a fresh shell, so `$PY` / `$MANIM` / `$FFMPEG` from an earlier `source env.sh` are gone. `oav` sources `env.sh`,
cd's into the project and runs the tool:

```bash
tools/oav my_video tts --dry                    # characters + cost per backend (show the user)
tools/oav my_video tts [--estimate] [--backend B]   # narration -> audio/scenes/*.wav + audio/timings/*.json (cached)
tools/oav my_video api charts/money_ladder      # API card of a primitive / vkit module: read it, not the source
tools/oav my_video qa s1 s2 s3                  # parallel QA renders; BLOCKS; one table: lint, [sync] late, [layout], pops, v-a
tools/oav my_video frames s1 --settled          # native-size frame per mark after the step ends (--strip: dense strips)
tools/oav my_video cvd renders/qa/s1/contact.png    # what a red-green colour-blind viewer sees
tools/oav my_video build --voice free --qa      # tts -> paragraph edges -> master render -> assemble -> verify -> STT QA
tools/oav my_video sh '$FFMPEG -i ...'          # anything else with the project env (manim / py / ffmpeg ... too)
```
`build --heavy DIR` builds a snapshot of the project in DIR (one per voice or version; the project's own dirs are not
touched). Single steps: `render`, `assemble`, `verify outputs/video.mp4`, `transcribe`, `stt-qa`, `edges`, `lint`
(header of `tools/oav`).

Smoke test (no API calls, ~3 min): `bash tools/smoke_test.sh <throwaway_dir>`. Run it first on a new machine.
**Reference example**: `examples/gps_relativity_quasars/` is a complete film project (script with facts and sources,
narration with marks, storyboard, scenes on catalogue primitives, built by `tools/build.sh`).
Start by reading it; copy its structure, not its content.
Install details and troubleshooting: `prompts/setup.md`.

**TTS backends** (`[tts] backend` in `config.toml`, or `--backend`; one shared cache, keyed by backend + voice + settings + text; details, voices,
costs: `prompts/tts.md`):
- `free`: local piper voices + `tools/tts_align.py` (CTC forced alignment) for timings. $0, robotic but clear (en, ru).
  **Default for tests, the template, examples** and scene work before the narration is final. Needs `$TTS_PY`
  (setup.sh installs it).
- `elevenlabs`: official API with true character timestamps, library voices, voice settings, paragraph context.
  **Production.**
- `openrouter`: ElevenLabs models through OpenRouter, production fallback when there is no ElevenLabs key. Only 21
  premade voices, no voice settings, no context, no timestamps (aligned by `tts_align.py`); $0.08 / 1k chars
  (eleven-v4); UNTESTED with a live key: follow the first-use checklist in `prompts/tts.md`.

**Voice for the final render.** Recommend a high-quality provider (e.g. ElevenLabs) to the user: it strongly
affects the perceived quality of the result (with the free voice the intonation is flat). The choice is the user's;
mention it when you show the `--dry` cost and record the choice in `STATUS.md`.

**Audio facts that save builds and money.**
- Film length: quote it from `tts.py --dry` (production voice, `[tts] rate` from the table in `prompts/tts.md`),
  never from the free build, which runs 10-20 % short. This is the figure to hold against the length agreed in
  section 0.
- The TTS cache is shared and content-addressed (`$OAV_HEAVY/tts_cache`): a new build dir or a second clean build
  never re-voices and never pays again. Do not delete it to force a re-voice: `tts.py --redo <hash>`.
- The free voice runs with `noise_w = 0`: every re-voice has identical durations, so a clean rebuild cannot
  create new late cues.
- Speech-to-text once for all scenes (`tools/transcribe.py audio/scenes/*.wav --out-dir audio/qa --language <lang>`,
  or `build.sh --qa`), never one process per scene. In `qa.py` read the real mismatches and listen to every
  "numbers, check by ear" entry.

## 2. Where things are

| Path | What |
|---|---|
| `AGENTS.md` | this file: gate, pipeline, look and feel, pitfalls, checklists, contribute back |
| `vkit/` | core library: `style` (palette `C`, sizes `FS`, text, numbers, cards, icons), `sync` (`SyncScene`), `charts`, `diagrams`, `tex`, `config` (paths, keys), fonts, icons. Cheat-sheet: `prompts/library_api.md` |
| `primitives/` | catalogue of reusable visuals from past films, by category: `core/` (`look.py`: shared helpers every primitive may import: dashes, halo / plate / `HNum`, text blocks, baselines, `intro_step`, `dim_to`), `charts/`, `market/`, `diagrams/`, `chat/`, `ml/`, `story/`, `_incubator/`. **`primitives/CATALOG.md`**: preview + import line per entry. Conventions: `primitives/README.md`; open problems: `primitives/KNOWN_ISSUES.md` |
| `tools/` | `oav` (entry point), `build.sh` (full build), `api.py` (API card), `tts.py` (3 backends) + `tts_align.py`, whisper QA (`transcribe.py`, `qa.py`), `audio_edges.py`, music, `qa_scene.sh` (parallel QA + summary table), `frames_at_marks.py` (per mark / `--settled` / `--strip`), `frames_at.sh` (times or `--span`), `lint_scene.py`, `cvd_sheet.py`, `flash_check.py`, master render, assembly, verify, catalogue build, new project, git hook |
| `prompts/` | `director.md` (paste-in prompt), `scene_guide_template.md` (brief for scene agents), `storyboard_format.md` (per-mark storyboard for a scene agent), `script_writing.md` (story + narration format), `library_api.md` (vkit cheat-sheet), `tts.md` (backends, voices, costs, TTS QA), `setup.md` (install, troubleshooting) |
| `assets/music/` | 4 shared music beds + their prompts |
| `template_project/` | 3-chapter demo: the starting point of every project |
| `projects/<name>/` | your video (gitignored: real data stays local); heavy dirs are symlinks |
| `examples/` | finished reference projects: `gps_relativity_quasars/` (start here: copy its structure, not its content) |

**Look in the catalogue before coding a visual.** Open `primitives/CATALOG.md`, look at the previews, then
`tools/oav <p> api <cat/name>` (signatures, one-line docs, the demo's calls; `--doc` for the usage notes) instead of
reading the source. Reuse or extend (section 8) instead of rebuilding.

## 3. Ground rules

- **Colour-blind rule.** The user is red-green colour-blind. Meaning is NEVER carried by red vs green. Use blue /
  orange / white (`C.gain` = sky, `C.loss` = orange), and duplicate meaning with shape, dash, sign, position or a label.
  `tools/lint_scene.py` flags red + green in one file; `tools/cvd_sheet.py` simulates what the user sees: check it.
- **Facts are sacred.** `script/facts.md`: every spoken or shown number, its value, its source (file / query), date.
  Scene agents copy numbers from data files, never from memory. Narration vs data conflict: the data wins, the
  narration is fixed before TTS.
- **Nothing real and no explicit alpha in this repo.** No real numbers (PnL, latencies, fees, model quality,
  positions, prices), venues, instruments, cities, tickers, session dates, quotes of people, user or company names,
  machine paths; no findings or results of our research. Generic HFT mechanics (order books, queues and matching,
  PnL waterfalls, latency and routes, dependent instruments) with round illustrative numbers and neutral names
  ("exchange A / B", "a commodity future") is welcome. A film with real data lives outside the repo
  (`new_project.sh /path/outside/<name>`) or in `projects/` (gitignored); only its generalised primitives, tools and
  lessons come back (section 8). The pre-commit hook warns on venue / city names and machine paths.
- **No keys in the repo, ever.** Keys come from env (`ELEVENLABS_API_KEY`, `OPENROUTER_API_KEY`), then
  `~/.config/explainer-video/<name>_key` (chmod 600), then `PROJECT/.secrets/` (gitignored). Never print a key,
  never write it into a file you create, never paste it into a subagent prompt (give the path). The pre-commit hook
  blocks ElevenLabs / OpenRouter key patterns and `.secrets/` paths: keep it enabled.
- **Heavy files off the home disk.** Renders, media, audio, caches go to `$OAV_HEAVY` (`env.local.sh`; an exported
  value wins); `new_project.sh [--heavy DIR]` links them. Never commit mp4 / wav / renders.
- **Gates with the user** (ask before acting): section 0 (all six points); the full narration before paid TTS;
  the `--dry` cost; the first finished chapter as a style sample; any paid API call beyond a few test paragraphs.
- **Status file.** For long stages keep a short `STATUS.md` (done %, stages, rough remaining time), update it.
- **Shell safety** (put these into every subagent brief):
  - No `rm` with variable paths. Tools overwrite their outputs; use a new literal dir for frame strips.
  - Fresh shell per call: `tools/oav`. Call `$FFMPEG` / `$FFPROBE` (or `oav <p> ffmpeg`), never bare `ffmpeg` (not
    on PATH); there is no `drawtext` filter: label frames with PIL (the frame tools do).
  - The agent shell is zsh: `$LIST` is not word-split (write lists literally or use arrays); quote globs
    (`--include='*.py'`).
  - The tools block until they are done (`qa` with many scenes waits itself). Never background them and wait with
    `pgrep -f <pattern>`: the pattern matches your own wait loop's command line, so it never ends.
  - Git: never `git -C <dir> <cmd> .` (`.` is the repo root, not `<dir>`: `git rm --cached -r .` once unstaged the
    whole repo). Stage explicit paths; the hook blocks commits deleting > 20 tracked files
    (`OAV_ALLOW_MASS_DELETE=1` when intended).

## 4. Pipeline

| # | Stage | Output | Who |
|---|---|---|---|
| 0 | **Alignment gate (section 0)**: plan, audience, explain boundary, context, length, understanding confirmed | user's "yes" | you + **user** |
| 1 | Research: compute every number, tidy CSV/JSON per chapter with a README of columns | `data/<chapter>/`, `script/facts.md` | you (+ research subagents) |
| 2 | Plan: misconception, central question, nested questions, chapters (one idea each, 2-5 min), 1-2 hero moments per chapter (real data), colour meanings | `script/plan.md` | you -> **user gate** |
| 3 | Narration per `prompts/script_writing.md`: `[[marks]]` + `>` visual directions | `script/narration.md` | you -> **user gate** |
| 4 | TTS (`free` until the narration is final, then `elevenlabs`): test 2-3 voices on one paragraph; `--dry`; full run; whisper QA + `audio_edges.py`; fix `[tts] say` or rephrase; rerun (only changed paragraphs re-voice) | `audio/scenes`, `audio/timings` | you |
| 5 | Project components: what your topic repeats, on top of vkit + primitives, with a demo; then freeze (`common/STATUS.txt` = `API FROZEN v1`) | `common/` | one library subagent |
| 6 | Scene agents, one per chapter, in parallel; brief = filled `prompts/scene_guide_template.md` + a storyboard (`prompts/storyboard_format.md`) for dense chapters; each runs >= 3 self-QA rounds | `scenes/<id>.py`, `renders/final/<id>.mp4` | subagents |
| 7 | Review rounds (>= 3): YOU open every contact sheet and the native-size per-mark PNGs; concrete fix lists (time, what, fix) | fix lists | you |
| 8 | Consistency pass: headings, colours, label sizes, terms, number format, cards, ending fades | | one subagent |
| 9 | Music: map chapters to beds in `assets/music` (new beds only if no mood fits; listen to each) | `config.toml [music]` | you |
| 10 | Master: `tools/oav <p> build --voice <final> --qa` (render_master -> assemble -> verify -> STT QA); look at spot frames, listen to the opening, a chapter boundary, the end | `outputs/video.mp4` + `.srt` | you |
| 11 | **Contribute back (section 8)** | commits | you |
| 12 | **Retrospective**: a separate agent reads the film-making agents' transcripts, lists what did not work (retries, workarounds, time sinks, unclear docs) and turns it into fixes of code, tools, primitives and docs | commits | one subagent -> you |

Reference cost (42 min, 13 chapters): ~35k TTS characters (+20 % re-voicing), scene agents 2-4 h each in parallel,
master render ~1 h on 32 cores, assembly 2 min.

## 5. Look and feel (3Blue1Brown visuals + Veritasium story)

- **Fill the frame**: hero chart ~10-11 units wide (frame 14.2 x 8); key numbers `FS.title`/`FS.huge`; labels >= `FS.label`; `FS.small`/`FS.tiny` only for ticks and footnotes.
- **At most ~3 groups of information** on screen; remove what the narrator no longer talks about.
- **Text economy**: labels, keywords, numbers (<= ~8 words per label), never narration sentences; one heading at most; label only what matters.
- **One heading line per screen**, top centre: the chapter title, then the slide headings swapped in place
  (`self.headline(text)`); no corner tag, never a second title line. Content keeps 0.6 below it (top <= ~2.3): the
  layout QA flags anything that sticks to the heading.
- **Margins**: nothing within 0.5 units of the edge.
- **Appear on the mark**: the main visual of a new idea readable within ~0.5 s of its `[[mark]]`; `self.word("…", after="mark")` for sub-mark beats.
- **Every mark produces a visible change; something meaningful moves every ~6-8 s.** No frozen screens, no jitter.
- **Continuity**: Transform the existing object into the next idea; headings change by `self.headline(new)`; run_time 0.6-1.5 s.
- **Clean transitions**: no half-faded leftovers under new content.
- **Camera moves are rare**; hide the heading during a move (`self.headline(None)`); always restore `self.camera.frame.animate.move_to(ORIGIN).set(width=FW)`.
- **Colour = meaning, fixed for the whole film**, written once in the scene guide; never reuse a colour for another meaning.
- **Real-data moments are the heart**: a real run, log line, timestamp; a clock + "slow motion x100" badge when time is stretched; count big numbers up as they are spoken; abstract diagrams come after a concrete example.
- **Screen and subtitles use the written form** ("LLM"), never the TTS spelling ("L L M").

## 6. Pitfalls (each cost hours)

**Audio / TTS**
1. Acronyms, units, code names, numbers get misread: `config.toml [tts] say` (regex -> spoken form, TTS only) or rephrase; find them with `transcribe.py` + `qa.py` after every TTS run. Whisper writes numbers as digits and drops / invents short words at paragraph edges: read the diff.
2. Inflected languages (Russian): numbers with case endings are safer written out in words.
3. TTS context (`previous_text`/`next_text`) is not hashed: editing one paragraph re-voices only it.
4. **Lead per chapter** (`config.toml`): with chapter cards `lead` >= 3.0 s (card intro ~2.2 s + 0.8 s outro before the first word; nine cards add ~25 s to the film); without cards `lead` 0.7 s and `self.chapter(n, title, card=False)` (the title fades in as the heading). Tail 1 s (fade-out). Video = audio duration (the qa table's v-a).
5. Music is felt, not heard: ducked to 0.07 under speech, 0.18 in pauses; prompts say "no drums, no hits, no vocals, steady low dynamics".
6. **TTS can append a stray sound at a paragraph end when `next_text` is passed.** Aligner and whisper QA do not see it. `tts.py` warns on fresh paragraphs; `tools/audio_edges.py` prints every edge: a voiced burst after silence = `tts.py <scene> --redo <hash>`.
7. **Never sync to whisper word timestamps** (pauses folded into word starts, invented text on short clips): marks come from ElevenLabs timestamps or `tools/tts_align.py`.
8. **Pick the backend once per film.** OpenRouter's ElevenLabs has premade voices only, no settings / context / timestamps: a film voiced there cannot be continued on the official API with the same voice. edge-tts fails on this network; piper (`free`) is the free backend.
9. Run whisper / torch tools through `tools/oav` (it sets `HF_HOME` / `TORCH_HOME`), else models download into `~/.cache` on the home disk.

**Sync**

10. `self.play_at("a", anim, run_time=self.until("b"))` is WRONG (`until()` is evaluated before the wait). Write `self.wait_until("a"); self.play(anim, run_time=self.until("b"))`.
11. `[sync] … late for 'x' by 0.9 s` = earlier animations overran a mark. Fix every one before the final render; a faster voice (piper) exposes fixed run_times: share the time left with `self.until()`.
12. Cached partial movies drift ~0.5 s vs the audio: master renders use `--disable_caching` and a fresh media dir (`render_master.sh` does it).
13. **After a hero chart finishes drawing, hold it >= 2 s** before any transition: put a `[[pause:..]]` in the narration so the viewer can read it.

**Manim**

14. `self.play(a, b, run_time=X)` overrides the run_time of EVERY animation in the call: mix durations with separate plays, `Succession`, `LaggedStart`. Inside a primitive step: `Succession(..., group=self)`, else pieces get re-parented.
15. `self.remove(group)` does nothing after a play re-parented its children: `self.remove(*group)`.
16. Panels faded in together with content may draw on top: `z_index=-1`; overlays added by `into()` inside `LaggedStart` / `Succession` may draw behind: `set_z_index(1)`.
17. `self.mobjects` includes the camera frame once animated: exclude it in "fade everything" lists (`clear_screen()` does).
18. Library steps must not change the screen at build time (`play_at` builds before waiting): attach pieces when the animation starts (`into`/`out` in `vkit/diagrams.py`); pieces built in `__init__` are created transparent, or `intro()` shows them all at once.
19. Build-time placement (e.g. `Scoreboard` rows): position with kwargs (`top=`), don't move the group before the rows are shown. Placement checks that raise `ValueError` (money ladder, race scale): shorten / drop the label or `untag()`, do not nudge positions.
20. **Never FadeOut a component group that still holds members not shown yet**: they pop in at full opacity for one frame, then fade. Fade only what is on screen. `tools/flash_check.py` (run by `qa_scene.sh`) detects one-frame pops.
21. Don't name an attribute `dim` on a Mobject subclass; `self.now` is a property. A `ValueTracker` is falsy (no submobjects): write `x if t is None else t`, never `t or x`.
22. **No line crosses text, ever** (axis, curve, circle, dashed ring, arrow, limb, edge): move the label or the line. A `halo()` / `plate()` does not make a crossing acceptable (the reviewer rejects it); `halo()` only hides an incidental anti-aliased edge at a glyph. Never a background stroke on text (notches the glyphs).
23. Thousands of small shapes: one VMobject per layer with cached points, not a VGroup of Squares.
24. Cyrillic in TeX needs the vkit template (import `vkit.style` before any Tex); words inside math via `\text{…}`.
25. Fonts: vkit registers bundled CMU / JetBrains Mono / Inter at import; an unregistered font silently falls back.
26. CRF: manim hard-codes x264 CRF 23 (smears thin lines): `tools/patch_manim_crf.py` once, master renders with `MANIM_CRF=14`.
27. `render_master.sh` sets PYTHONPATH itself (`repo : project : project/scenes`): project modules (`common.py`, `common/`) must live in the scene dir, the project root or the repo. Run Python from the project / heavy dir: manim writes `media/Tex` into the current dir.

**QA**

28. The contact sheet hides small overlaps and clipping: open the native-size per-mark PNGs and `frames <id> --settled` (each step finished). The qa table's `[layout]` column (text near the edge, text over text, line through text, anything sticking to the heading) must be 0.
29. **Labels are placed relative to what they describe at THEIR x position** (the bar, the point, the segment), then checked in a native-size frame, not the contact sheet.
30. **QA transitions at >= 30 fps** (`qa` renders 720p30): 15 fps hides one-frame pops. Dense strips: `frames <id> --strip` (6 frames per mark, -0.2 ... +1.3 s); a window: `at <id> <mp4> <name> --span t0 t1 10`.
31. Agents' self-reports are optimistic: look at the frames yourself before accepting a chapter.
32. **Colour pairs a deutan viewer confuses** (vkit palette, measured): gold~orange, blue~purple, gold~yellow, pink~grey, teal~grey/sky/pink. Never let them be the only difference; avoid teal in defaults; run `cvd_sheet.py` on scenes AND primitive previews.

**Process**

33. Freeze the project library API before scene agents start; scene agents never edit `vkit/`, `primitives/`, `common/` (local helpers in the scene file, listed in their report).
34. Parallel renders MUST use separate `--media_dir` (`media/<scene_id>`).
35. Scripts: never `grep -q` on a pipe under `set -o pipefail` (SIGPIPE turns a match into a failure); test install scripts with `env -i PATH=/usr/bin:/bin HOME=<fake>`.
36. Scene agents must not change narration, timings, chapter titles or colour meanings; they report discrepancies to you.
37. `build_catalog.py`: run it with `OAV_HEAVY` at your own heavy dir; it rewrites `CATALOG.md` every run: never stage it unless you are the one finalising. A failed demo prints its plain traceback (demo line, primitive line, message): no debug script needed (`--trace <demo.py> <Class>` by hand). Demo `PREVIEW` times after a step ends (a mid-fade frame looks broken); demo blocks >= ~0.9 wide so tags do not collide.

## 7. Checklists

**Before TTS**
- [ ] Section 0 gate passed: plan agreed / audience agreed / explain boundary agreed / context agreed / approximate length agreed / understanding confirmed by the user.
- [ ] Every number in the narration is in `facts.md` with a source.
- [ ] Every paragraph has >= 1 mark; marks every ~5-10 s, right before the word the picture reacts to.
- [ ] `>` directions under every paragraph name the visual and the data file.
- [ ] Acronyms are in `say`; `--dry` cost shown to the user; narration approved by the user.

**After TTS**
- [ ] `qa.py` diff read; `audio_edges.py` shows no bursts after silence at paragraph edges.

**Before accepting a chapter**
- [ ] qa table: lint 0 ERR, late 0, layout 0, pops 0, v-a within +- 0.05 s.
- [ ] Each mark's frame shows what is being said; hero charts held >= 2 s.
- [ ] No clipping, overlap, ghost or one-frame pop (`flash_check.py`); nothing < 0.5 from the edge; no text < 22 px.
- [ ] Colours match the guide and pass `cvd_sheet.py`; numbers match the data.
- [ ] Camera restored; last frame empty (`self.end()`).

**Before delivering**
- [ ] `verify.py`: duration; h264 1080p60 + AAC + subtitles; chapters; ~ -16 LUFS; no black >= 1.5 s.
- [ ] Spot frames viewed; listened to the opening, one chapter boundary, the ending.
- [ ] Voice for the final render: production voice recommended to the user; their choice recorded.
- [ ] Subtitles show written terms, not TTS spellings.
- [ ] Contribute back done (section 8); retrospective agent started (pipeline step 12).

## 8. Contribute back (required last step of every video)

Two passes: what you know you built (below), then the retrospective (pipeline step 12): a separate agent reads the
transcripts and fixes what cost time, so the next film is faster and cheaper.

**Commit**
- New or improved primitives: module + demo + preview, following `primitives/README.md`
  (`$PY tools/build_catalog.py <cat>/<name>` builds the preview and `CATALOG.md`). Half-finished but valuable code
  -> `primitives/_incubator/` with a `Source:` note.
- New tools / detectors in `tools/` (short docstring with usage).
- Pitfalls and lessons: short numbered entries in section 6 of this file (one or two lines, the fix included).
- New music beds -> `assets/music/` + their prompt in `assets/music/README.md`.
- Prompt improvements -> `prompts/`.
- The project itself only if it holds nothing real (section 3); otherwise generalise the reusable parts into
  primitives / tools and keep the film outside the repo.

**Never commit**: rendered videos, audio, media, renders, keys, `env.local.sh`, large data, project-specific
one-offs dressed up as primitives.

**How**
1. Generalise first: colours and labels become parameters (CVD-safe defaults), no project imports, docstring with
   summary, import line and `Source:`.
2. `$PY tools/build_catalog.py <cat>/<name>`; open the preview and the demo video.
3. Small logical commits (`git add <explicit paths>`), one primitive or tool per commit; the hook must pass.
4. `git pull --rebase && git push`.

**Known problems** of single primitives go to `primitives/KNOWN_ISSUES.md` (remove the line when fixed).

**TODO (library)**: candidates to move from `primitives/core/look.py` into vkit once a third film needs them:
`baseline` / `align_baselines`, `text_block`, `PassingFlash`, `halo` / `HNum`, `sym` / `approx_text`, `intro_step`,
`transient`, `dim_to`, dashes (`dashed*`, `_Dashes`). Move = vkit function + `look.py` re-export, previews unchanged.

**Improving an existing primitive without breaking older projects**: additive only (new kwargs whose defaults keep
the old behaviour, new methods); a changed look or behaviour goes behind a kwarg or becomes a new primitive with its
own demo; rebuild its preview; `grep -rn "primitives.<cat>.<name>" projects examples` and re-render one user at `-ql`.

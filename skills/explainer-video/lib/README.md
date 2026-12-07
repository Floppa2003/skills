# explainer-video

Agents make 3Blue1Brown / Veritasium-style explainer videos here: Manim scenes cut to the word of a TTS narration,
real data on screen, a catalogue of reusable visuals from past films. Extracted from a 42-minute production and
grown with every video since.

**Agents: read [`AGENTS.md`](AGENTS.md) first.** Humans: the same file is the best overview.

```bash
bash setup.sh --prefix /big/disk/oav       # fresh Linux, no root (~3 GB, 3-5 min on a fast link): manim, TeX, ffmpeg, whisper, piper, smoke test
bash tools/new_project.sh my_video         # projects/my_video from template_project
tools/oav my_video build --voice free      # one entry point for every tool (AGENTS.md section 1); full build here
tools/oav my_video api charts/money_ladder # API card of a primitive
```

| | |
|---|---|
| `vkit/` | core library (style, sync, charts, diagrams) |
| `primitives/` | catalogue of reusable visuals (core, charts, market, diagrams, chat, ml, story): [`CATALOG.md`](primitives/CATALOG.md), rules in [`README.md`](primitives/README.md), [`KNOWN_ISSUES.md`](primitives/KNOWN_ISSUES.md) |
| `tools/` | TTS (3 backends) + forced alignment, QA, render, assembly, verification, catalogue |
| `prompts/` | director prompt, scene-agent guide, storyboard format, script writing, library cheat-sheet, TTS, setup |
| `assets/music/` | shared music beds |
| `template_project/`, `projects/`, `examples/` | starting point, your videos (gitignored), finished reference projects |

TTS backends ([`prompts/tts.md`](prompts/tts.md)): `free` (local piper + forced alignment, $0, the default for tests,
the template and examples), `elevenlabs` (official API, production), `openrouter` (ElevenLabs via OpenRouter: premade
voices only, no voice settings / context / timestamps; production fallback, not yet tested with a live key).
Install details and troubleshooting: [`prompts/setup.md`](prompts/setup.md).

For the final render we recommend a production voice (e.g. ElevenLabs): the free voice's intonation is flat. The choice is yours.

Nothing real and no explicit alpha goes into the repo (no real numbers, venues, instruments, paths, research
findings); generic HFT mechanics with illustrative numbers and neutral names ("exchange A / B") is welcome. A film with
real data stays outside the repo or in the gitignored `projects/`. Reference example: `examples/gps_relativity_quasars/`.

Keys never go into the repo (env vars or `~/.config/explainer-video/`); a pre-commit hook enforces it
(`git config core.hooksPath tools/hooks`). Rendered videos and audio are never committed.

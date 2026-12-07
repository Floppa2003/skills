# Environment setup and troubleshooting

Two paths. Both end with `tools/smoke_test.sh` passing: that is the definition of "the machine is ready".

## A. Fresh machine (no root): one command

Tested on Linux x86_64. Linux arm64 and macOS on Apple Silicon (macOS 14+ for the free voice) take the same
command with their own downloads but have NOT been run yet: expect to fix small things on the first install and
report them. Intel Macs get no whisper QA and no free voice (the pinned onnxruntime / torch have no wheels there):
use a paid voice. Windows: run everything inside WSL. If TeX on macOS lacks `dvisvgm`, install MacTeX and use path B.

```bash
bash setup.sh --prefix /big/disk/oav          # [--hf-home DIR] [--no-whisper] [--no-free-tts] [--no-smoke]
```

Needs only `curl tar bzip2 xz perl` on the system (checked first). `--prefix` is required: a big disk, not the home
dir (renders are tens of GB per film). Rerunning the same command after a failure continues where it stopped
(finished steps take seconds); every step prints `== [time +min] step`; a failure prints the line and stops.

| What | Where (under `--prefix`) | Size |
|---|---|---|
| micromamba + its package cache | `bin/micromamba`, `micromamba/` | 0.4 GB (cache can be deleted) |
| manim env: python 3.12, manim 0.21.0 (+ CRF patch), cairo, pango, ffmpeg 9 with libx264, numpy, pandas, scipy, matplotlib, pyarrow (pinned) | `envs/manim` | 1.6 GB |
| TinyTeX (daily bundle) + Latin / Cyrillic packages (T2A, cm-super, mathtext, babel-russian, dvisvgm ...) | `tinytex/` | 0.3 GB |
| whisper venv: faster-whisper 1.2.1, ctranslate2, av 18 (pinned) | `envs/whisper` | 0.4 GB |
| free TTS venv (`$TTS_PY`): piper-tts 1.8.0, onnxruntime, CPU torch 2.15 + torchaudio 2.11 (pinned; `--no-free-tts` skips) | `envs/tts` | 1.2 GB |
| piper voice en_US-ryan-high, MMS_FA aligner model (`PIPER_VOICES`, `TORCH_HOME`) | `cache/{piper,torch}` | 0.1 + 1.2 GB |
| pip cache (deletable), Hugging Face cache (whisper models) | `cache/{pip,hf}` | 0.6 GB + models |
| projects' heavy dirs (`$OAV_HEAVY`), smoke test project | `heavy/` | grows |

Also: `envs/manim/.../zz_oav_paths.pth` (manim finds latex / ffmpeg without `env.sh`), `<repo>/env.local.sh`
(machine paths, gitignored), `git config core.hooksPath tools/hooks` (secret-blocking pre-commit hook).
Outside the prefix only small caches land in `$HOME`: `~/.cache/conda` (~3 MB, micromamba repodata), `~/.cache/dvisvgm`,
`~/.conda/environments.txt`, `~/.mamba/pkgs/urls.txt`, `~/.cache/Microsoft/DeveloperTools` (onnxruntime id file).

**Budget.** ~3 GB download, ~6 GB on disk (~3 GB with `--no-free-tts`). Measured on a fast link, 11.11: 10 min total
(manim env 1 min, TeX 0.5 min, whisper 0.5 min, free TTS venv 0.6 min + self-test with downloads 1 min, smoke test
6 min on a loaded box: 2 min with `--no-free-tts`); on a slow link expect 30-60 min, dominated by torch, conda, TeX
and the 1.2 GB aligner model.

**Whisper model.** Not downloaded by setup (only `tiny`, 75 MB, for a self-test). `large-v3` (~3 GB) downloads into
`HF_HOME` on the first `tools/transcribe.py` run (a few minutes). Reuse an existing cache: `--hf-home DIR`, or edit
`HF_HOME` in `env.local.sh`.

**Free TTS** (`install_free_tts`, `prompts/tts.md`): own venv made from the manim env's python (no `uv` needed), pinned
CPU wheels; the self-test voices one sentence with piper and aligns it with `tools/tts_align.py`
(`free TTS OK: 1.10 s aligned`). Writes `TTS_PY`, `PIPER_VOICES`, `TORCH_HOME` into `env.local.sh`.

## B. Machine with ready envs (manim / TeX / ffmpeg / whisper already installed)

```bash
cp env.local.example.sh env.local.sh      # point every line at the existing installs (comments say what each needs)
bash tools/smoke_test.sh /big/disk/oav/heavy/smoke_1
```
Without `TTS_PY` in `env.local.sh` the smoke test uses silent estimated timings instead of the free voice.

Requirements of the ready envs: manim 0.21 CRF-patched (`$PY tools/patch_manim_crf.py`, idempotent), `latex` + `dvisvgm`
with the Cyrillic packages above, `ffmpeg` / `ffprobe` with libx264 on `PATH`, faster-whisper 1.2.1 with av < 19.
`setup.sh` refuses to overwrite a hand-written `env.local.sh` (move it away first if you do want a fresh install).

## Smoke test (`tools/smoke_test.sh <new_dir>`, ~2-4 min, no API calls)

New project from the template -> TeX + Cyrillic still -> `tools/build.sh` (`--voice free`: piper + forced alignment
when `$TTS_PY` is set, else `estimate`: silent timings; master render, assemble with music, verify) ->
`tools/qa_scene.sh ch01_score ch02_charts` (two scenes in parallel, one summary table) -> `frames_at_marks.py --settled`.
Expect `SMOKE OK`, per scene `video X s, audio X s` within 0.01 s, 3 chapters, loudness about -16 LUFS, no black
segments, a qa table with 0 ERR / late / pops. A piper take can come out a little fast and give one
`[sync] ... late by ~0.3-0.6 s` (warning only). Listen-equivalent check: `tools/oav <dir> build --voice free --qa`
(speech-to-text diff). Then LOOK at `renders/qa/tex_check.png` (Cyrillic text and a formula, no missing glyphs),
`renders/qa/ch01_score/contact.png` and `renders/qa/final/spot_*.png`.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `!! setup.sh: ... failed at line N` | Fix the cause (usually network), rerun the same command; finished steps are skipped |
| `env.local.sh was written by hand` | Path B machine: keep it and run the smoke test, or move it away to install |
| `conda-forge ffmpeg has no libx264` | Should not happen (conda-forge ships the GPL build). Never test pipes with `grep -q` under `set -o pipefail`: SIGPIPE turns a match into a failure |
| `TypeError: open() got an unexpected keyword argument 'metadata_errors'` in transcribe.py | av >= 19 in the whisper venv: `pip install av==18.1.0` (setup.sh pins it) |
| `Unicode character ... not set up for use with LaTeX` | The TeX template is not active: import `vkit.style` before building any Tex/MathTex |
| `! LaTeX Error: File 't2aenc.def' / 'mathtext.sty' not found` | Cyrillic TeX packages missing: rerun setup.sh (tlmgr step) or `tlmgr install cyrillic t2 lh cm-super babel-russian` |
| `latex: not found` / `dvisvgm: not found` / `command not found: -ql` | Run tools through `tools/oav <project> <cmd>` (env.local.sh puts TeX / ffmpeg on PATH, sets `$MANIM`); the `.pth` hook covers manim itself |
| `tlmgr: Local TeX Live (20XX) is older than remote repository` | TeX Live year rolled over: rerun setup.sh with an empty `tinytex/` (move the old one away) |
| Text renders in a fallback font | `vkit.style` must be imported (it registers `vkit/fonts`); check `manimpango.list_fonts()` |
| `tomllib` / `config.toml` not found | `VKIT_PROJECT` must point to the project root containing `config.toml` (`tools/oav <project> ...`) |
| Video longer than audio by ~0.5 s | Cached partial movies: render with `--disable_caching` (`render_master.sh` does it) |
| Banding and smeared thin lines in the final | `tools/patch_manim_crf.py` not applied, or render without `MANIM_CRF=14` |
| `/tmp` full during renders / pip | `export TMPDIR=$OAV_HEAVY/tmp; mkdir -p $TMPDIR` in `env.local.sh` |
| `tts.py: this backend needs $TTS_PY` | Free / openrouter TTS not installed: rerun setup.sh without `--no-free-tts`, or set `TTS_PY` in `env.local.sh` |
| `AttributeError: ... forced_align` | torchaudio too new (it is deprecated upstream): `pip install torchaudio==2.11.1 --index-url https://download.pytorch.org/whl/cpu` in the TTS venv |
| Aligner (TTS step) takes minutes instead of seconds | CPU contention: `tts_align.py` uses 32 torch threads; on a box loaded by renders it slowed ~50x (160 s vs 3 s for 48 s of audio). Run TTS when renders are idle |
| HTTP 401/402 from ElevenLabs | Key or plan; the Music API may require a higher tier (`music.py` falls back to 128 kbps) |

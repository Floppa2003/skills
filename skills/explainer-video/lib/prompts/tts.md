# TTS: backends, voices, costs, QA

`tools/tts.py` turns `script/narration.md` into `audio/scenes/<scene>.wav` + `audio/timings/<scene>.json`
(marks, paragraphs, words). Backend: `[tts] backend` in `config.toml`, or `--backend` per run.

**Cache**: one content-addressed cache for ALL projects and build dirs: `$OAV_TTS_CACHE`, else `$OAV_HEAVY/tts_cache`
(else `PROJECT/audio/cache` when `OAV_HEAVY` is unset). File = `<hash>.{mp3,wav,json}`, hash = text + backend + voice
+ settings (ElevenLabs: voice, model, voice_settings; the context `previous_text`/`next_text` is not hashed). A new
build dir, a second clean build or another project with the same paragraph never re-voices and never pays twice;
switching backends never overwrites paid audio. Paragraphs found in an old per-project `audio/cache` are copied into
the shared cache on first use (the old files stay).

| backend | what | quality | timestamps | key | cost (Nov 2026) |
|---|---|---|---|---|---|
| `elevenlabs` | official API `/v1/text-to-speech/<voice>/with-timestamps` | production | ElevenLabs character alignment | `ELEVENLABS_API_KEY` / `~/.config/explainer-video/elevenlabs_key` | plan credits; list price ~$0.08 / 1k chars (v4, multilingual v2) |
| `openrouter` | ElevenLabs models via `POST https://openrouter.ai/api/v1/audio/speech` | production, but only 21 premade voices and no voice settings | none: aligned by `tools/tts_align.py` | `OPENROUTER_API_KEY` / `~/.config/explainer-video/openrouter_key` | $0.08 / 1k chars (eleven-v4, v3, multilingual-v2), $0.04 (v4-turbo, flash, turbo) |
| `free` | piper, local ONNX voices (rhasspy/piper-voices) | robotic but clear (en, ru) | none: aligned by `tools/tts_align.py` | none | $0 |

**Use**: `free` for tests, the template / repo example and scene work before the narration is final; `elevenlabs` for
the real video (voice-library voices, `voice_settings`, `previous_text`/`next_text` context, true timestamps);
`openrouter` only when there is an OpenRouter key and no ElevenLabs key.

## Runtime ($TTS_PY)
`openrouter` and `free` need a small venv (piper + CPU torch for the aligner, ~1 GB), separate from the manim env:
```bash
uv venv --python 3.12 $BIG/envs/tts
uv pip install --python $BIG/envs/tts/bin/python piper-tts
uv pip install --python $BIG/envs/tts/bin/python torch torchaudio --index-url https://download.pytorch.org/whl/cpu
# env.local.sh:
export TTS_PY=$BIG/envs/tts/bin/python
export PIPER_VOICES=$BIG/cache/piper      # optional, default $OAV_HEAVY/cache/piper (voices auto-download, 60-120 MB each)
export TORCH_HOME=$BIG/cache/torch        # optional, default $OAV_HEAVY/cache/torch (MMS_FA aligner model, 1.2 GB, first use)
```
Without `$TTS_PY` these backends stop with a one-line message; `elevenlabs`, `--dry`, `--estimate` do not need it.
`torchaudio.functional.forced_align` is used (present in torchaudio 2.11); if a future torchaudio drops it, pin `torchaudio<2.12`.

## Voices
- **elevenlabs**: `[tts] voice` = voice id from the ElevenLabs voice library, `model`, `stability`, `similarity_boost`,
  `style`, `use_speaker_boost`, `speed`. Test 2-3 voices on ONE paragraph (`tts.py <scene>` on a one-paragraph
  scratch narration), listen, pick. Russian: `eleven_v4` was good (latency film).
- **openrouter**: `[tts.openrouter] model = "elevenlabs/eleven-v4"`, `voice` = one of george sarah adam alice bella
  bill brian callum charlie chris daniel eric harry jessica laura liam lily matilda river roger will (the list is per
  model: `curl https://openrouter.ai/api/v1/models?output_modalities=speech`, field `supported_voices`). No custom /
  library voice ids, no `voice_settings`, no context. `options = {...}` is passed as `provider.options.elevenlabs`;
  OpenRouter documents that unknown keys are silently dropped and does not list what ElevenLabs accepts.
- **free**: `[tts.free] voice` = piper voice name. Checked here (whisper reads them back correctly):
  `en_US-ryan-high` (default), `en_US-lessac-medium`, `en_GB-alan-medium`; Russian `ru_RU-ruslan-medium` (best),
  `ru_RU-dmitri-medium`; `ru_RU-irina-medium` garbles words. `length_scale` > 1 slows it down. Piper is faster than
  ElevenLabs: expect `[sync] late` in scenes whose animations were timed on a slower voice.
- **Piper determinism**: `[tts.free] noise_w = 0.0` (template default) makes every re-voice the same length (3 runs of
  a 740-char Russian and a 160-char English paragraph: 22.153 s x3, 9.955 s x3; marks after a full re-voice within
  0.02 s). With piper's default 0.8 the same paragraph took 24.15-24.51 s / 10.42-10.76 s, so a clean rebuild moved
  cues by up to ~1 s. Trade-off: speech ~9 % faster and more even in rhythm; whisper reads it back as well as the
  default (word errors 17 % vs 15-19 % default, all number spelling; English 3.6 % for both); not judged by ear. Use
  `length_scale = 1.1` if it feels rushed. `noise = 0` on top gives byte-identical audio (timbre noise off), not judged
  by ear, so not the default. Both keys are part of the cache hash: changing them re-voices (free, ~1 min).

## Speech rates (chars/s of spoken text; film length and `--estimate`)
`[tts] rate` = the production voice, `[tts.free] rate` = the free voice (not hashed). `tts.py --dry` prints the FILM
LENGTH (lead + speech + pauses + tail) with the production voice from `[tts] rate`, and with the free voice (measured
from its cached audio once voiced). The director agrees the length with the user up front and re-agrees beyond ~30 %.

| voice | lang | chars/s | measured on |
|---|---|---|---|
| ElevenLabs `eleven_v4`, Russian male library voice (the reference example's `[tts] voice`) | ru | 13.75 / 13.98 | 2 films, 2.7k / 4.7k chars |
| piper `ru_RU-ruslan-medium`, `noise_w` default 0.8 | ru | 15.6-16.5 | same 2 films |
| piper `ru_RU-ruslan-medium`, `noise_w = 0` | ru | ~18 (x1.10 of default) | 1 paragraph, 3 runs |
| piper `en_US-ryan-high`, `noise_w` default | en | 17.7 | template, 599 chars |
| piper `en_US-ryan-high`, `noise_w = 0` | en | 18.6 | template, 599 chars |
| ElevenLabs English voices | en | not measured: set `rate` after the first paid paragraph | |

Cross-check: each film's length predicted from the OTHER film's ElevenLabs rate: within 2 % of the real speech time
(+2.0 %, -1.3 %). The free voice alone underestimates the production film by 10-13 % (default piper) and ~20 %
(`noise_w = 0`), so never quote the free build's length as the film length. Measure a new voice:
`sum(len(characters)) / sum(audio seconds)` over its cached `.json` + audio, or chars / seconds of one paragraph.

## Timings for backends without timestamps
`tools/tts_align.py` (runs in `$TTS_PY`, one model load per `tts.py` run): CTC forced alignment of the known text with
torchaudio's multilingual MMS_FA model (Cyrillic is transliterated). Measured against ElevenLabs character timestamps:

| test | marks: median / p90 / max abs error | words: median / p90 |
|---|---|---|
| Russian latency film, 20 paragraphs, 58 marks | 0.036 / 0.080 / 0.120 s | 0.024 / 0.075 s |
| English template, 6 paragraphs, 12 marks | 0.057 / 0.080 / 0.100 s | 0.012 / 0.046 s |

All marks within 0.15 s; CPU time ~7 s for 4 min of audio (+12 s model load). faster-whisper word timestamps were
tried first and rejected: marks median 0.37 s early (whisper folds pauses into word starts); after snapping to energy
onsets median 0.05 s but p90 0.45 s; with the text as `initial_prompt` it skipped half a paragraph and once
hallucinated a whole caption. Whisper stays the QA tool (`transcribe.py` + `qa.py`), not the aligner.

## Costs
`tts.py --dry` prints characters per scene (total and not yet cached for the chosen backend) and the cost for every
backend (`usd_per_1k` in `[tts]` / `[tts.openrouter]`). Re-voicing is ~+20 % of the narration. Show it to the user
before a paid run.

## QA after every TTS run
1. `$WHISPER_PY tools/transcribe.py audio/scenes/*.wav --out-dir audio/qa --language ru` (ONE process for all scenes:
   one 3 GB model load, VAD on, threads `min(16, nproc/2)`; never start one per scene in parallel), then `qa.py`.
   It prints per paragraph: real mismatches (read them: mispronounced acronyms, skipped words -> `[tts] say` or
   rephrase), `numbers, check by ear` (whisper writes spoken numbers as digits: listen that the number is right), and
   per scene `invented in pauses` (whisper words with no TTS word under them; ignored in the diff).
2. **Stray sounds**: `tts.py` checks every freshly voiced paragraph and prints
   `WARNING stray sound at the end of <scene> paragraph N (<hash>)` when a short burst (<= 0.3 s) follows >= 0.15 s
   of silence at a paragraph edge (ElevenLabs sometimes speaks the first sound of `next_text`). Listen to it, then
   `tts.py <scene> --redo <hash>` (paid again). `--no-context` drops `previous_text`/`next_text`: no stray sounds
   from the context, but the joins between paragraphs sound less continuous (intonation restarts). Context is not
   in the hash, so `--no-context` only affects paragraphs voiced in that run. `audio_edges.py` prints all edges.
3. Marks: `frames_at_marks.py` after the first render; `[sync] late` = animations longer than the speech.

## OpenRouter backend: UNTESTED with a live key
Implemented from the docs (https://openrouter.ai/docs/guides/overview/multimodal/tts,
https://openrouter.ai/docs/api/api-reference/tts/create-speech, https://openrouter.ai/elevenlabs/eleven-v4/llms.txt).
Verified: request body/headers with a mocked transport; a live call with an invalid key reaches the endpoint (HTTP 401).
On first real use check: (1) one short paragraph, `response_format=mp3` really returns `audio/mpeg`;
(2) the voice sounds as expected and the language is right (no `language_code` is sent; ElevenLabs auto-detects);
(3) whether `[tts.openrouter] options` (e.g. `stability`) changes anything; (4) cost on the OpenRouter activity page
matches `--dry`; (5) `qa.py` + listen to the paragraph joins (no context is sent, intonation may restart).

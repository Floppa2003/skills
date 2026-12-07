# Music beds (shared by every project)

Calm documentary underscores, one per mood, made with the paid ElevenLabs Music API (`tools/music.py`,
`music_v1`, mp3 44.1 kHz 192 kbps). `tools/assemble.py` loudness-normalises each bed, loops it with crossfades and
ducks it under the voice (gain 0.07 under speech, 0.18 in pauses). A project maps chapters to beds in
`config.toml [music.chapters]`; a bed is looked up in `PROJECT/audio/music/` first, then here.

| Bed | Length | Prompt (`config.toml [music.tracks]`; the `suffix` below was appended) |
|---|---|---|
| `curious.mp3` | 180 s | Documentary underscore for a calm, curious science explainer in the style of 3Blue1Brown: soft felt piano motifs over warm analog synth pads, light plucked arpeggios, gentle and thoughtful, 72 bpm, no drums. |
| `pulse.mp3` | 180 s | Documentary underscore for a data-driven explainer: minimal electronic pulse, soft muted synth arpeggio in sixteenth notes, warm round bass, subtle clock-like ticks, focused and analytical, 96 bpm. |
| `tension.mp3` | 180 s | Documentary underscore, suspenseful but restrained: low cello drone, soft ticking percussion, distant airy swells, slowly building curiosity and quiet tension, 80 bpm. |
| `resolve.mp3` | 120 s | Documentary finale underscore: warm hopeful felt piano with soft strings and pads, gentle resolution, reflective and satisfying, 70 bpm, no drums, ends softly. |

Suffix: " Instrumental only, no vocals, no loud hits, steady low dynamics without big climaxes, loop-friendly."

**Adding a bed** (paid: ask the user first): add `name = [seconds, "prompt"]` to the project's `[music.tracks]`, run
`$PY tools/music.py name` (writes `PROJECT/audio/music/name.mp3`), LISTEN to it whole and reject anything with drums,
hits, vocals or big crescendos. A good bed is copied here and gets a row in this table (prompt included).

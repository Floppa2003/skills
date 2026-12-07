# Reference example: «GPS, Эйнштейн и квазары»

A complete film in Russian (an intro + 8 chapters, 1080p60). The intro shows the idea (thunder: delay -> distance; GPS
does the same) and the two pillars it rests on, «где» and «когда». The hook lists why GPS «cannot work» (the axis
precesses, the day length floats, the atomic clocks drift, the satellites do not know where they are, the
continents move), each item cracking a pillar; s1 writes the ranging as a system of equations and makes the phone's
clock offset the 4th unknown; s1 ends on the two pillars again and the film answers them in order: time first (the clocks run 38.6 µs a day fast:
speed −7.2, gravity +45.8, and are tuned on the ground), then position; ground stations track the satellites and upload their orbits; the stations themselves are
placed by quasars (VLBI); the finale walks back through the hook's list and mends the cracks. Copy its structure, not
its content.

| # | Chapter | What |
|---|---|---|
| s0_intro | GPS | a phone with a map app; the globe with satellites; thunder: 3 s ≈ 1 km; the ranges meet at the phone; the two pillars |
| s0 | GPS не может работать | the hook: one shot per problem, each shrinks into a token next to its pillar and cracks it; all collapse into the blue dot |
| s1 | Система уравнений и часы телефона | d_i = c·(t − t_i); the phone's clock ±10 ms -> ±3 000 km; Δt as the 4th unknown, 4 = 4; 1 ns = 30 cm; the two cracked pillars return |
| s2 | Сначала время | the «когда» pillar, the satellite clock +14 ms a year, Einstein ×2; «Вклад первый: скорость»: the orbit to scale, −v²/2c², −7.2 µs a day |
| s3 | Вклад второй: гравитация | the gravity well, +45.8 µs a day; the sum 45.8 − 7.2 = 38.6 µs a day ≈ 14 ms a year |
| s4 | Заводская поправка | the oscillator set to 10.22999999543 MHz |
| s5 | Кто следит за спутниками | ground stations, control centre, upload; where are the stations? the «где» pillar's icons (day, axis, plates) blink |
| s6 | Квазары | VLBI: noise, delay, geometry, the catalogue, the common frame |
| s7 | Ответ | the hook's tokens answered in order, the cracks mended; the blue dot on the phone; the map zooms out into a phone under a night sky: sailors' stars morph into quasars |

| Path | What |
|---|---|
| `script/facts.md`, `script/facts_calc.py` | every number with a public source; derived numbers computed by the script |
| `script/lod_data.py`, `data/lod_monthly.csv` | the real length of day (IERS EOP 20 C04) for the hook's chart and the yearly drift in facts.md |
| `script/narration.md` | the narration, written for the ear, with `[[marks]]` and `>` visual directions |
| `scenes/storyboard_*.txt` | per-mark storyboards (written before any render) |
| `scenes/s*.py`, `scenes/common.py` | one SyncScene per chapter; shared glyphs, the ladder of the two effects, the hook tokens, the pillars |
| `config.toml` | voices (free + production), spoken spellings (`GPS` -> «джи-пи-эс», the hook's digits), music beds |
| `build.sh` | narration -> voice -> master render -> assembled video -> checks |

Catalogue primitives per chapter: s0_intro `story/phone_map`, `physics/orbit_globe`, vkit counter; s0
`physics/orbit_globe`, vkit `line_chart` + counter, `story/phone_map`; s1 `story/phone_map`; s2 `physics/orbit_globe` + `charts/money_ladder`; s3 `physics/gravity_well` + `charts/money_ladder`;
s4 vkit text only; s5 `physics/orbit_globe` (stations, pulses, spinning globe), `common.Pillar` + band tokens,
`diagrams/cards`; s6 `physics/wavefront_baseline`, `charts/xcorr_align`, `physics/orbit_globe`, `diagrams/cards`;
s7 `diagrams/cards`-style rows of the hook tokens (`common.band_tokens`, `common.Pillar`), `story/phone_map`, a night
sky with a ship (scene-local). The phone's search bar is empty (magnifier and a grey placeholder, no app name):
the narration says the app's name, the screen does not. The intro ends without a fade (`self.finish()`): the hook starts from its last frame.

One heading line per screen: `self.chapter(n, title, card=False)` fades the chapter title in as the heading during the
0.7 s lead-in (cards would cost ~3 s per chapter), `self.headline(text)` swaps it for a slide heading in the same slot,
`self.headline(None)` hides it while a diagram needs the top of the frame (s6 wavefront, the s7 night sky). Content
keeps 0.6 below the heading (the layout QA checks it). Labels that moving lines or expanding rings would cross sit
on an opaque `plate()` (the layout QA ignores lines under a plate).

## Build

```bash
bash build.sh                                     # in place, voice from config.toml (free piper): $0, iterations
bash build.sh --voice elevenlabs                  # production voice for the final render (~6.8k characters)
bash build.sh --voice free --qa --heavy $OAV_HEAVY/gps_relativity_quasars_free   # a snapshot build per voice
```
`build.sh` is a one-line wrapper of `tools/build.sh` (`--qa`: speech-to-text diff; `--heavy DIR`: the build runs in a
copy of the project in DIR, so each voice keeps its own audio / renders / outputs).

The free voice is robotic and mispronounces a few words; it is for cheap iterations on scenes and timing. Render the
final film with the production voice. Scenes leave slack before marks; the free (deterministic) and production builds
have no `[sync] late`.

Measured (v4, 13.11.2026, 32 cores): production voice (ElevenLabs) 8:48 (527.8 s), build ~4 min + ~4.5 min
speech-to-text QA, 6 804 characters for a full pass (2 157 re-voiced for v4: the end of s1, the s2 opening, the s3
sum, s5, s7); free voice 6:52 (411.9 s), build ~4 min.
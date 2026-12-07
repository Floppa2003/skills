# Known issues of single primitives

Open problems found while building the catalogue (Phase 2 review, 2026-11). Fix when a film needs the case
(additive, see `primitives/README.md`), then delete the line.

| Primitive | Problem |
|---|---|
| `charts/money_ladder` | the demo builds in 46-69 s (label layout search) |
| `market/queue_level` | labels overflow blocks narrower than ~0.9 units (shorten the label or `untag()`) |
| `diagrams/cards` | the Unicode minus in "−2" renders as a hyphen in JetBrains Mono |
| `chat/chat_ribbon` | in multi-row ribbons the drop animation flies across rows |
| `diagrams/agent_pool` | ring layout: badges overlap the edges |

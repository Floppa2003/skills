# Projects: one directory per video

    bash tools/new_project.sh <name>          # copies template_project/ here, links heavy dirs into $OAV_HEAVY/<name>/
    source env.sh projects/<name>

Everything here except this README is gitignored: a film holds real data, and nothing real goes into the repo
(AGENTS.md section 3). Keep each project in its own git repo if you need history, or create it outside the repo
(`bash tools/new_project.sh /path/outside/<name>`). Heavy dirs (`audio/`, `media/`, `renders/`, `outputs/`, `tmp/`)
live in `$OAV_HEAVY/<name>/` through symlinks; the TTS cache is paid: keep it.
Keys never live here: use env vars or `~/.config/explainer-video/` (see AGENTS.md).

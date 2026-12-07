# Source in every shell that works on a video:     source <repo>/env.sh <project_dir>
# Sets VKIT_PROJECT, PYTHONPATH (repo : project : project/scenes), PATH, $MANIM, $PY, $WHISPER_PY, $FFMPEG, $FFPROBE,
# HF_HOME. An OAV_HEAVY exported before sourcing wins over the one in env.local.sh. Fresh shell per call (agents):
# use tools/oav <project> <cmd> instead, it sources this file for you.
# Machine-specific paths (envs, TeX, ffmpeg, OAV_HEAVY) come from the gitignored env.local.sh (written by setup.sh;
# see env.local.example.sh). Without it, manim / python3 / latex / ffmpeg must already be on PATH.
export OAV=$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" && pwd)
_oav_heavy=${OAV_HEAVY:-}
[ -f "$OAV/env.local.sh" ] && source "$OAV/env.local.sh"
[ -n "$_oav_heavy" ] && export OAV_HEAVY=$_oav_heavy
export VKIT_PROJECT=$(cd "${1:-.}" && pwd)
export PYTHONPATH=$OAV:$VKIT_PROJECT:$VKIT_PROJECT/scenes
export PATH=$OAV/tools:$PATH
export MANIM=${MANIM:-manim} PY=${PY:-python3} WHISPER_PY=${WHISPER_PY:-python3}
export FFMPEG=${FFMPEG:-$(command -v ffmpeg)} FFPROBE=${FFPROBE:-$(command -v ffprobe)}
export HF_HOME=${HF_HOME:-${OAV_HEAVY:-$OAV/heavy}/cache/hf}

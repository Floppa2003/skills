#!/bin/bash
# Full build of a project: TTS -> paragraph-edge check -> 1080p60 master render -> assembled video -> verify [-> STT QA].
# Every project uses this; no project needs its own build script (a 1-line wrapper at most).
#   bash tools/build.sh <project> [--voice free|elevenlabs|openrouter|estimate] [--qa] [--heavy DIR]
#     --voice      TTS backend (default: [tts] backend in config.toml); estimate = silent wavs from the speech rate
#     --qa         + speech-to-text diff: transcribe.py (all scenes, one model load, lang from config.toml) + qa.py
#     --heavy DIR  build a SNAPSHOT of the project in DIR (sources copied, audio / renders / outputs inside DIR), so
#                  builds per voice or per version live side by side and the project's own heavy dirs are untouched.
#                  Without --heavy the build runs in the project itself.
# Output: <project or DIR>/outputs/video.mp4 + .srt (+ outputs/qa_*.txt). Wall: ~1 min per minute of film on 32 cores.
set -eo pipefail
REPO=$(cd "$(dirname "$0")/.." && pwd)
P=$(cd "${1:?usage: build.sh <project> [--voice V] [--qa] [--heavy DIR]}" && pwd); shift
VOICE= QA=0 H=
while [ $# -gt 0 ]; do
  case $1 in
    --voice) VOICE=$2; shift ;;
    --qa) QA=1 ;;
    --heavy) H=$2; shift ;;
    *) echo "unknown option $1"; exit 1 ;;
  esac
  shift
done
if [ -n "$H" ]; then                     # snapshot: everything but the heavy dirs (project music beds included)
  mkdir -p "$H"; H=$(cd "$H" && pwd)
  for f in "$P"/*; do
    case ${f##*/} in audio|media|media_master|renders|outputs|tmp) ;; *) cp -r "$f" "$H/" ;; esac
  done
  [ -d "$P/audio/music" ] && mkdir -p "$H/audio" && cp -r "$P/audio/music" "$H/audio/"
  P=$H
fi
source "$REPO/env.sh" "$P" > /dev/null
cd "$P"
mkdir -p tmp outputs
LANG_=$($PY -c "import tomllib; print(tomllib.load(open('config.toml', 'rb')).get('lang', 'en'))")
VOICE=${VOICE:-$($PY -c "import tomllib; print(tomllib.load(open('config.toml', 'rb'))['tts'].get('backend', 'elevenlabs'))")}
T0=$SECONDS
step() { echo "== build [+$(( SECONDS - T0 )) s] $*"; }
step "project $P   voice $VOICE   lang $LANG_"
if [ $VOICE = estimate ]; then
  $PY "$REPO/tools/tts.py" --estimate
else
  $PY "$REPO/tools/tts.py" --dry --backend $VOICE
  $PY "$REPO/tools/tts.py" --backend $VOICE
  step "paragraph edges (a voiced burst after silence = stray sound: tts.py <scene> --redo <hash>)"
  $PY "$REPO/tools/audio_edges.py" > outputs/qa_edges.txt && echo "outputs/qa_edges.txt"
fi
step "master render"
bash "$REPO/tools/render_master.sh" | tee tmp/render.log
! grep FAILED tmp/render.log || { echo "!! build: render failed (renders/master/logs/)"; exit 1; }
grep -q "late" tmp/render.log && echo "WARNING: [sync] late lines above" || echo "sync: no late marks"
step "assemble"
$PY "$REPO/tools/assemble.py" --video-dir renders/master
step "verify"
$PY "$REPO/tools/verify.py" outputs/video.mp4
if [ $QA = 1 ] && [ $VOICE != estimate ]; then
  step "speech-to-text QA"
  $WHISPER_PY "$REPO/tools/transcribe.py" audio/scenes/*.wav --out-dir audio/qa --language $LANG_
  $PY "$REPO/tools/qa.py" | tee outputs/qa_stt.txt
fi
step "done: $P/outputs/video.mp4"

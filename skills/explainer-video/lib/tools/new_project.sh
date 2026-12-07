#!/bin/bash
# Start a new video: copy template_project/ to projects/<name>/ (or to <path> if the argument contains a '/').
# The heavy subdirs (audio, media, renders, outputs, ...) become symlinks into a big disk: --heavy DIR, else
# $OAV_HEAVY/<name>/ (an exported OAV_HEAVY wins over env.local.sh); without either they stay inside the project.
#   bash tools/new_project.sh <name | path> [--heavy DIR];  then tools/oav <project> ... (or source env.sh <project>)
set -e
REPO=$(cd "$(dirname "$0")/.." && pwd)
source "$REPO/env.sh" "$REPO/template_project" > /dev/null
case $1 in */*) P=$1 ;; *) P=$REPO/projects/$1 ;; esac
H=${3:-}; [ "${2:-}" = --heavy ] || H=
[ -e "$P" ] && { echo "exists: $P"; exit 1; }
mkdir -p "$(dirname "$P")" && cp -r "$REPO/template_project" "$P"
P=$(cd "$P" && pwd) NAME=$(basename "$P")
H=${H:-${OAV_HEAVY:+$OAV_HEAVY/$NAME}}
if [ -n "$H" ] && [[ $P != ${OAV_HEAVY:-/nonexistent}/* ]]; then   # a project already on the heavy disk keeps its dirs inside
  for d in audio media media_master renders outputs tmp; do
    mkdir -p "$H/$d" && ln -s "$(cd "$H/$d" && pwd)" "$P/$d"
  done
fi
echo "project: $P   heavy: $([ -L "$P/media" ] && readlink "$P/media" | xargs dirname || echo inside the project)"
echo "next: $REPO/tools/oav $P <cmd>   (or: source $REPO/env.sh $P)"

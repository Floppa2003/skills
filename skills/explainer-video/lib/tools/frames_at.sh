#!/bin/bash
# Frames of a rendered video at arbitrary times + a 4-column tile sheet (frames_at_marks.py does it at the marks).
# Use it for transitions and complex motion between marks: e.g. 10 frames across a 2-s morph.
#   source env.sh <project>; bash tools/frames_at.sh <scene_id> <video.mp4> <name> t1 t2 ...
#   bash tools/frames_at.sh <scene_id> <video.mp4> <name> --span t0 t1 [fps=10]      (every 1/fps s from t0 to t1)
#   -> $VKIT_PROJECT/renders/qa/<scene_id>/<name>/<t>.png (native size) + sheet.png   (a NEW <name> per check)
FF=${FFMPEG:-ffmpeg}
O=${VKIT_PROJECT:?source env.sh <project> first}/renders/qa/$1/$3; V=$2; shift 3; mkdir -p "$O"
[ "$1" = --span ] && set -- $(awk -v a=$2 -v b=$3 -v f=${4:-10} 'BEGIN { for (t = a; t <= b + 1e-9; t += 1 / f) printf "%.3f ", t }')
for t in "$@"; do $FF -loglevel error -y -ss $t -i "$V" -frames:v 1 "$O/$(printf %07.3f $t).png"; done
$FF -loglevel error -y -pattern_type glob -i "$O/[0-9]*.png" -vf "scale=640:-1,tile=4x$(( ($#+3)/4 ))" -frames:v 1 "$O/sheet.png"
echo "$O/sheet.png  ($# frames)"

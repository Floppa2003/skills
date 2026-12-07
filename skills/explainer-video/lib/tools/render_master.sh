#!/bin/bash
# Master render of every chapter at 1080p60 with high-quality x264 (MANIM_CRF=14, needs tools/patch_manim_crf.py),
# fresh media dirs and --disable_caching (cached partial movies can drift ~0.5 s vs the audio), all chapters in parallel.
#   source env.sh <project>; bash tools/render_master.sh [scene_id ...]   -> $VKIT_PROJECT/renders/master/<scene_id>.mp4
# then: $PY tools/assemble.py --video-dir $VKIT_PROJECT/renders/master
# Scene file scenes/<scene_id>.py must contain exactly one class deriving from SyncScene.
# PYTHONPATH is set HERE (repo : project : project/scenes): project modules (common.py, common/) must live in one of them.
# Parallel renders are CPU-bound: with N chapters on M cores expect ~N/M x the slowest chapter.
REPO=$(cd "$(dirname "$0")/.." && pwd)
P=${VKIT_PROJECT:?source env.sh <project> first}
MANIM=${MANIM:-manim}
OUT=$P/renders/master; MEDIA=$P/media_master; LOG=$OUT/logs
mkdir -p "$OUT" "$LOG"
cd "$P"
SCENES=${@:-$(perl -ne 'print "$1\n" if /^## \[([\w-]+)/' script/narration.md)}
for s in $SCENES; do
  cls=$(perl -ne 'print "$1\n" if /^class (\w+)\(SyncScene\)/' scenes/$s.py | head -1)
  (PYTHONPATH=$REPO:$P:$P/scenes MANIM_CRF=14 $MANIM -qh --disable_caching --media_dir "$MEDIA/$s" scenes/$s.py $cls > "$LOG/$s.log" 2>&1 \
     && cp "$MEDIA/$s/videos/$s/1080p60/$cls.mp4" "$OUT/$s.mp4" && echo "done $s" || echo "FAILED $s (see $LOG/$s.log)") &
done
wait
grep -h "\[sync\]" "$LOG"/*.log || true

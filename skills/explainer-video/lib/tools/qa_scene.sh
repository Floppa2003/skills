#!/bin/bash
# QA round of one or more scenes, all in parallel; BLOCKS until every render is done, then prints one summary table.
# Never wrap it in your own background + pgrep / sleep loop: just call it and read the table.
#   tools/oav <project> qa s1 s2 ...      (or: source env.sh <project>; bash tools/qa_scene.sh s1 s2 ... [--offset 1.2])
# Per scene: lint + 720p30 render (no cache, own media dir, VKIT_LAYOUT=1 -> [layout] lines) + frames at marks
# (native-size PNGs + contact sheet) + one-frame pop check. Full log: renders/qa/<id>/log.txt
# Table columns: lint (ERR / WARN counts), late = [sync] late lines (worst), layout = [layout] lines, pops,
# v-a = video minus audio length (s); the detail lines follow the table. Exit 1 if a render failed or lint has ERR.
REPO=$(cd "$(dirname "$0")/.." && pwd)
cd "${VKIT_PROJECT:?source env.sh <project> first (or use tools/oav)}"
OFF=1.2 IDS=()
while [ $# -gt 0 ]; do
  case $1 in --offset) OFF=$2; shift ;; *) IDS+=("$1") ;; esac
  shift
done
[ ${#IDS[@]} -gt 0 ] || { echo "usage: qa_scene.sh <scene_id> [...] [--offset 1.2]"; exit 1; }

qa_one() {
  local id=$1 cls V
  cls=$(perl -ne 'print "$1\n" if /^class (\w+)\(SyncScene\)/' scenes/$id.py | head -1)
  V=media/$id/videos/$id/720p30/$cls.mp4
  echo "== lint"; $PY "$REPO/tools/lint_scene.py" scenes/$id.py
  echo "== render"
  VKIT_LAYOUT=1 $MANIM -qm --fps 30 --disable_caching --media_dir media/$id scenes/$id.py $cls 2>&1 || echo "RENDER FAILED"
  [ -f "$V" ] || return
  echo "== frames"; $PY "$REPO/tools/frames_at_marks.py" $id $V --offset $OFF --cols 4
  echo "== pops"; $PY "$REPO/tools/flash_check.py" $V
}

T0=$SECONDS
for id in "${IDS[@]}"; do
  mkdir -p renders/qa/$id
  qa_one $id > renders/qa/$id/log.txt 2>&1 &
done
wait
printf "%-18s %-9s %-14s %-7s %-5s %-6s %s\n" scene lint late layout pops v-a contact
FAIL=0
for id in "${IDS[@]}"; do
  L=renders/qa/$id/log.txt
  if grep -q "RENDER FAILED" $L || ! grep -q "^video .* audio" $L; then
    printf "%-18s RENDER FAILED: %s\n" $id "$(grep -E "Error|error" $L | tail -1 | cut -c1-90)"; FAIL=1; continue
  fi
  E=$(grep -c "\[ERR\]" $L) W=$(grep -c "\[WARN\]" $L)
  [ $E -gt 0 ] && FAIL=1
  late=$(grep -c "\[sync\].*late" $L)
  worst=$(perl -ne 'print "$1\n" if /\[sync\].*late.* by ([\d.]+)/' $L | sort -g | tail -1)
  printf "%-18s %-9s %-14s %-7s %-5s %-6s %s\n" $id "${E}E ${W}W" "$late${worst:+ (max ${worst}s)}" \
    $(grep -c "\[layout\]" $L) $(grep -c ": pop at" $L) "$(perl -ne 'print "$1\n" if /^video .* diff (\S+)/' $L | tr -d s)" renders/qa/$id/contact.png
done
for id in "${IDS[@]}"; do
  d=$(grep -hE "\[ERR\]|\[WARN\]|\[sync\].*late|\[layout\]|: pop at|^\w*Error" renders/qa/$id/log.txt | head -12
     grep -oE "(scenes|common|primitives|vkit)/[^ ]*\.py:[0-9]+ in \w+" renders/qa/$id/log.txt | tail -3 | sed 's/^/  at /')
  [ -n "$d" ] && { echo "--- $id"; echo "$d"; }
done
echo "($(( SECONDS - T0 )) s; logs: renders/qa/<id>/log.txt; per-mark native PNGs next to contact.png)"
exit $FAIL

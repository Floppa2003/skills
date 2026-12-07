#!/bin/bash
# End-to-end check of the toolchain on the template project (no API calls): new project -> TeX + Cyrillic still ->
# tools/build.sh (free piper voice + alignment when $TTS_PY is set, else estimated silent timings; master render,
# assemble with music, verify) -> tools/qa_scene.sh on two scenes in parallel (summary table) -> frames --settled.
#   bash tools/smoke_test.sh <dest_dir>        (dest must not exist; it is a throwaway project, never commit it)
# ~3-6 min. Look at: renders/qa/tex_check.png, renders/qa/ch01_score/contact.png, renders/qa/final/spot_*.png
set -eo pipefail
REPO=$(cd "$(dirname "$0")/.." && pwd)
D=${1:?usage: smoke_test.sh <dest_dir>}
T0=$SECONDS
step() { echo "== smoke [+$(( SECONDS - T0 )) s] $*"; }
bash "$REPO/tools/new_project.sh" "$D"
source "$REPO/env.sh" "$D"
cd "$VKIT_PROJECT"
mkdir -p renders/qa tmp
step "tools: $(command -v $MANIM) | $(command -v latex) | $FFMPEG"
step "TeX + Cyrillic still (vkit/tex.py template)"
cat > tmp/tex_check.py <<'EOF'
from vkit.style import *


class TexCheck(Scene):
    def construct(self):
        self.add(VGroup(M(r"\text{проверка: } x_{\text{мин}} = \sqrt{2}\,\sigma"), T("Текст кириллицей, Latin text")).arrange(DOWN))
EOF
$MANIM -ql -s --media_dir media/tex_check -o tex_check tmp/tex_check.py TexCheck > tmp/tex_check.log 2>&1 \
  || { tail -30 tmp/tex_check.log; echo "!! smoke test FAILED: TeX"; exit 1; }
cp media/tex_check/images/tex_check/tex_check.png renders/qa/tex_check.png
VOICE=estimate; [ -n "$TTS_PY" ] && VOICE=free
step "build.sh --voice $VOICE"
bash "$REPO/tools/build.sh" "$VKIT_PROJECT" --voice $VOICE
step "qa_scene.sh ch01_score ch02_charts (parallel, one table)"
bash "$REPO/tools/qa_scene.sh" ch01_score ch02_charts
$PY "$REPO/tools/frames_at_marks.py" ch01_score --settled | tail -1
echo "SMOKE OK in $(( SECONDS - T0 )) s ($VOICE voice): $VKIT_PROJECT/outputs/video.mp4"
echo "  look at: renders/qa/tex_check.png, renders/qa/ch01_score/contact.png, renders/qa/final/spot_*.png"

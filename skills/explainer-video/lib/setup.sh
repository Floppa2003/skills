#!/bin/bash
# One command to a rendered demo video on a fresh machine, no root. Tested on Linux x86_64; Linux arm64 and macOS
# (Apple Silicon; Intel without whisper / free TTS) use the same steps with their own downloads and are UNTESTED:
#   bash setup.sh --prefix DIR [--hf-home DIR] [--no-whisper] [--no-free-tts] [--no-smoke]
# DIR = a big disk (renders are tens of GB per film), never your home dir root. Everything is installed under DIR:
#   bin/micromamba, micromamba/ (package cache), envs/manim (python 3.12, manim 0.21.0 + CRF patch, ffmpeg),
#   tinytex/ (Latin + Cyrillic), envs/whisper (faster-whisper), envs/tts (free voice: piper + CPU torch aligner),
#   cache/{pip,hf,piper,torch}, heavy/ (projects' renders, smoke test).
# Then it writes <repo>/env.local.sh, enables the secret-blocking git hook and runs tools/smoke_test.sh.
# ~3 GB download, ~6 GB on disk (free TTS: 1.2 GB venv + 1.2 GB aligner model + 120 MB voice; skip it with
# --no-free-tts), 4 min + 6 min smoke test on a fast link (30-60 min on a slow one). Rerun the same command after a failure: it continues.
# The whisper model (large-v3, ~3 GB) is NOT downloaded here: it lands in HF_HOME on the first tools/transcribe.py run
# (--hf-home DIR reuses an existing Hugging Face cache). Machine with ready envs: skip this script, see prompts/setup.md.
set -euo pipefail
REPO=$(cd "$(dirname "$0")" && pwd)
PREFIX= HF= WHISPER=1 FREE_TTS=1 SMOKE=1
while [ $# -gt 0 ]; do
  case $1 in
    --prefix) PREFIX=$2; shift ;;
    --hf-home) HF=$2; shift ;;
    --no-whisper) WHISPER=0 ;;
    --no-free-tts) FREE_TTS=0 ;;
    --no-smoke) SMOKE=0 ;;
    *) echo "unknown option $1 (usage: bash setup.sh --prefix DIR [--hf-home DIR] [--no-whisper] [--no-free-tts] [--no-smoke])"; exit 1 ;;
  esac
  shift
done
die() { echo "!! setup.sh: $*" >&2; exit 1; }
case "$(uname -s)-$(uname -m)" in                     # micromamba platform, TinyTeX bundle, its top dir
  Linux-x86_64) MMP=linux-64 TTX=linux-x86_64 TTD=.TinyTeX ;;
  Linux-aarch64|Linux-arm64) MMP=linux-aarch64 TTX=linux-arm64 TTD=.TinyTeX ;;
  Darwin-arm64) MMP=osx-arm64 TTX=darwin TTD=TinyTeX ;;
  Darwin-x86_64) MMP=osx-64 TTX=darwin TTD=TinyTeX
    [ $WHISPER$FREE_TTS = 00 ] || echo "Intel Mac: no wheels of the pinned onnxruntime / torch, so whisper QA and the free voice are skipped"
    WHISPER=0 FREE_TTS=0 ;;
  *) die "unsupported platform $(uname -s) $(uname -m): Linux x86_64 / arm64 or macOS (on Windows run this inside WSL)" ;;
esac
[ $MMP = linux-64 ] || echo "NOTE: setup.sh is tested on Linux x86_64 only; on $MMP it is expected to work but has not been run"
[ -n "$PREFIX" ] || die "--prefix DIR is required: a directory on a big disk, e.g. --prefix /data/${USER:-you}/oav"
for c in curl tar bzip2 xz perl; do command -v $c >/dev/null || die "'$c' is not installed (ask the admin; no other system packages are needed)"; done
L=$REPO/env.local.sh
[ ! -f "$L" ] || grep -q "^# written by setup.sh" "$L" || die "$L was written by hand (ready envs?): move it away to install, or keep it and run tools/smoke_test.sh"
mkdir -p "$PREFIX"
PREFIX=$(cd "$PREFIX" && pwd)
[ "$PREFIX" != "$HOME" ] || die "--prefix must not be your home dir itself"
E=$PREFIX/envs/manim TEX=$PREFIX/tinytex W=$PREFIX/envs/whisper TT=$PREFIX/envs/tts HF=${HF:-$PREFIX/cache/hf}
VOICES=$PREFIX/cache/piper TORCH=$PREFIX/cache/torch
export MAMBA_ROOT_PREFIX=$PREFIX/micromamba PIP_CACHE_DIR=$PREFIX/cache/pip PIP_DISABLE_PIP_VERSION_CHECK=1
T0=$SECONDS
step() { echo "== [$(date +%T) +$(( (SECONDS - T0) / 60 )) min] $*"; }
trap 'echo "!! setup.sh failed at line $LINENO; fix the cause and rerun the same command (finished steps are skipped)" >&2' ERR
step "installing into $PREFIX ($(df -h "$PREFIX" | awk 'NR==2 {print $4}') free)"

# 1. micromamba + manim env: native stack (cairo / pango / ffmpeg) from conda-forge, python packages from pip, all pinned
MM=$PREFIX/bin/micromamba
step "1/5 micromamba"
"$MM" --version >/dev/null 2>&1 || curl -fsSL https://micro.mamba.pm/api/micromamba/$MMP/latest | tar -xj -C "$PREFIX" bin/micromamba
step "1/5 manim env $E (conda-forge: python, cairo, pango, ffmpeg)"
[ -d "$E/conda-meta" ] && OP=install || OP=create
"$MM" $OP -y -q -p "$E" -c conda-forge python=3.12 pycairo=1.29.2 manimpango=0.7.0 pango=1.58.2 cairo=1.18.6 "ffmpeg>=7" pip
step "1/5 manim env: pip packages"
"$E/bin/pip" install -q manim==0.21.0 av==19.0.1 numpy==2.5.3 pandas==3.0.6 pillow==12.3.0 matplotlib==3.11.2 \
  scipy==1.18.1 pyarrow==25.0.1
"$E/bin/python" "$REPO/tools/patch_manim_crf.py"
"$E/bin/ffmpeg" -hide_banner -encoders 2>/dev/null | grep libx264 >/dev/null || die "conda-forge ffmpeg has no libx264"

# 2. TinyTeX (prebuilt daily bundle, user-local) + Latin / Cyrillic packages for vkit/tex.py
step "2/5 TinyTeX $TEX"
if ! ls "$TEX"/bin/*/latex >/dev/null 2>&1; then
  curl -fsSL https://github.com/rstudio/tinytex-releases/releases/download/daily/TinyTeX-1-$TTX.tar.xz | tar -xJ -C "$PREFIX"
  mv "$PREFIX/$TTD" "$TEX"
fi
TB=$(dirname "$(ls "$TEX"/bin/*/latex | head -1)")       # bin/x86_64-linux, bin/aarch64-linux or bin/universal-darwin
step "2/5 TeX packages (tlmgr; already installed ones are skipped)"
"$TB/tlmgr" install amsmath amsfonts babel-english babel-russian cyrillic lh cm-super ec t2 \
  hyphen-russian cbfonts-fd doublestroke dvisvgm everysel fundus-calligra jknapltx mathastext microtype physics \
  preview ragged2e relsize rsfs setspace standalone tipa wasy wasysym xcolor xkeyval latex-bin | grep -vE "^tlmgr: package .* already present" || true
"$TB/kpsewhich" t2aenc.def mathtext.sty dvisvgm.def >/dev/null || die "TeX packages missing (see tlmgr output above)"
# manim finds latex / dvisvgm / ffmpeg even when called without env.sh
echo "import os; os.environ['PATH'] = '$E/bin:$TB:' + os.environ.get('PATH', '')" \
  > "$E/lib/python3.12/site-packages/zz_oav_paths.pth"

# 3. whisper venv for TTS QA (tools/transcribe.py); the model is downloaded lazily into HF_HOME
if [ $WHISPER = 1 ]; then
  step "3/5 whisper venv $W"
  "$E/bin/python" -m venv "$W"
  # av / huggingface_hub pinned too: av 19 breaks faster-whisper 1.2.1 (av.open(metadata_errors=...) TypeError)
  "$W/bin/pip" install -q faster-whisper==1.2.1 ctranslate2==4.8.2 av==18.1.0 huggingface_hub==1.33.0 \
    onnxruntime==1.30.0 tokenizers==0.23.2 numpy==2.5.3
  step "3/5 whisper self-test: 'tiny' model (75 MB into $HF) on 1 s of silence"
  HF_HOME=$HF "$W/bin/python" -c "import wave, faster_whisper as fw
w = wave.open('$PREFIX/cache/silence.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(bytes(32000)); w.close()
list(fw.WhisperModel('tiny', device='cpu', compute_type='int8').transcribe('$PREFIX/cache/silence.wav')[0]); print('whisper OK')"
fi

# 4. free TTS backend (tools/tts.py --backend free, prompts/tts.md): piper voices + CPU torch for tools/tts_align.py
if [ $FREE_TTS = 1 ]; then
  step "4/5 free TTS venv $TT (piper, CPU torch + torchaudio: ~1 GB)"
  "$E/bin/python" -m venv "$TT"
  # torchaudio pinned: tts_align.py needs torchaudio.functional.forced_align (deprecated upstream, may be dropped)
  IDX=; [ $MMP != linux-64 ] || IDX="--index-url https://download.pytorch.org/whl/cpu"   # CPU-only wheels; elsewhere PyPI has them
  "$TT/bin/pip" install -q torch==2.15.0 torchaudio==2.11.1 $IDX
  "$TT/bin/pip" install -q piper-tts==1.8.0 onnxruntime==1.31.1
  step "4/5 free TTS self-test: voice en_US-ryan-high (120 MB) + aligner model (1.2 GB) into $PREFIX/cache"
  X=$PREFIX/cache/tts_check; mkdir -p "$VOICES" "$X"
  [ -f "$VOICES/en_US-ryan-high.onnx" ] || "$TT/bin/python" -m piper.download_voices --download-dir "$VOICES" en_US-ryan-high
  echo "The free voice works." | "$TT/bin/python" -m piper -m "$VOICES/en_US-ryan-high.onnx" -f "$X/check.wav"
  echo '[{"audio": "'$X/check.wav'", "text": "The free voice works.", "out": "'$X/check.json'"}]' > "$X/jobs.json"
  PATH=$E/bin:$PATH TORCH_HOME=$TORCH "$TT/bin/python" "$REPO/tools/tts_align.py" "$X/jobs.json"
  "$E/bin/python" -c "import json; t = json.load(open('$X/check.json'))['character_end_times_seconds']; assert t[-1] > 0.5, t; print(f'free TTS OK: {t[-1]:.2f} s aligned')"
else
  step "4/5 free TTS skipped (--no-free-tts): tools/tts.py --backend free / openrouter will not work; --estimate and elevenlabs do"
fi

# 5. env.local.sh (machine-specific, gitignored), git hook, smoke test (no API calls)
step "5/5 env.local.sh, git hook, smoke test"
mkdir -p "$PREFIX/heavy" "$HF"
cat > "$L" <<EOF
# written by setup.sh $(date +%F) (--prefix $PREFIX); sourced by env.sh
export PATH=$E/bin:$TB:\$PATH
export MANIM=$E/bin/manim
export PY=$E/bin/python
export WHISPER_PY=$W/bin/python
export OAV_HEAVY=\${OAV_HEAVY:-$PREFIX/heavy}
export HF_HOME=$HF
EOF
[ $FREE_TTS = 0 ] || echo "export TTS_PY=$TT/bin/python PIPER_VOICES=$VOICES TORCH_HOME=$TORCH" >> "$L"
[ ! -d "$REPO/.git" ] || git -C "$REPO" config core.hooksPath tools/hooks   # the skill copy is not a git repo
"$TB/latex" --version | sed -n 1p
"$TB/dvisvgm" --version
"$E/bin/manim" --version
[ $SMOKE = 0 ] || bash "$REPO/tools/smoke_test.sh" "$PREFIX/heavy/smoke_$(date +%Y%m%d_%H%M%S)"
step "done in $(( (SECONDS - T0) / 60 )) min. Wrote $L."
cat <<EOF
Start a video:   cd $REPO && bash tools/new_project.sh my_video && source env.sh projects/my_video   (then AGENTS.md)
Keys (TTS, music): ~/.config/explainer-video/elevenlabs_key (chmod 600) or ELEVENLABS_API_KEY; never in the repo.
Whisper QA: large-v3 (~3 GB) downloads into $HF on the first tools/transcribe.py run.
EOF

# Machine-specific paths, sourced by env.sh; env.local.sh is gitignored. setup.sh writes it. On a machine where the tools
# are already installed: cp env.local.example.sh env.local.sh, point every line at them, run tools/smoke_test.sh.
# Needs: manim 0.21 env (CRF-patched by tools/patch_manim_crf.py), latex + dvisvgm with Cyrillic, ffmpeg with libx264;
# optional: whisper venv (faster-whisper 1.2.1, av < 19), TTS venv (piper-tts, torch, torchaudio <= 2.11).
E=/data/you/oav/envs/manim                       # manim env: python 3.12, manim (setup.sh puts ffmpeg here too)
TEX=/data/you/oav/tinytex/bin/x86_64-linux       # latex, dvisvgm
export PATH=$E/bin:$TEX:$PATH                    # + the dir of ffmpeg / ffprobe if they live elsewhere
export MANIM=$E/bin/manim PY=$E/bin/python       # PY runs tools: tts, music, qa, frames, assemble, verify
export WHISPER_PY=/data/you/oav/envs/whisper/bin/python   # tools/transcribe.py (faster-whisper)
export OAV_HEAVY=${OAV_HEAVY:-/data/you/oav/heavy}   # big disk: projects' heavy dirs, TTS cache, catalogue renders
export HF_HOME=/data/you/oav/cache/hf            # whisper models (large-v3 ~3 GB): reuse an existing cache
export TTS_PY=/data/you/oav/envs/tts/bin/python   # free voice + aligner venv (piper, CPU torch); unset = no free TTS
export PIPER_VOICES=/data/you/oav/cache/piper     # piper voices (60-120 MB each, auto-download)
export TORCH_HOME=/data/you/oav/cache/torch       # MMS_FA aligner model (1.2 GB, first use)
# export TMPDIR=$OAV_HEAVY/tmp; mkdir -p $TMPDIR  # if /tmp is small

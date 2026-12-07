"""Project paths and settings. Everything derives from $VKIT_PROJECT (video project root, default: cwd) and its
config.toml (see template_project/config.toml).

    PROJECT/
      config.toml               title, lang, TTS voice/settings, spoken spellings (say), music beds
      script/narration.md       the narration with [[marks]] (the single source of truth for audio, subtitles, chapters)
      scenes/<scene_id>.py      one SyncScene per chapter
      audio/{scenes,timings,qa,music}      heavy: symlinked to $OAV_HEAVY/<name>/ by tools/new_project.sh
      media/<scene_id>/         manim --media_dir per scene (parallel renders must not share it)
      media_master/, renders/{qa,final,master}, outputs/, tmp/     heavy, same
Music beds: PROJECT/audio/music/<name>.mp3 first (new beds from tools/music.py), then the shared REPO/assets/music.
Keys: never in the repo. Lookup order: env var, ~/.config/explainer-video/<file>, PROJECT/.secrets/<file>.
"""
import os
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PROJECT = Path(os.environ.get("VKIT_PROJECT", os.getcwd())).resolve()
CFG = tomllib.load(open(PROJECT / "config.toml", "rb"))
LANG = CFG.get("lang", "en")

NARRATION = PROJECT / "script" / "narration.md"
AUDIO = PROJECT / "audio"
SCENE_AUDIO, TIMINGS, QA, MUSIC = (AUDIO / d for d in ("scenes", "timings", "qa", "music"))
# TTS cache, content-addressed (hash of text + backend voice / settings) and shared by every project and build dir:
# a new build dir never re-voices. $OAV_TTS_CACHE, else $OAV_HEAVY/tts_cache, else PROJECT/audio/cache (old location,
# still read as a fallback by tools/tts.py).
CACHE = Path(os.environ.get("OAV_TTS_CACHE") or (Path(os.environ["OAV_HEAVY"]) / "tts_cache" if os.environ.get("OAV_HEAVY") else AUDIO / "cache"))
MEDIA, RENDERS, OUTPUTS, TMP = PROJECT / "media", PROJECT / "renders", PROJECT / "outputs", PROJECT / "tmp"
FONTS, ICONS, SHARED_MUSIC = REPO / "vkit" / "fonts", REPO / "vkit" / "icons", REPO / "assets" / "music"
FFMPEG, FFPROBE = os.environ.get("FFMPEG", "ffmpeg"), os.environ.get("FFPROBE", "ffprobe")
USER_SECRETS = Path.home() / ".config" / "explainer-video"


def music_bed(name):
    """Path of a music bed: the project's own audio/music first, then the shared assets/music."""
    return next(p for p in (MUSIC / f"{name}.mp3", SHARED_MUSIC / f"{name}.mp3") if p.exists())


def secret(env, file):
    """API key: env var, then ~/.config/explainer-video/<file>, then PROJECT/.secrets/<file>."""
    if os.environ.get(env):
        return os.environ[env]
    p = next((p for p in (USER_SECRETS / file, PROJECT / ".secrets" / file) if p.exists()), None)
    if p is None:
        raise SystemExit(f"no API key: set ${env} or write it to {USER_SECRETS / file} (chmod 600)")
    return p.read_text().strip()


def elevenlabs_key():
    return secret("ELEVENLABS_API_KEY", "elevenlabs_key")


def openrouter_key():
    return secret("OPENROUTER_API_KEY", "openrouter_key")

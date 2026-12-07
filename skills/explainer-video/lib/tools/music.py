"""Background music beds via the paid ElevenLabs Music API -> PROJECT/audio/music/<name>.mp3 (skips beds that already
exist there or in REPO/assets/music; a good new bed goes to assets/music + its prompt to assets/music/README.md).
Tracks (name = [seconds, prompt]) and the chapter -> track mapping live in config.toml [music].

    python tools/music.py [name ...]
Listen to every bed before assembling: reject tracks with drums/hits/vocals or big crescendos (they fight the voice).
"""
import json, sys, urllib.error, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from vkit.config import CFG, MUSIC, SHARED_MUSIC, elevenlabs_key

MUSIC.mkdir(parents=True, exist_ok=True)
for name, (sec, prompt) in CFG["music"]["tracks"].items():
    f = MUSIC / f"{name}.mp3"
    if sys.argv[1:] and name not in sys.argv[1:] or f.exists() or (SHARED_MUSIC / f.name).exists():
        continue
    body = dict(prompt=prompt + CFG["music"]["suffix"], music_length_ms=sec * 1000, model_id="music_v1")
    req = urllib.request.Request("https://api.elevenlabs.io/v1/music?output_format=mp3_44100_192", data=json.dumps(body).encode(),
                                 headers={"xi-api-key": elevenlabs_key(), "Content-Type": "application/json"})
    try:
        f.write_bytes(urllib.request.urlopen(req, timeout=900).read())
    except urllib.error.HTTPError:                # 192 kbps may need a higher tier -> fall back to 128
        req.full_url = req.full_url.replace("mp3_44100_192", "mp3_44100_128")
        f.write_bytes(urllib.request.urlopen(req, timeout=900).read())
    print(name, f.stat().st_size, flush=True)

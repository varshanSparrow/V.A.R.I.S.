import asyncio
import hashlib
import time
from pathlib import Path


VOICE = "en-GB-RyanNeural"   # use the voice you picked
RATE = "-5%"
PITCH = "-4Hz"
CACHE_DIR = Path(__file__).parent / "cache"


def _synthesize(text, path):
    """Ask the voice service for speech and save it to path."""
    import edge_tts
    temp = path.with_suffix(".tmp")
    speech = edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH)
    asyncio.run(speech.save(str(temp)))
    temp.replace(path)   # only a finished file gets the real name


def make_speech(text):
    """Turn any text into an mp3 file and return its path."""
    CACHE_DIR.mkdir(exist_ok=True)

    # delete old briefing files (skip any that are still being played)
    for old in CACHE_DIR.glob("speech_*.mp3"):
        try:
            old.unlink()
        except PermissionError:
            pass

    path = CACHE_DIR / f"speech_{time.time_ns()}.mp3"
    _synthesize(text, path)
    return str(path)


def get_cached_speech(key, text):
    """Fixed sentences are created once and reused, so they play instantly."""
    CACHE_DIR.mkdir(exist_ok=True)
    fingerprint = hashlib.md5(f"{VOICE}|{RATE}|{PITCH}|{text}".encode()).hexdigest()[:10]
    path = CACHE_DIR / f"intro_{key}_{fingerprint}.mp3"
    if not path.exists():
        _synthesize(text, path)
    return str(path)
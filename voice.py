import asyncio
import time
from pathlib import Path

import edge_tts

VOICE = "en-GB-RyanNeural"   # change this to the voice you liked best
RATE = "-5%"                 # slightly slower = calmer, more assistant-like
PITCH = "-4Hz"               # slightly deeper
CACHE_DIR = Path(__file__).parent / "cache"


def make_speech(text):
    """Turn text into an mp3 file and return its path."""
    CACHE_DIR.mkdir(exist_ok=True)

    # delete old speech files (skip any that are still being played)
    for old in CACHE_DIR.glob("speech_*.mp3"):
        try:
            old.unlink()
        except PermissionError:
            pass

    path = CACHE_DIR / f"speech_{time.time_ns()}.mp3"
    speech = edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH)
    asyncio.run(speech.save(str(path)))
    return str(path)
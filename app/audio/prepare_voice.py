"""Make Lumi's fixed replies ahead of time, so they play instantly.

Run from the app/ folder: python -m audio.prepare_voice
For only the greetings after the chime: python -m audio.prepare_voice greetings
Stop it any time with Ctrl+C. Running it again carries on where it left off.
"""
import sys
import time

from audio import tts
from config import KITTEN_VOICE, VOICE_CACHE
from core.greetings import GREETINGS, recording_name
from core.replies import REPLIES, takes
from core.when import say_duration
from skills.app_launcher import APPS

COOL_DOWN = 3  # seconds between replies, to keep the CPU temperature down

# Replies with words filled in, for the values worth having ready
FILLED = [("opening", {"app": name}) for _, name, _ in APPS] + [
    ("screenshot", {"folder": folder}) for folder in ("Pictures", "Screenshots")] + [
    ("no_alerts", {"kind": kind}) for kind in ("alert", "timer", "alarm", "reminder")]
# These have many values, so each value gets only one of the takes
FILLED_ONCE = [("rolled", {"number": number}) for number in range(1, 7)] + [
    ("timer_set", {"length": say_duration(60 * minutes)}) for minutes in (1, 2, 3, 5, 10, 15, 20, 30, 45, 60)] + [
    (name, {"level": level}) for name in ("volume_set", "brightness_set") for level in range(10, 101, 10)]

def all_replies():
    fixed = [take for name in REPLIES if "{" not in "".join(REPLIES[name]) for take in takes(name)]
    filled = [take for name, values in FILLED for take in takes(name, **values)]
    once = [takes(name, **values)[i % len(REPLIES[name])] for i, (name, values) in enumerate(FILLED_ONCE)]
    return fixed + filled + once

if __name__ == "__main__":
    tts.start_kitten()
    tts.wait_for_kitten()
    greetings = [
        (f"[{emotion}] {text}", VOICE_CACHE / KITTEN_VOICE / "greetings" / recording_name(text, emotion))
        for text, emotions in GREETINGS for emotion in emotions]
    jobs = greetings + ([] if "greetings" in sys.argv else [(reply, None) for reply in all_replies()])
    for number, (reply, path) in enumerate(jobs, 1):
        start = time.time()
        made = tts.kitten_make(reply, path) if path else tts.kitten_audio(reply)
        took = time.time() - start
        print(f"{number}/{len(jobs)} {took:.0f}s {'ok' if made else 'FAILED'}: {reply}", flush=True)
        if tts.kitten is None:
            break
        if took > 1:
            time.sleep(COOL_DOWN)

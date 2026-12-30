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
from core.when import say_duration
from skills.app_launcher import APPS
from skills.random_skill import MAGIC_8_BALL

COOL_DOWN = 3  # seconds between replies, to keep the CPU temperature down

REPLIES = [f"Opening {name}" for _, name, _ in APPS] + [
    "Sorry, I didn't understand that.", "I don't know how to open that yet.",
    "Shutting down, Go Fuck Yourself!!",
    "Volume up", "Volume down", "Muted", "Sound is on", "Brighter", "Dimmer",
    "Should the volume go up or down?", "Should the brightness go up or down?",
    "Playing", "Paused", "Next track", "Previous track", "Nothing is playing. Open a music app first.",
    "Locking the screen", "Screenshot saved in Pictures", "Screenshot saved in Screenshots",
    "I couldn't take a screenshot.", "I couldn't get the weather right now.",
    "Which city? Say weather in, and the city, or set one in config.",
    "Time's up!", "Wake up! It's time.", "Okay.", "Cancelled", "Snoozed for 10 minutes", "There's nothing to snooze.",
    "You don't have any alerts.", "You don't have any timers.", "You don't have any alarms.", "You don't have any reminders.",
    "For how long? Say, set a timer for 5 minutes.", "For what time? Say, set an alarm for 7 AM.",
    "When? Say, remind me in 10 minutes to stretch.",
    "Go ahead, I'm typing. Say stop dictation to finish.", "Done", "I couldn't type that.",
    "I can't type here, so I copied it. Press Control V.", "I can't type on this computer. See the read me.",
    "Here you go", "I couldn't open the browser.", "What should I search for?", "How to do what?",
    "What do you want to know about?", "I couldn't reach Wikipedia right now.",
    "Heads", "Tails", "Give me at least two things to choose from.", "I can't roll that.",
] + MAGIC_8_BALL + [f"You rolled {number}" for number in range(1, 7)] + [
    f"Timer set for {say_duration(60 * minutes)}" for minutes in (1, 2, 3, 5, 10, 15, 20, 30, 45, 60)
] + [f"{what} set to {level} percent" for what in ("Volume", "Brightness") for level in range(10, 101, 10)]

if __name__ == "__main__":
    tts.start_kitten()
    tts.wait_for_kitten()
    greetings = [
        (f"[{emotion}] {text}", VOICE_CACHE / KITTEN_VOICE / "greetings" / recording_name(text, emotion))
        for text, emotions in GREETINGS for emotion in emotions]
    jobs = greetings + ([] if "greetings" in sys.argv else [(reply, None) for reply in REPLIES])
    for number, (reply, path) in enumerate(jobs, 1):
        start = time.time()
        made = tts.kitten_make(reply, path) if path else tts.kitten_audio(reply)
        took = time.time() - start
        print(f"{number}/{len(jobs)} {took:.0f}s {'ok' if made else 'FAILED'}: {reply}", flush=True)
        if tts.kitten is None:
            break
        if took > 1:
            time.sleep(COOL_DOWN)

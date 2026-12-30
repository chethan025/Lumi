import random

import numpy as np
import sounddevice as sd
import soundfile as sf

from config import KITTEN_VOICE, VOICE_CACHE
from core.greetings import GREETINGS, recording_name

RATE = 24000  # the same as Kitten's
NOTES = (660, 990)  # Hz, rising
NOTE_SECONDS = 0.09
VOLUME = 0.2  # 0 to 1
RING_VOLUME = 0.6

def make_tone():
    t = np.arange(int(RATE * NOTE_SECONDS)) / RATE
    fade = np.sin(np.pi * t / NOTE_SECONDS)  # no clicks at the start or end
    return np.concatenate([VOLUME * fade * np.sin(2 * np.pi * note * t) for note in NOTES]).astype(np.float32)

def load_greetings():
    """The recordings for each greeting, without the silence around them."""
    greetings = []
    for text, emotions in GREETINGS:
        takes = []
        for emotion in emotions:
            path = VOICE_CACHE / KITTEN_VOICE / "greetings" / recording_name(text, emotion)
            if path.exists():
                audio, _ = sf.read(path, dtype="float32")
                loud = np.flatnonzero(np.abs(audio) > 0.02)
                margin = RATE // 20
                takes.append(audio[max(0, loud[0] - margin):loud[-1] + margin])
        if takes:
            greetings.append(takes)
    return greetings

TONE = make_tone()
greetings = load_greetings()

def pick_greeting():
    """A random greeting in a random emotion, but not the same words twice in a row."""
    if len(greetings) > 1:
        # The last one used waits at the end of the list
        greetings.append(greetings.pop(random.randrange(len(greetings) - 1)))
    return random.choice(greetings[-1])

def play_ring():
    """Three louder chimes, for timers, alarms and reminders. Doesn't wait for them to finish."""
    gap = np.zeros(RATE // 8, np.float32)
    try:
        sd.play(np.concatenate([RING_VOLUME / VOLUME * TONE, gap] * 3), RATE)
    except sd.PortAudioError as error:
        print(f"Couldn't ring: {error}")

def play_tone():
    """Play the chime and a random greeting. Returns their length in seconds.

    Doesn't wait for them to finish, so listening for the command starts straight away.
    """
    sound = np.concatenate([TONE, pick_greeting()]) if greetings else TONE
    try:
        sd.play(sound, RATE)
    except sd.PortAudioError as error:
        print(f"Couldn't play the tone: {error}")
    return len(sound) / RATE

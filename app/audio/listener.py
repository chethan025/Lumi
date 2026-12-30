"""Decides when somebody has said the wake word.

"Lumi" is short, so a detector alone either misses it or goes off too often.
Instead a sensitive detector flags anything that might be "Lumi", an optional
check trained on your voice filters out words like "gloomy", and Whisper then checks the last two seconds before Lumi responds. If Whisper says
no, it gets a second look a moment later at just the end, in case the word
wasn't finished or the words before it were confusing.
"""
import queue
import re
from collections import deque

import numpy as np
from openwakeword.model import Model

from config import ALARM_WORDS, EARS_MODEL, VOICE_MODEL, VOICE_THRESHOLD, WAKEWORD_MODEL, WAKEWORD_THRESHOLD

SAMPLE_RATE = 16000
BLOCKSIZE = 1280  # 80 ms
STOCK_THRESHOLD = 0.5

RECENT_BLOCKS = 25  # 2 s of audio for Whisper to check
WAIT_BLOCKS = 2     # let the end of the word arrive before checking
SECOND_WAIT_BLOCKS = 4
SECOND_BLOCKS = 15  # 1.2 s for the second look
IGNORE_BLOCKS = 6   # after a wrong guess, don't check the same sound again
NOT_SPEECH = 0.35  # expecting "stop", Whisper also hears it in the chimes, but then doubts that it was speech
RESET_BLOCKS = 50   # longer than the audio window the models look at

# Whisper sometimes joins words, as in "yolumi". Everything else must stand alone, or "gloomy" would match.
NAME = re.compile(r"(?<![bgpfs])lumi\b|\b(lumie|lumy|loomi|loomie|loomy|loomey)\b")


def after_name(text):
    """What you said after "Lumi", or None if the name isn't in there."""
    found = NAME.search(text.lower())
    if not found:
        return None
    rest = text[found.end():].lstrip(" ,.!?-")
    return after_name(rest) if NAME.match(rest.lower()) else rest


class WakeListener:
    def __init__(self, threads=2):
        self.ears = EARS_MODEL.exists()  # also knows ALARM_WORDS
        self.custom = self.ears or WAKEWORD_MODEL.exists()
        if self.custom:
            from audio.whisper import load_whisper
            self.model = Model([str(EARS_MODEL if self.ears else WAKEWORD_MODEL)])
            self.checker = load_whisper("small", cpu_size="tiny.en", cpu_threads=threads)
        else:
            print(f"No custom wake word model at {WAKEWORD_MODEL}, using stock wake words.")
            self.model = Model()
        self.voice = np.load(VOICE_MODEL) if self.custom and VOICE_MODEL.exists() else None
        if self.voice is not None:
            self.voice = self.voice["weights"], self.voice["bias"]
        self.names = ["Lumi"] if self.custom else list(self.model.models)
        self.recent = deque(maxlen=RECENT_BLOCKS)
        self.waiting = 0
        self.second_look = False
        self.ignoring = 0
        self.alarm_waiting = self.alarm_ignoring = 0
        self.voice_score = 0.0
        self.guesses = 0  # how often the detector asked for a check

    def hear(self, block, ringing=False):
        """Take the next block of microphone audio. Returns the wake word if it was just said.

        ringing: also return "stop" or "snooze", which would be far too easy to say by accident otherwise.
        """
        self.recent.append(block)
        scores = self.model.predict(block)
        if self.ears:
            # openWakeWord numbers the scores: "Lumi" first, then ALARM_WORDS in order
            word = self.hear_alarm_word([scores[str(i)] for i in range(1, len(ALARM_WORDS) + 1)]) if ringing else None
            if word:
                return word
            scores = {"Lumi": scores["0"]}

        if self.waiting:
            self.waiting -= 1
            if not self.second_look:
                self.voice_score = max(self.voice_score, self.score_voice())
            if self.waiting == 0:
                if self.voice_score < VOICE_THRESHOLD:
                    self.ignoring = IGNORE_BLOCKS
                    return None
                if self.is_lumi(SECOND_BLOCKS if self.second_look else RECENT_BLOCKS):
                    return "Lumi"
                if self.second_look:
                    self.ignoring = IGNORE_BLOCKS
                else:
                    self.waiting = SECOND_WAIT_BLOCKS
                self.second_look = not self.second_look
            return None

        if self.ignoring:
            self.ignoring -= 1
            return None

        name, score = max(scores.items(), key=lambda item: item[1])
        if not self.custom:
            return name if score > STOCK_THRESHOLD else None
        if score > WAKEWORD_THRESHOLD:
            self.guesses += 1
            self.waiting = WAIT_BLOCKS
            self.second_look = False
            self.voice_score = self.score_voice()
        return None

    def hear_alarm_word(self, scores):
        """ "stop" or "snooze", once Whisper agrees. Sound-alikes such as "shop" fool the detector alone."""
        if self.alarm_waiting:
            self.alarm_waiting -= 1
            if self.alarm_waiting:
                return None
            found = re.search(rf"\b({'|'.join(ALARM_WORDS)})\b", self.transcribe(SECOND_BLOCKS, "Stop. Snooze.", NOT_SPEECH))
            self.alarm_ignoring = IGNORE_BLOCKS
            return found[1] if found else None
        if self.alarm_ignoring:
            self.alarm_ignoring -= 1
        elif any(score > needed for score, needed in zip(scores, ALARM_WORDS.values())):
            self.alarm_waiting = WAIT_BLOCKS
        return None

    def score_voice(self):
        """How much this sounds like you saying "Lumi", from 0 to 1."""
        if self.voice is None:
            return 1.0
        weights, bias = self.voice
        heard = self.model.preprocessor.get_features(16).flatten()
        return float(1 / (1 + np.exp(-(heard @ weights + bias))))

    def is_lumi(self, blocks):
        return NAME.search(self.transcribe(blocks, "Lumi")) is not None

    def transcribe(self, blocks, expected, doubt=1.0):
        """doubt: leave out anything Whisper thinks is this likely not to be speech."""
        audio = np.concatenate(list(self.recent)[-blocks:]).astype(np.float32) / 32768
        segments, _ = self.checker.transcribe(
            audio, language="en", beam_size=1, without_timestamps=True,
            condition_on_previous_text=False, hotwords=expected,
            temperature=0, max_new_tokens=16)  # one short attempt, or noise is slow to check
        return " ".join(s.text for s in segments if s.no_speech_prob <= doubt).lower()

    def reset(self, pending=None):
        """Forget everything heard so far, including audio still waiting in a queue."""
        while pending is not None:
            try:
                pending.get_nowait()
            except queue.Empty:
                break

        # model.reset() only clears past scores, so push silence through to
        # replace the audio features the next prediction would be based on.
        silence = np.zeros(BLOCKSIZE, dtype=np.int16)
        for _ in range(RESET_BLOCKS):
            self.model.predict(silence)
        self.model.reset()
        self.recent.clear()
        self.waiting = self.ignoring = 0
        self.alarm_waiting = self.alarm_ignoring = 0

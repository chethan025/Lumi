"""Decides when somebody has said the wake word.

"Lumi" is short, so a detector alone either misses it or goes off too often.
Instead a sensitive detector flags anything that might be "Lumi", and a small
Whisper model then checks the last two seconds before Lumi responds. If Whisper says
no, it gets a second look a moment later at just the end, in case the word
wasn't finished or the words before it were confusing.
"""
import queue
import re
from collections import deque

import numpy as np
from openwakeword.model import Model

from config import WAKEWORD_MODEL, WAKEWORD_THRESHOLD

SAMPLE_RATE = 16000
BLOCKSIZE = 1280  # 80 ms
STOCK_THRESHOLD = 0.5

RECENT_BLOCKS = 25  # 2 s of audio for Whisper to check
WAIT_BLOCKS = 2     # let the end of the word arrive before checking
SECOND_WAIT_BLOCKS = 4
SECOND_BLOCKS = 15  # 1.2 s for the second look
IGNORE_BLOCKS = 6   # after a wrong guess, don't check the same sound again
RESET_BLOCKS = 50   # longer than the audio window the models look at

# Whisper sometimes joins words, as in "yolumi". "loomy" must stand alone, or "gloomy" would match.
NAME = re.compile(r"(lumi|loomi)\b|\b(lumie|lumy|loomie|loomy|loomey)\b")


class WakeListener:
    def __init__(self, threads=2):
        self.custom = WAKEWORD_MODEL.exists()
        if self.custom:
            from faster_whisper import WhisperModel
            self.model = Model([str(WAKEWORD_MODEL)])
            self.checker = WhisperModel("tiny.en", compute_type="int8", cpu_threads=threads)
        else:
            print(f"No custom wake word model at {WAKEWORD_MODEL}, using stock wake words.")
            self.model = Model()
        self.names = list(self.model.models)
        self.recent = deque(maxlen=RECENT_BLOCKS)
        self.waiting = 0
        self.second_look = False
        self.ignoring = 0
        self.guesses = 0  # how often the detector asked for a check

    def hear(self, block):
        """Take the next block of microphone audio. Returns the wake word if it was just said."""
        self.recent.append(block)
        scores = self.model.predict(block)

        if self.waiting:
            self.waiting -= 1
            if self.waiting == 0:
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
        return None

    def is_lumi(self, blocks):
        audio = np.concatenate(list(self.recent)[-blocks:]).astype(np.float32) / 32768
        segments, _ = self.checker.transcribe(
            audio, language="en", beam_size=1, without_timestamps=True,
            condition_on_previous_text=False, hotwords="Lumi",
            temperature=0, max_new_tokens=16)  # one short attempt, or noise is slow to check
        return NAME.search(" ".join(s.text for s in segments).lower()) is not None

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

import numpy as np

from .whisper import load_whisper

class STT:
    def __init__(self, model_size="small"):
        print("Loading Whisper model...")
        self.model = load_whisper(model_size)

    def transcribe(self, audio):
        """audio: 16 kHz samples from the microphone."""
        segments, _ = self.model.transcribe(audio.astype(np.float32) / 32768, language="en")

        text = ""
        for segment in segments:
            text += segment.text

        return text.strip()
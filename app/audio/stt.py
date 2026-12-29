from .whisper import load_whisper

class STT:
    def __init__(self, model_size="small"):
        print("Loading Whisper model...")
        self.model = load_whisper(model_size)

    def transcribe(self, audio_path):
        segments, _ = self.model.transcribe(audio_path, language="en")

        text = ""
        for segment in segments:
            text += segment.text

        return text.strip()
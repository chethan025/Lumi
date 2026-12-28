from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Custom "Lumi" model. Until this file exists, the stock wake words are used.
WAKEWORD_MODEL = PROJECT_ROOT / "models" / "wakeword" / "lumi.onnx"

# How sure the detector must be before Whisper checks for "Lumi". Lower catches
# more, at the cost of more checks. training/train_wakeword.py suggests a value.
WAKEWORD_THRESHOLD = 0.16

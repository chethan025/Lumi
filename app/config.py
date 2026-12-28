from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Custom "Lumi" model. Until this file exists, the stock wake words are used.
WAKEWORD_MODEL = PROJECT_ROOT / "models" / "wakeword" / "lumi.onnx"

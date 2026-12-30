from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Custom "Lumi" model. Until this file exists, the stock wake words are used.
WAKEWORD_MODEL = PROJECT_ROOT / "models" / "wakeword" / "lumi.onnx"

# How sure the detector must be before Whisper checks for "Lumi". Lower catches
# more, at the cost of more checks. training/train_wakeword.py suggests a value.
WAKEWORD_THRESHOLD = 0.16

# Extra check trained on your own voice by training/train_voice.py. Skipped if the
# file is missing. Higher ignores more words like "gloomy", but misses "Lumi" more.
VOICE_MODEL = PROJECT_ROOT / "models" / "wakeword" / "my_voice.npz"
VOICE_THRESHOLD = 0.2

# City for "what's the weather?" when you don't name one, such as "Mysuru"
WEATHER_CITY = ""

# Lumi's voice. Any Kitten voice works, such as "Kiki" or "Bruno". New replies are slow
# to make, so each one is kept in VOICE_CACHE and played straight from there next time.
KITTEN_VOICE = "BoredTeenager"
KITTEN_PYTHON = PROJECT_ROOT / ".venv-tts" / "bin" / "python"
# Kitten built for the GPU. Without it, the much slower CPU version is used.
KITTEN_GPU = PROJECT_ROOT / ".kitten-gpu"
KITTEN_THREADS = 4  # 4 is only slightly faster, and much hotter
VOICE_CACHE = PROJECT_ROOT / "data" / "voice"

# Where "search for ..." looks, on Google. Empty means everywhere, like "google ..."
SEARCH_SITES = ["reddit.com", "wikipedia.org"]

# Kitten takes about as long as it talks, so Piper speaks anything longer than this many letters
LONG_REPLY = 120

# Timers, alarms and reminders, and GNOME's permission to type
ALERTS_FILE = PROJECT_ROOT / "data" / "memory" / "alerts.json"
LOCK_FILE = PROJECT_ROOT / "data" / "memory" / "lumi.lock"  # stops a second Lumi from starting
KEYBOARD_TOKEN = PROJECT_ROOT / "data" / "memory" / "keyboard_token"

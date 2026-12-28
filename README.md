# Lumi - AI Personal Assistant

Lumi is an open-source AI-powered personal assistant that interacts via voice commands. It features wake word detection, speech-to-text, text-to-speech, and a modular skill system for extensibility.

## Features

- **Wake Word Detection**: Say "Lumi", with or without anything before it. Uses OpenWakeWord, double-checked by Whisper.
- **Speech-to-Text**: Powered by Whisper (small model) for accurate transcription.
- **Text-to-Speech**: Uses ONNX models for natural speech synthesis.
- **Intent Routing**: Processes commands and routes to appropriate skills.
- **Skills**:
  - Time queries
  - Application launching
  - (Planned: Weather, System control, Screenshots)

## Installation

1. Clone the repository.
2. Create a virtual environment: `python -m venv .venv`
3. Activate: `source .venv/bin/activate`
4. Install dependencies: `pip install -r requirements.txt`
5. Download the voice: `python -m piper.download_voices en_US-hfc_female-medium --download-dir models/tts`

On Debian/Ubuntu, audio also needs these system packages: `sudo apt install libportaudio2 alsa-utils`

The Whisper model downloads automatically the first time you run Lumi.

### Wake word

Lumi wakes up to "Lumi", alone or after anything else ("Hey Lumi", "OK Lumi"). A small detector flags anything that might be "Lumi", then Whisper's tiny model checks it. The model lives in `models/wakeword/lumi.onnx`; without it, Lumi uses openWakeWord's stock wake words, such as "Alexa".

To adapt it to your voice, record yourself with `python record_positive.py`, then retrain (needs about 10 GB of disk, no GPU):

```
pip install -r training/requirements.txt
python training/train_wakeword.py download
python training/train_wakeword.py generate
python training/train_wakeword.py train
python training/train_wakeword.py evaluate
```

`train` prints a suggested `WAKEWORD_THRESHOLD` for `app/config.py`.

The model was trained partly on data licensed for non-commercial use only (openWakeWord's CC BY-NC-SA audio features and ESC-50), so check those licenses before using it commercially.

## Usage

Run the assistant from the project root: `python app/assistant.py`

It will listen for the wake word, then process voice commands.

## Project Structure

- `app/`: Main application
  - `assistant.py`: Main loop for wake word detection and command processing
  - `config.py`: Configuration (wake word model path)
  - `main.py`: Placeholder entry point
  - `audio/`: Audio processing modules
    - `mic.py`: Microphone handling
    - `stt.py`: Speech-to-text using Whisper
    - `tts.py`: Text-to-speech using ONNX
    - `listener.py`: Wake word detection
    - `wakeword.py`: Try the wake word on its own
  - `core/`: Core logic
    - `intent_parser.py`: Intent parsing
    - `response.py`: Response generation
    - `router.py`: Command routing to skills
    - `state.py`: State management
- `skills/`: Skill implementations
  - `time_skill.py`: Time queries
  - `app_launcher.py`: Application launching
- `utils/`: Utilities
  - `helpers.py`: Helper functions
  - `logger.py`: Logging
- `data/`: Data storage
  - `logs/`: Log files
  - `memory/`: Memory data
- `models/`: Pre-trained models
  - `tts/`: Text-to-speech models
  - `wakeword/`: Wake word models
- `training/`: Wake word training
- `training_dataset/`: Your own wake word recordings
- `docker/`: Docker configuration
- `requirements.txt`: Python dependencies
- `test_*.py`: Test scripts

## Contributing

Contributions are welcome! Please feel free to submit issues and pull requests. Add new skills in the `skills/` directory and update the router accordingly.

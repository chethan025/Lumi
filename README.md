# Lumi - AI Personal Assistant

Lumi is an open-source AI-powered personal assistant that interacts via voice commands. It features wake word detection, speech-to-text, text-to-speech, and a modular skill system for extensibility.

## Features

- **Wake Word Detection**: Uses OpenWakeWord. Responds to its stock wake words (such as "Alexa" or "Hey Jarvis") until you add a custom "Hey Lumi" model.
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

### Custom wake word

Train a "Hey Lumi" model with openWakeWord, export it as ONNX and save it as `models/wakeword/hey_lumi.onnx`. Lumi then listens for it instead of the stock wake words. The path is set in `app/config.py`.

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
    - `wakeword.py`: Wake word detection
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
- `training_data/`: Training data for wake word
- `docker/`: Docker configuration
- `requirements.txt`: Python dependencies
- `test_*.py`: Test scripts

## Contributing

Contributions are welcome! Please feel free to submit issues and pull requests. Add new skills in the `skills/` directory and update the router accordingly.

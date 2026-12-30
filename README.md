# Lumi - AI Personal Assistant

Lumi is an open-source AI-powered personal assistant that interacts via voice commands. It features wake word detection, speech-to-text, text-to-speech, and a modular skill system for extensibility.

## Features

- **Wake Word Detection**: Say "Lumi", with or without anything before it. Uses OpenWakeWord, double-checked by Whisper.
- **Speech-to-Text**: Whisper (small model), in English. Stops recording when you stop talking.
- **Text-to-Speech**: Kitten-TTS 2, with emotions, or Piper if Kitten isn't installed.
- **Greetings**: A chime and a random cheeky line when Lumi hears its name.
- **GPU support**: Uses an NVIDIA GPU if it can, otherwise the CPU.
- **Intent Routing**: Processes commands and routes to appropriate skills.
- **Your own words**: A small model, Lumi's brain, understands commands the patterns miss, such as "give me ten minutes for the pasta" or "it's way too loud". It also notices your tone: ask rudely and she sighs, ask nicely and she's sweet.
- **Small talk**: "tell me a joke", "I passed my exam!", "who made you?"
- **Skills**:
  - Time and date: "what time is it?"
  - Apps: "open Firefox"
  - Apps, and something to do in them: "open Spotify and play music", "open the browser and search for keyboards", "go to YouTube and play lofi", "open the terminal and run htop", "open Files and go to Downloads". The second part can also be another skill: "open Discord and turn the volume down"
  - Closing: "close Spotify", "kill Obsidian", "close this tab", "close this window", "close all tabs", "reopen the tab". **This doesn't ask first and doesn't save anything**: a program that hasn't quit after 3 seconds is forced to. It closes every window of that program, so "close the terminal" also stops whatever is running in your terminals. Tabs and "this window" mean whatever is in front, and the tab shortcuts are the browser's.
  - Volume and brightness: "set the volume to 50", "make it dimmer"
  - Music: "pause", "next song", "play Spotify". "Play music" opens Spotify if nothing else can play. "Play Daft Punk on Spotify" opens the search results, and you pick the song.
  - Weather: "what's the weather in Mysuru?" Set `WEATHER_CITY` in `app/config.py` to leave out the city.
  - Battery, screen lock and screenshots
  - Timers, alarms and reminders: "set a 10 minute pasta timer", "wake me up at 7", "remind me to call mom at 9 pm", "how much time is left?", "cancel my alarms". While it rings, just say "stop" or "snooze". They only ring while Lumi is running; it tells you what you missed when it starts.
  - Dictation: "start dictation", then talk. Say "new line" or "new paragraph" as you go, and "stop dictation" to finish. For one sentence: "type hello there"
  - Search: "search for mechanical keyboards" looks on Reddit and Wikipedia through Google. "Google ..." looks everywhere, and "search Reddit for ..." or "search YouTube for ..." picks the site. Change `SEARCH_SITES` in `app/config.py` for others.
  - Wikipedia: "who was Alan Turing?", "tell me about black holes"
  - wikiHow: "how do I boil an egg?" opens the wikiHow results
  - Random: "flip a coin", "roll two dice", "pick a number between 1 and 100", "choose between pizza and pasta", "ask the magic 8-ball"
  - Shutdown: "shut down". **This doesn't ask first**, but it only works as the whole command, so "shut down Firefox" only closes Firefox. It runs `~/.local/bin/fuck`, a personal script; change `shtdwn` in `app/skills/system_skill.py` to use your own.

The skills are written for Linux with GNOME. They use `wpctl`, `brightnessctl`, `playerctl`, `loginctl` and `xdg-open`.

## Installation

1. Clone the repository.
2. Create a virtual environment: `python -m venv .venv`
3. Activate: `source .venv/bin/activate`
4. Install dependencies: `pip install -r requirements.txt`
5. Download the voice: `python -m piper.download_voices en_US-hfc_female-medium --download-dir models/tts`

On Debian/Ubuntu, audio also needs these system packages: `sudo apt install libportaudio2 alsa-utils`

The Whisper model downloads automatically the first time you run Lumi.

Screenshots and dictation also need PyGObject, which is built during installation. On Fedora:

```
sudo dnf install gcc pkgconf-pkg-config python3-devel cairo-gobject-devel glib2-devel
pip install PyGObject
```

The first time you dictate, GNOME asks to let Lumi control the keyboard. Allow it, and it should be remembered. If typing isn't possible, "type ..." copies the text instead, which needs `wl-clipboard`.

### NVIDIA GPU (optional)

Whisper needs the CUDA 12 libraries, a large download:

```
pip install nvidia-cublas-cu12 "nvidia-cudnn-cu12==9.*"
```

Lumi prints `Whisper small: using GPU` at startup if it worked.

### Kitten voice (optional)

Without this, Lumi speaks with Piper, and plays only the chime when it hears its name. Kitten runs in its own environment, from the project root:

```
python -m venv .venv-tts
.venv-tts/bin/pip install kitten-tts-cpp==0.2.0 pyyaml --extra-index-url https://download.pytorch.org/whl/cpu
```

That runs on the CPU, where a new reply can take 10 to 35 seconds. The GPU version takes about 7 to 10 seconds on a GTX 1050 Ti, and needs about 2 GB of GPU memory together with Whisper. To build it on Fedora:

```
sudo dnf install cmake gcc-c++ patch glslc vulkan-headers vulkan-loader-devel spirv-headers-devel
tools/kitten-gpu/build.sh
```

Then record the greetings and fixed replies, so they play instantly:

```
cd app && python -m audio.prepare_voice
```

- Every new reply is saved in `data/voice/`, so it's only slow the first time.
- Change the voice with `KITTEN_VOICE` in `app/config.py`, the greetings in `app/core/greetings.py`, and everything else Lumi says in `app/core/replies.py`. Run `prepare_voice` again after any of them.
- The GPU build uses files in `.venv-tts`, so build it again if you move the project or delete that folder.
- Kitten's code is Apache 2.0, but its model has [its own license](https://huggingface.co/KittenML/kitten-tts-2/blob/main/LICENSE.md): free for personal use, with conditions for commercial use.

### Wake word

Lumi wakes up to "Lumi", alone or after anything else ("Hey Lumi", "OK Lumi"). A small detector flags anything that might be "Lumi", then Whisper checks it. The model lives in `models/wakeword/lumi.onnx`; without it, Lumi uses openWakeWord's stock wake words, such as "Alexa".

If words like "gloomy" wake Lumi, teach it your voice. Put at least 20 recordings of you saying "Lumi" in `training_dataset/wakeword/lumi/positive` (`python record_positive.py` helps), and at least 20 of similar words in `negative`, as 2-second, 16 kHz mono WAV files. Then:

```
pip install -r training/requirements.txt
python training/train_voice.py
```

This takes a few minutes and writes `models/wakeword/my_voice.npz`, which stays on your computer.

To retrain the detector itself (needs about 10 GB of disk, no GPU):

```
pip install -r training/requirements.txt
python training/train_wakeword.py download
python training/train_wakeword.py generate
python training/train_wakeword.py train
python training/train_wakeword.py evaluate
```

`train` prints a suggested `WAKEWORD_THRESHOLD` for `app/config.py`.

The model was trained partly on data licensed for non-commercial use only (openWakeWord's CC BY-NC-SA audio features and ESC-50), so check those licenses before using it commercially.

While something is ringing, Lumi also listens for "stop" and "snooze". That model, `models/wakeword/ears.onnx`, is a copy of `lumi.onnx` with a second small network for the two words. Delete it to go back to `lumi.onnx`. To retrain the two words:

```
python training/train_wakeword.py download
python training/train_wakeword.py generate
python training/train_wakeword.py train        # overwrites lumi.onnx; its features are needed below
python training/train_ears.py generate
python training/train_ears.py train
python training/train_ears.py evaluate
```

### Brain

`models/brain/` holds a text model that picks what you want and your tone. It runs on the CPU, takes a few milliseconds, and needs no setup. To teach it new phrases, add them to `training/brain_phrases.py`, then (about 15 minutes, no GPU):

```
pip install -r training/requirements.txt
python training/train_brain.py download
python training/train_brain.py train
python training/train_brain.py evaluate
```

It's based on [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) (Apache 2.0) and trained partly on [CLINC150](https://github.com/clinc/oos-eval) (CC BY 3.0), [Amazon MASSIVE](https://github.com/alexa/massive) (CC BY 4.0) and [GoEmotions](https://github.com/google-research/google-research/tree/master/goemotions) (Apache 2.0).

### Desktop app (optional)

```
tools/desktop/install.sh
```

This adds Lumi to your apps and starts it, without a window, when you log in. It needs GTK 4 and libadwaita, which come with GNOME (`sudo dnf install python3-gobject gtk4 libadwaita`). Run it again if you move the project. `tools/desktop/install.sh remove` takes it out again.

## Usage

Open Lumi from your apps, or run it in a terminal from the project root: `python app/assistant.py`. Only one can run at a time. Close it before running `prepare_voice`, because both need the GPU.

In the app, you can also type commands and turn the microphone off. Closing the window doesn't stop Lumi; choose Quit Lumi in the menu for that. Problems are written to `data/logs/lumi.log`.

Say "Lumi", then your command. You can talk over the greeting. If Lumi cuts you off, raise `PAUSE_SECONDS` in `app/assistant.py`.

## Project Structure

- `app/`: Main application
  - `assistant.py`: Main loop for wake word detection and command processing
  - `config.py`: Settings
  - `main.py`: Placeholder entry point
  - `audio/`: Audio processing modules
    - `mic.py`: Microphone handling
    - `stt.py`: Speech-to-text using Whisper
    - `whisper.py`: Loads Whisper on the GPU or CPU
    - `tts.py`: Text-to-speech using Kitten or Piper
    - `kitten_server.py`: Runs Kitten on the CPU
    - `prepare_voice.py`: Records the fixed replies ahead of time
    - `tone.py`: The chime and greeting
    - `listener.py`: Wake word detection
    - `wakeword.py`: Try the wake word on its own
  - `core/`: Core logic
    - `intent_parser.py`: Intent parsing
    - `greetings.py`: What Lumi says after the chime
    - `events.py`: Tells the desktop app what Lumi is doing
    - `alerts.py`: Saved timers, alarms and reminders
    - `when.py`: Understands times like "tomorrow at 7:30"
    - `keyboard.py`: Types into other windows
    - `brain.py`: Understands commands in your own words, and your tone
    - `replies.py`: Everything Lumi says, with its emotions and sounds
    - `router.py`: Command routing to skills
    - `state.py`: State management
  - `skills/`: Skill implementations
    - `time_skill.py`: Time and date
    - `app_launcher.py`: Application launching
    - `open_skill.py`: Opening an app and doing something in it
    - `close_skill.py`: Closing programs, windows and tabs
    - `music_skill.py`: Music and Spotify
    - `system_skill.py`: Volume, brightness, battery, lock and shutdown
    - `weather_skill.py`: Weather
    - `screenshot_skill.py`: Screenshots
    - `alert_skill.py`: Timers, alarms and reminders
    - `dictation_skill.py`: Typing what you say
    - `browser_skill.py`: Google searches and wikiHow
    - `wikipedia_skill.py`: Answers from Wikipedia
    - `random_skill.py`: Coins, dice and choices
  - `ui/`: Desktop app
    - `lumi_app.py`: The window, which starts the assistant
    - `face.py`: Lumi's face and its moods
  - `utils/`: Utilities
    - `helpers.py`: Helper functions
    - `logger.py`: Logging
- `data/`: Data storage
  - `logs/`: Log files
  - `memory/`: Saved timers, alarms and reminders, and the permission to type
  - `voice/`: Lumi's saved replies
- `models/`: Pre-trained models
  - `tts/`: Text-to-speech models
  - `wakeword/`: Wake word models
  - `brain/`: Lumi's brain
- `tools/kitten-gpu/`: Builds the GPU version of Kitten
- `tools/desktop/`: Installs the desktop app
- `training/`: Wake word and brain training
- `training_dataset/`: Your own wake word recordings
- `docker/`: Docker configuration
- `requirements.txt`: Python dependencies
- `test_*.py`: Test scripts

## Design decisions

Notes for Claude, or anyone else changing Lumi, from the work done on 29 December 2026. Timings are from a laptop with an 8th-gen Intel i5 and a 4 GB GTX 1050 Ti.

**What a cloud session doesn't have.** There's no microphone, speakers or GPU, and Git ignores these: voice recordings (`training_dataset/`), `my_voice.npz`, Lumi's saved replies (`data/voice/`), `.venv-tts/` and `.kitten-gpu/`. Without them Lumi falls back to the CPU, Piper and a plain chime, so that isn't a bug. Timings and sound quality can only be checked on the laptop.

### Whisper
- **GPU first, then CPU** (`whisper.py`). Missing CUDA libraries only cause an error once Whisper processes audio, so it transcribes a second of silence at startup before trusting the GPU. The `small` model took 0.6 s on the GPU and 5.6 s on the CPU.
- **English is set explicitly.** Whisper guessed other languages for English commands.
- **Imports in `stt.py` are relative**, so it works from both `app/` and the project root.

### Wake word
- **Three checks**: a sensitive detector, a classifier trained on the owner's voice (`my_voice.npz`), then Whisper looking for the name.
- **Whisper is told to expect only "Lumi".** Adding "gloomy" and similar words to that hint was tried and rejected: it missed far more real "Lumi"s.
- **`small` replaced `tiny.en`** for this check on the GPU. On the owner's recordings, "Lumi" got through 89% of the time instead of 84%, and wrong wake-ups fell from 9% to 6%.
- **Known problem: "bloomy" still often wakes Lumi.** Whisper itself writes it as "Lumi". More recordings of the owner saying "bloomy" are the next thing to try.

### Listening
- **Recording ends after 0.8 s without speech**, using the Silero detector that comes with faster-whisper, and after 12 s at most.
- **The chime and greeting don't pause recording**, so "Lumi, open Firefox" works in one breath. The microphone hears the greeting too, so `without_greeting` removes it from the command. Greetings must not contain words that trigger a skill.

- **The two seconds before Lumi wakes are transcribed too** (`transcribe_command`), then everything up to "Lumi" is removed. Without them, "Lumi, search for..." lost "search", because Lumi was still checking its name.

### Voice
- **Kitten-TTS 2 was chosen for its emotion tags.** The voice is `BoredTeenager`.
- **It runs through a patched C++ version.** The official GPU version needs about 8 GB. The C++ one was CPU-only, so `tools/kitten-gpu` adds Vulkan and converts the weights without loss.
- **`GGML_VK_DISABLE_INTEGER_DOT_PRODUCT=1` must stay.** Without it, the GTX 1050 Ti returns invalid numbers and Kitten crashes.
- **Quality was chosen over speed**: the `default` decoder, the `stable` preset and the voice sample. The `student_w4` decoder with `--no-reference` takes 3 to 6 s instead of 7 to 10 s, but the owner found it robotic. The CPU backup still uses those faster settings.
- **Every reply has an emotion, and most have a sound and emphasis too**, by the owner's choice. Kitten allows one emotion per take, so variety comes from several takes. `say` picks a random one, but only from the recorded ones if there are any. `plain` removes the tags for the screen and Piper.
- **Every reply is saved and reused**, because new ones are slow. The file name comes from the text and its tags, so rewording a reply means recording it again. After changing quality settings, move the old recordings out of `data/voice/`, or they'll still be played.
- **Piper reads long replies** (over `LONG_REPLY` letters), such as Wikipedia's. Kitten would take about as long as the reply itself.
- **Long pauses are cut** (`shorten_pauses`). Kitten adds up to a second of silence at commas and at the start.
- **If Kitten fails**, or takes over 90 seconds for a reply, Piper speaks that reply and Lumi switches to the next version: GPU, then CPU, then only Piper. While Kitten is still loading after 60 seconds, Piper speaks but Kitten keeps loading.
- **Kitten only runs when there's a new reply to make**, by the owner's choice, and stops after `KITTEN_IDLE_MINUTES` without one. It uses 1.4 GB of the GPU, and Whisper 0.6 GB. The first new reply after that waits about 15 seconds longer. If the GPU is full, the CPU version is used until Kitten next stops, then the GPU is tried again.
- **The wake word and brain run on the CPU.** On the GTX 1050 Ti (30 December 2026) the GPU saved 3 ms per 80 ms of audio and nothing for the brain, but took 216 MB and kept the card at full clock speed while idle. It also needs onnxruntime-gpu 1.26 with cuDNN 9.10, as newer ones no longer support this card.
- **Cloud speech was considered and not used.** No GPU option was found on Vercel. Kitten's own API is the simplest choice if this is ever needed.

### Brain and ears
- **Two models, by the owner's choice**: one for sound, one for text. They run at different times, and either can be retrained without risking the other.
- **The "Lumi" network inside `ears.onnx` is unchanged**, so its scores, threshold and `my_voice.npz` stay valid. Only the new part was trained.
- **"Stop" and "snooze" only count while ringing**, and Whisper confirms them. The detector alone, set strict enough, missed about 3 in 10. Whisper is told to expect the two words, or it writes "it's news" for "snooze", but then it also hears them in Lumi's own chimes. `NOT_SPEECH` stops that, so Lumi can't switch off her own alarm. It was tuned with `tiny.en`; the laptop uses `small`.
- **The patterns come first**, so everything that worked before still does. The brain only steps in when nothing matches, and in the two cases in `knows_better`.
- **The brain picks from a list.** The skills still find times and names in the text. `MEANINGS` in `router.py` turns your words into something their patterns understand.
- **It never shuts the computer down.** "Turn off my laptop" gets a hint to say "shut down" instead.
- **Your tone only picks between the takes of a reply** (`MOODS` in `brain.py`). A reply with one take always sounds the same.
- **"I don't see the point in being alive" is read as a meaning-of-life question.** The owner chose to leave this as it is. Clearer statements get a serious reply, without jokes.
- **"cannot" covers things Lumi can't do.** To add a language model for real conversation later, send it `cannot` and the `talk_` intents.

### Skills
- **The router is a list of patterns**, and the first match wins. A skill returns what to say, or `(what to say, function to run afterwards)`. Shutdown uses the second form so Lumi can finish speaking first.
- **Shell aliases don't work from Python**, so shutdown runs the script behind the alias.
- **Shutdown doesn't ask "Are you sure?"**, by the owner's choice. Instead, the pattern must match the whole command.
- **Volume and brightness never guess a direction.** They used to go up when the command was unclear, even for "turn off the volume".
- **Never run the shutdown skill in a test.** Replace `subprocess.Popen` first.
- **Nothing new runs in the background.** The owner left OpenVoiceOS because it was heavy, so the main loop checks for due alerts between blocks of audio. That means an alert waits until a command or dictation is finished.
- **wikiHow and Google results are opened, not read out.** wikiHow blocks its API and forbids automated use, so don't scrape it.
- **Wikipedia is the last pattern**, because "what is..." fits almost anything. New skills go above it.
- **Skills where anything can follow go first**, or "remind me to open the window" would open an app.
- **Terminal commands wait for Enter**, because a misheard one could delete something. Only the harmless ones in `RUN_NOW` (`open_skill.py`) run straight away.
- **"Open Firefox and shut down" only opens Firefox**, because a shutdown has to be the whole command.
- **Closing kills the program without checks**, by the owner's choice. `pkill` only matches whole names, so "close the door" does nothing.
- **Tabs and "this window" are closed with key presses**, because GNOME on Wayland doesn't let programs see other windows. So Lumi can't find a tab by its name.
- **A skill can return `None`** to let the next pattern try: "kill the music" pauses it, as no program is called "music".
- **Spotify ignores "play" while it's loading**, so Lumi keeps asking for up to 25 seconds, after she has spoken.
- **Dictation types through the desktop portal**, because GNOME on Wayland blocks other tools.
- **Screenshots go through the desktop portal**, because GNOME on Wayland blocks other tools.

### Desktop app
- **The window and the assistant are separate processes**, so a problem in one can't freeze the other. They exchange lines of JSON (`core/events.py`). The assistant stops when the window's process does, so it can't keep listening unseen.
- **The window uses the system Python**, which has GTK. It runs the assistant with `.venv` if openWakeWord is installed there, otherwise with the system Python, as on the owner's laptop.
- **Lumi's face follows the reply's `[emotion]`.** A new emotion needs a row in `MOODS` in `face.py`.
- **She keeps her expression for 3 seconds after speaking** (`HOLD_SECONDS`), by the owner's choice. She can already hear her name during that time.
- **The top bar shows Kitten's state**: asleep (not loaded), waking up, working, idle (loaded) or backup TTS (Piper). `tts.py` sends it as the `voice` event.
- **The face only redraws while something moves**, apart from a blink every few seconds, so an idle window costs very little and a closed one almost nothing.

### Ideas not done yet
- Record hours and minutes separately, so the time plays instantly
- Pause music while listening, since singing counts as speech
- Repeating alarms, such as every weekday

## Contributing

Contributions are welcome! Please feel free to submit issues and pull requests. To add a skill, write a function in `app/skills/` that takes the command text and returns what Lumi should say, then add it to `SKILLS` in `app/core/router.py`.

import json
import os
import select
import subprocess
import time
from pathlib import Path

import numpy as np
import soundfile as sf

from config import KITTEN_GPU, KITTEN_IDLE_MINUTES, KITTEN_PYTHON, KITTEN_THREADS, KITTEN_VOICE, LONG_REPLY
from core.events import tell
from core.replies import emotion, plain, recording

MODEL_PATH = "models/tts/en_US-hfc_female-medium.onnx"

# Ways to run Kitten, best first. Both take the same jobs and give the same answers.
KITTEN_VERSIONS = [
    ("GPU", KITTEN_GPU / "kitten-tts", [
        "--serve", "--offline", "--model", KITTEN_GPU / "model-q4_0.gguf", "--gpu-layers", "99",
        # The best quality. The "student_w4" decoder and "--no-reference" are faster, but sound robotic.
        "--decoder", "default", "--voice", KITTEN_VOICE, "--preset", "stable", "--threads", str(KITTEN_THREADS)]),
    ("CPU", KITTEN_PYTHON, [
        Path(__file__).with_name("kitten_server.py"), KITTEN_VOICE, str(KITTEN_THREADS)]),
]

# The GTX 10 series gives wrong numbers with this feature on, which crashes Kitten
KITTEN_ENV = {**os.environ, "GGML_VK_DISABLE_INTEGER_DOT_PRODUCT": "1"}

MAX_PAUSE = 0.16  # seconds of silence between words
QUIET = 0.015  # anything softer counts as silence

LOAD_SECONDS = 60  # after this, Piper speaks until Kitten has loaded
REPLY_SECONDS = 90  # a reply that takes longer means Kitten is stuck

kitten = None  # only runs while there are new replies to make, because it fills a third of the GPU's memory
version = 0  # which of KITTEN_VERSIONS to use

def start_kitten():
    """Start loading the best version of Kitten that hasn't failed yet, in the background."""
    global kitten, version
    kitten = None
    while version < len(KITTEN_VERSIONS):
        name, program, options = KITTEN_VERSIONS[version]
        if program.exists():
            print(f"Kitten voice: using {name}")
            kitten = subprocess.Popen(
                [program, *options], env=KITTEN_ENV, text=True,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            kitten.ready = False
            kitten.started = kitten.used = time.monotonic()
            tell("voice", state="waking")
            return
        version += 1
    print("Kitten isn't available, using Piper.")
    tell("voice", state="unavailable")

def try_next_kitten():
    global version
    version += 1
    start_kitten()

def tend_kitten():
    """Called often while nothing is happening. Frees the memory once there have been no new replies for a while.
    The next one loads Kitten again."""
    global kitten, version
    if kitten and not kitten.ready:  # Piper may have spoken while it was loading
        answer = kitten_answer(0)
        if answer == "ready":
            kitten.ready = True
            tell("voice", state="idle")
        elif answer is not None:
            kitten.kill()
            kitten.wait()
            try_next_kitten()
    if kitten and time.monotonic() - kitten.used > KITTEN_IDLE_MINUTES * 60:
        kitten.kill()
        kitten.wait()
        kitten = None
        version = 0  # if the GPU was full, it may not be next time
        print("Kitten unloaded.")
        tell("voice", state="asleep")

def kitten_answer(seconds=None):
    """Kitten's next answer, "" if it stopped, or None if nothing came in time. No limit by default."""
    if not select.select([kitten.stdout], [], [], seconds)[0]:
        return None
    return kitten.stdout.readline().strip()

def wait_for_kitten():
    """Wait for Kitten to load, however long that takes. The first time, it downloads its model."""
    while kitten and not kitten.ready:
        kitten.ready = kitten_answer() == "ready"
        if not kitten.ready:
            try_next_kitten()

def shorten_pauses(path):
    """Cut long pauses at commas and full stops, and the silence at the start and end."""
    audio, rate = sf.read(path, dtype="float32")
    size = rate // 100  # 10 ms at a time
    frames = audio[:len(audio) // size * size].reshape(-1, size)
    loud = np.flatnonzero(np.abs(frames).max(axis=1) > QUIET)
    if len(loud) == 0:
        return
    edge = int(MAX_PAUSE * 100 / 2)  # how much silence to leave next to speech
    keep = np.zeros(len(frames), bool)
    for i in loud:
        keep[max(0, i - edge):i + edge + 1] = True
    part = f"{path}.part"
    sf.write(part, frames[keep].flatten(), rate, format="WAV", subtype="PCM_16")
    os.replace(part, path)

def kitten_audio(text):
    """The reply as a sound file, or None if Kitten can't make it. Each reply is only made once."""
    return kitten_make(text, recording(text))

def kitten_make(text, path):
    """Save the text, which may start with an [emotion], as a sound file unless it's already there."""
    if path.exists():
        return path
    if kitten is None:
        start_kitten()
    if kitten is None:
        return None

    kitten.used = time.monotonic()
    path.parent.mkdir(parents=True, exist_ok=True)
    print("Preparing the voice, a new reply takes a while...")
    try:
        if not kitten.ready:
            answer = kitten_answer(max(0, kitten.started + LOAD_SECONDS - time.monotonic()))
            if answer is None:
                print("Kitten is still loading, using Piper for this reply.")
                return None
            kitten.ready = answer == "ready"
            if not kitten.ready:
                raise OSError("Kitten couldn't load")
        tell("voice", state="working")
        kitten.stdin.write(json.dumps({"text": text, "path": str(path)}) + "\n")
        kitten.stdin.flush()
        answer = kitten_answer(REPLY_SECONDS)
    except OSError:
        answer = ""
    if not answer:
        print("Kitten stopped working, using Piper for this reply.")
        kitten.kill()  # it may be stuck rather than gone
        kitten.wait()
        try_next_kitten()
    else:
        kitten.used = time.monotonic()
        tell("voice", state="idle")
    if answer != "done":
        return None
    shorten_pauses(path)
    return path

def speak(text: str):
    """text may have Kitten's [emotion], <sound> and (((emphasis))) tags, see core/replies.py."""
    try:
        audio = kitten_audio(text) if len(plain(text)) <= LONG_REPLY else None
        tell("speaking", text=plain(text), emotion=emotion(text))
        if audio:
            subprocess.run(["aplay", "-q", audio])
        else:
            speak_with_piper(plain(text))
    except Exception as e:
        print(f"TTS Error: {e}")
    tell("spoke")

def speak_with_piper(text):
    command = [
        "piper",
        "--model", MODEL_PATH,
        "--output-raw"
    ]

    process = subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE
    )

    # Send text to Piper
    audio, _ = process.communicate(input=text.encode())

    # Play audio using aplay
    player = subprocess.Popen(
        ["aplay", "-r", "22050", "-f", "S16_LE", "-t", "raw", "-"],
        stdin=subprocess.PIPE
    )

    player.communicate(audio)

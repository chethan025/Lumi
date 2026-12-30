"""Types what you say into whatever window is focused."""
import re
import subprocess

from core.keyboard import Keyboard

STOP = re.compile(r"^\W*(stop|end|finish|quit)( the)? (dictation|dictating|typing)\W*$", re.IGNORECASE)
COMMANDS = [(r"\W*\bnew paragraph\b\W*", "\n\n"), (r"\W*\bnew line\b\W*", "\n")]

# The assistant fills this in: listens for one sentence, and returns "" if nobody spoke
hear = None

keyboard = Keyboard()

def copy(text):
    try:
        return subprocess.run(["wl-copy"], input=text.encode(), timeout=5).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False

def with_commands(text):
    for pattern, typed in COMMANDS:
        text = re.sub(pattern, typed, text, flags=re.IGNORECASE)
    return text

def type_text(text):
    """ "type hello there" """
    text = with_commands(re.sub(r"^\W*(please )?(type|write down|write)\b[\s,:]*", "", text, flags=re.IGNORECASE))
    if not text.strip():
        return start_dictation(text)
    if keyboard.type(text):
        return "Done"
    return "I can't type here, so I copied it. Press Control V." if copy(text) else "I couldn't type that."

def start_dictation(text):
    if not keyboard.connect():
        return "I can't type on this computer. See the read me."
    return "Go ahead, I'm typing. Say stop dictation to finish.", dictate

def dictate():
    while True:
        sentence = hear()
        if not sentence or STOP.match(sentence):
            return
        print(f"Typing: {sentence}")
        if not keyboard.type(with_commands(sentence + " ")):
            return

"""Closes programs, windows and tabs. It never asks first, so unsaved work can be lost."""
import os
import re
import time

from core.replies import say
from skills.app_launcher import APPS
from skills.browser_skill import PLACE
from skills.dictation_skill import keyboard
from skills.system_skill import run

# Process names, where they differ from what you'd say. Linux cuts them to 15 letters.
PROCESSES = {
    "the terminal": "kitty", "VS Code": "code", "Files": "nautilus",
    "Calculator": "gnome-calculato", "Settings": "gnome-control-c",
}
OTHER_NAMES = {"edge": "msedge", "microsoft edge": "msedge", "zen browser": "zen", "vs codium": "codium"}
FORCE_AFTER = 3  # seconds to quit normally before it's forced

CONTROL, SHIFT, ALT, F4 = 0xFFE3, 0xFFE1, 0xFFE9, 0xFFC1
THIS = r"((the|this|that|my|current|active)\s+)*"
KEYS = [
    (r"\b(reopen|bring back|restore)\b.*\btab\b", (CONTROL, SHIFT, ord("t"))),
    (r"\b(all|every)\b.*\btabs?\b", (CONTROL, SHIFT, ord("w"))),
    (rf"^\W*{THIS}tab\b", (CONTROL, ord("w"))),
    (rf"^\W*({THIS}(window|app|application|program)|it|this|that)\W*$", (ALT, F4)),
]
VERB = r"(force )?(close|quit|exit|kill|terminate|shut ?down)( (down|out of))?"
CLOSING = re.compile(rf"^\W*((please|can you|could you|would you|hey|okay|now|just)\b\W*)*({VERB}|reopen|bring back|restore)\s+(?P<what>.+)")
EXTRA = r"\b(the|my|this|that|app|application|program|process|window|browser|for me|please|now|right now)\b"

def find(process, *command):
    """Returns True if it was running. -x matches whole names only, -u only your own programs."""
    return run(*command, "-i", "-x", "-u", str(os.getuid()), process)

def force(processes):
    def finish():
        give_up = time.monotonic() + FORCE_AFTER
        while any(find(name, "pgrep") for name in processes):
            if time.monotonic() > give_up:
                for name in processes:
                    find(name, "pkill", "-KILL")
                return
            time.sleep(0.3)
    return finish

def close(text):
    """ "close Spotify", "kill Obsidian", "close this tab". Returns None if it isn't about something that's open,
    so "kill the music" can mean something else."""
    found = CLOSING.match(text.strip(" .?!"))
    return close_what(found["what"], text) if found else None

def close_what(what, text):
    for pattern, keys in KEYS:
        if re.search(pattern, text if "reopen" in pattern else what):
            if not keyboard.press(*keys):
                return say("type_setup")
            return say("typed" if "reopen" in pattern else "closed")
    if re.search(rf"\btabs?\b|^\W*(the )?({PLACE})\W*$", what):
        return say("which_tab")

    known = [name for pattern, name, _ in APPS if re.search(rf"\b({pattern})\b", what)]
    if known:
        names = [PROCESSES.get(name, name.lower()) for name in known]
    else:  # any other program, by its exact name: "mission center" is also "missioncenter" and "mission-center"
        name = re.sub(r"\s+", " ", re.sub(EXTRA, " ", what)).strip(" ,.")
        names = [OTHER_NAMES.get(name) or r"[ _-]?".join(map(re.escape, re.findall(r"\w+", name)))]
    closed = [name for name in names if name and find(name, "pkill")]
    if closed:
        return say("closed"), force(closed)
    return say("not_open") if known else None

def close_meant(text):
    """When the brain understood it, without a pattern: "get rid of Spotify", "I'm done with this tab"."""
    if re.search(r"\b(don't|do not|never) (close|quit|exit|kill|shut|end|stop|get rid)\b|\b(uninstall|minimi[sz]e)\b", text):
        return say("talk_cannot")
    window = re.search(rf"\b{THIS}(tab|window|app|application|program)\b", text)
    known = any(re.search(rf"\b({pattern})\b", text) for pattern, _, _ in APPS)
    return close(text) or (close_what(text, text) if known else close_what(window[0], text) if window else say("not_open"))

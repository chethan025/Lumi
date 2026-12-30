"""Opens an app and does something in it: "open the terminal and run htop"."""
import re
from pathlib import Path

from core.replies import say
from skills.app_launcher import APPS, launch
from skills.browser_skill import PLACE, SITES, search
from skills.music_skill import find_on_spotify, play_on

# These run straight away. Anything else is typed in and waits for you to press Enter,
# because a misheard command could do damage. Updating still asks for your password.
RUN_NOW = [
    (r"h ?top", "htop"),
    (r"nvidia[ -]?smi|gpu( status| usage)?", "nvidia-smi"),
    (r"git status", "git status"),
    (r"docker ps", "docker ps"),
    (r"ls|list( the| my)? files", "ls"),
    (r"(claude|cloud)( code)?", "claude"),
    (r"(check for )?(system )?updates?|(update|upgrade) (the |my )?(system|computer|laptop|packages|fedora)", "sudo dnf upgrade"),
]
RUN = 'eval "$1"; exec bash'
WAIT_FOR_ENTER = 'read -erp "Press Enter to run: " -i "$1" line && eval "$line"; exec bash'
FOLDERS = "downloads|documents|pictures|videos|music|desktop"

APP = "|".join(pattern for pattern, _, _ in APPS)
OPENING = re.compile(
    r"^\W*((please|can you|could you|would you|hey|okay|now)\b\W*)*(open|launch|start|fire up|bring up|pull up|go to|visit)( up)?\s+"
    rf"((the|my|a|an|new)\s+)*((?P<app>{APP})|(?P<place>{PLACE}))\b(?P<rest>.*)")
# What separates the app from what to do in it. People often leave out the "and" before these verbs.
AND = re.compile(
    r"^(\s+(app|application|browser|window|website|for me|please|now)\b)*"
    r"(\s*[,.;]\s*|\s+(and|then|to)\b|\s+(?=(play|search|google|look up|run|execute|go to)\b))+\s*((please|also|then)\s+)*(?P<task>\w.*)")

def split(text):
    """The app's pattern in APPS or None, the website or None, and what to do there or ""."""
    found = OPENING.match(text.strip(" .?!"))
    task = AND.match(found["rest"])
    app = next((name for pattern, name, _ in APPS if found["app"] and re.fullmatch(pattern, found["app"])), None)
    return app, found["place"], task["task"] if task else ""

def do_inside(app, place, task):
    """Returns what to say, or None if the task has nothing to do with this app."""
    found = re.match(r"(search|find|look up|look for|google)\b(\s+for\b)?\s*(?P<topic>.+)", task)
    if place:
        site = place.replace(" ", "")
        found = found or re.match(r"(play|watch)\b\s*(?P<topic>.+)", task)
        return search(f"search {site} for {found['topic']}") if found and site in SITES else None
    if app == "Spotify":
        if found:
            return find_on_spotify(found["topic"])
        return play_on(task, show=True) if re.match(r"(play|resume|start|put on|turn on)\b", task) else None
    if app == "Firefox":
        return search(task if task.startswith("google") else f"search for {found['topic']}") if found else None
    if app == "the terminal":
        return run_in_terminal(task)
    if app == "Files":
        folder = re.search(rf"\b({FOLDERS})\b", task)
        if folder and launch(["nautilus", str(Path.home() / folder[1].capitalize())]):
            return say("opening", app=app)
    return None

def run_in_terminal(task):
    asked = re.match(r"(run|execute|type|enter|do)\b\s*(the command\b)?\s*(?P<command>.+)", task)
    wanted = asked["command"] if asked else task
    command = next((command for pattern, command in RUN_NOW if re.fullmatch(pattern, wanted)), None)
    if not (command or asked):
        return None
    # The command is passed separately, so nothing in it runs before you see it
    if not launch(["kitty", "bash", "-ic", RUN if command else WAIT_FOR_ENTER, "lumi", command or wanted]):
        return say("app_missing", app="the terminal")
    return say("opening", app="the terminal") if command else say("command_ready")

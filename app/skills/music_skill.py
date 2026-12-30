import re
import subprocess
import time
from urllib.parse import quote

from core.replies import say
from skills.app_launcher import launch
from skills.browser_skill import search
from skills.system_skill import run

START_SECONDS = 25  # how long Spotify may take to open
# What's left of "play some music on Spotify" without these is a song or artist
NOT_A_SONG = (r"\b(play|playing|put on|start|resume|turn on|on|in|from|with|using|the|my|a|some|any|me|it|please|now|app|and|"
              r"music|songs?|something|anything|tunes?|tracks?|spotify|you ?tube)\b")

def control_media(text):
    if re.search(r"\b(next|skip)\b", text):
        action, reply = "next", "next_track"
    elif "previous" in text:
        action, reply = "previous", "previous_track"
    elif "pause" in text:
        action, reply = "pause", "paused"
    else:
        action, reply = "play", "playing"
    if run("playerctl", action):
        return say(reply)
    return play_spotify() if action == "play" else say("nothing_playing")

def play_on(text, show=False):
    """ "play Spotify", "play some jazz on YouTube". `show` brings up Spotify's window even if it's running."""
    song = re.sub(r"\W+", " ", re.sub(NOT_A_SONG, " ", text.replace("'", ""))).strip()
    if re.search(r"\byou ?tube\b", text):
        return search(f"search youtube for {song or 'music'}")
    return find_on_spotify(song) if song else play_spotify(show)

def find_on_spotify(song):
    """Spotify only lets its own apps start a song by name, so this opens the results."""
    if not launch(["spotify", f"spotify:search:{quote(song)}"]):
        return say("app_missing", app="Spotify")
    return say("page_opened")

def play_spotify(show=False):
    playing = run("playerctl", "--player=spotify", "play")
    if (show or not playing) and not launch(["spotify"]):
        return say("app_missing", app="Spotify")
    return say("playing") if playing else (say("opening", app="Spotify"), play_when_open)

def play_when_open():
    """Spotify ignores "play" until it has loaded, so keep asking until it plays."""
    give_up = time.monotonic() + START_SECONDS
    while time.monotonic() < give_up:
        if run("playerctl", "--player=spotify", "play"):
            time.sleep(1)
            status = subprocess.run(["playerctl", "--player=spotify", "status"], capture_output=True, text=True)
            if status.stdout.strip() == "Playing":
                return
        time.sleep(0.5)
    print("Spotify opened, but didn't start playing.")

import re
import subprocess
from pathlib import Path

SPEAKER = "@DEFAULT_AUDIO_SINK@"
STEP = 10  # percent

def run(*command):
    """Returns True if the command worked."""
    try:
        return subprocess.run(command, capture_output=True, timeout=5).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False

def level_from(text, minimum=0):
    """"50" from "set the volume to 50%", as a number from minimum to 100."""
    number = re.search(r"\d+", text)
    return max(minimum, min(100, int(number.group()))) if number else None

def direction_from(text):
    """"-" for down, "+" for up, or None if the command doesn't say."""
    if re.search(r"\b(down|lower|decrease|reduce|quieter|dimmer|less)\b", text):
        return "-"
    if re.search(r"\b(up|raise|increase|higher|louder|brighter|more)\b", text):
        return "+"
    return None

def change_volume(text):
    if re.search(r"\bunmute\b|\bmute off\b|\boff mute\b|\bturn on\b|\bvolume on\W*$", text):
        return "Sound is on" if run("wpctl", "set-mute", SPEAKER, "0") else "I couldn't unmute."
    if re.search(r"\bmute\b|\boff\b", text):
        return "Muted" if run("wpctl", "set-mute", SPEAKER, "1") else "I couldn't mute."

    level = level_from(text)
    # "turn it down by 20" is a change, "set it to 20" is a level
    by = re.search(r"\bby\b", text)
    if level is not None and not by:
        change, reply = f"{level}%", f"Volume set to {level} percent"
    else:
        direction = direction_from(text)
        if direction is None:
            return "Should the volume go up or down?"
        change, reply = f"{level or STEP}%{direction}", "Volume down" if direction == "-" else "Volume up"

    # -l 1.0 stops it going past 100 percent
    return reply if run("wpctl", "set-volume", "-l", "1.0", SPEAKER, change) else "I couldn't change the volume."

def change_brightness(text):
    level = level_from(text, minimum=5)  # never fully dark
    by = re.search(r"\bby\b", text)
    if level is not None and not by:
        change, reply = f"{level}%", f"Brightness set to {level} percent"
    else:
        direction = direction_from(text)
        if direction is None:
            return "Should the brightness go up or down?"
        change, reply = f"{level or STEP}%{direction}", "Dimmer" if direction == "-" else "Brighter"

    return reply if run("brightnessctl", "--min-value=1000", "set", change) else "I couldn't change the brightness."

def get_battery(text):
    for battery in Path("/sys/class/power_supply").glob("BAT*"):
        level = (battery / "capacity").read_text().strip()
        charging = (battery / "status").read_text().strip() == "Charging"
        return f"The battery is at {level} percent" + (" and charging" if charging else "")
    return "I couldn't find a battery."

def lock_screen(text):
    return "Locking the screen" if run("loginctl", "lock-session") else "I couldn't lock the screen."

def shtdwn(text):
    # The file behind your "fuckoff" alias. Aliases only exist inside a terminal.
    command = Path.home() / ".local" / "bin" / "fuck"
    if not command.exists():
        return "I couldn't shut down."

    def shut_down():
        subprocess.Popen([command], start_new_session=True)

    # Lumi speaks first, then runs shut_down
    return "Shutting down, Go Fuck Yourself!!", shut_down

def control_media(text):
    if re.search(r"\b(next|skip)\b", text):
        action, reply = "next", "Next track"
    elif "previous" in text:
        action, reply = "previous", "Previous track"
    elif "pause" in text:
        action, reply = "pause", "Paused"
    else:
        action, reply = "play", "Playing"
    return reply if run("playerctl", action) else "Nothing is playing. Open a music app first."

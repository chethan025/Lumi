import re

from skills.app_launcher import open_app
from skills.screenshot_skill import take_screenshot
from skills.system_skill import change_brightness, change_volume, control_media, get_battery, lock_screen, shtdwn
from skills.time_skill import get_date, get_time
from skills.weather_skill import get_weather

# The first pattern found in the command decides the skill. Each skill gets the
# command text and returns what Lumi should say, or (what to say, a function to
# run after saying it). \b matches whole words, so
# "timer" isn't mistaken for "time".
SKILLS = [
    (r"\bscreen ?shot\b", take_screenshot),
    (r"\b(open|launch)\b", open_app),
    (r"\b(weather|temperature|raining|forecast)\b", get_weather),
    (r"\b(volume|mute|unmute|louder|quieter)\b", change_volume),
    (r"\b(brightness|brighter|dimmer)\b", change_brightness),
    (r"\bbattery\b", get_battery),
    (r"\block\b.*\b(screen|computer|laptop)\b", lock_screen),
    (r"\b(play|pause|resume|(next|previous|skip)\b.*\b(song|track|music))\b", control_media),
    (r"\bwhat day\b|\bdate\b", get_date),
    (r"\btime\b", get_time),
    # Not when you say "don't shut down"
    (r"^(?!.*\b(don't|do not|cancel)\b).*\b(fuck ?off|shut ?down)\b", shtdwn),
]

def route_command(text: str):
    """Returns what to say, and a function to run afterwards or None."""
    text = text.lower()

    for pattern, skill in SKILLS:
        if re.search(pattern, text):
            result = skill(text)
            return result if isinstance(result, tuple) else (result, None)

    return "Sorry, I didn't understand that.", None

import re

from skills.time_skill import get_time
from skills.app_launcher import open_app

def route_command(text: str):
    text = text.lower()

    # Match whole words, so "timer" isn't mistaken for "time"

    # TIME
    if re.search(r"\btime\b", text):
        return get_time()

    # OPEN APPS
    if re.search(r"\bopen\b", text):
        return open_app(text)

    return "Sorry, I didn't understand that."

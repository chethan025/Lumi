import re
from skills.time_skill import get_time
from skills.app_launcher import open_app

def extract_app_name(text):
    patterns = [
        r"open (.+)",
        r"launch (.+)",
        r"start (.+)"
    ]

    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(1).strip()

    return None


def route_command(text: str):
    text = text.lower()

    # TIME
    if any(word in text for word in ["time", "clock"]):
        return get_time()

    # OPEN APP
    app_name = extract_app_name(text)
    if app_name:
        return open_app(app_name)

    return "I didn't understand that command."
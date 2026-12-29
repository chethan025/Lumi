import json
import re
from urllib.parse import urlencode
from urllib.request import urlopen

from config import WEATHER_CITY

# Weather codes from open-meteo.com, which is free and needs no key
CONDITIONS = [
    (0, "clear"), (2, "partly cloudy"), (3, "cloudy"), (48, "foggy"), (57, "drizzling"),
    (67, "raining"), (77, "snowing"), (82, "raining"), (86, "snowing"), (99, "stormy"),
]

def fetch(url, **options):
    with urlopen(f"{url}?{urlencode(options)}", timeout=6) as reply:
        return json.load(reply)

def get_weather(text):
    asked = re.search(r"\b(?:in|at|for) (?!the\b|today|tomorrow|now)([a-z][a-z .'-]*)", text)
    city = re.sub(r"\b(today|right now|now|please)\b", "", asked.group(1)).strip(" .") if asked else WEATHER_CITY
    if not city:
        return "Which city? Say weather in, and the city, or set one in config."

    try:
        places = fetch("https://geocoding-api.open-meteo.com/v1/search", name=city, count=1).get("results")
        if not places:
            return f"I couldn't find {city}."
        place = places[0]
        now = fetch("https://api.open-meteo.com/v1/forecast", latitude=place["latitude"],
                    longitude=place["longitude"], current="temperature_2m,weather_code")["current"]
    except (OSError, ValueError, KeyError):
        return "I couldn't get the weather right now."

    condition = next(name for code, name in CONDITIONS if now["weather_code"] <= code)
    return f"It's {round(now['temperature_2m'])} degrees and {condition} in {place['name']}"

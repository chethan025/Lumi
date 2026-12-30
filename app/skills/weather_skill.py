import json
import re
from urllib.parse import urlencode
from urllib.request import urlopen

from config import WEATHER_CITY
from core.replies import say

# Weather codes from open-meteo.com, which is free and needs no key
CONDITIONS = [
    (0, "clear", "nice"), (2, "partly cloudy", "nice"), (3, "cloudy", "dull"), (48, "foggy", "dull"),
    (57, "drizzling", "wet"), (67, "raining", "wet"), (77, "snowing", "wild"), (82, "raining", "wet"),
    (86, "snowing", "wild"), (99, "stormy", "wild"),
]

def fetch(url, **options):
    with urlopen(f"{url}?{urlencode(options)}", timeout=6) as reply:
        return json.load(reply)

def get_weather(text):
    asked = re.search(r"\b(?:in|at|for) (?!the\b|today|tomorrow|now)([a-z][a-z .'-]*)", text)
    city = re.sub(r"\b(today|tonight|tomorrow|outside|right now|now|please)\b", "", asked.group(1)).strip(" .") if asked else WEATHER_CITY
    if not city:
        return say("weather_which")

    try:
        places = fetch("https://geocoding-api.open-meteo.com/v1/search", name=city, count=1).get("results")
        if not places:
            return say("weather_nowhere", city=city)
        place = places[0]
        now = fetch("https://api.open-meteo.com/v1/forecast", latitude=place["latitude"],
                    longitude=place["longitude"], current="temperature_2m,weather_code")["current"]
    except (OSError, ValueError, KeyError):
        return say("weather_failed")

    sky, mood = next((sky, mood) for code, sky, mood in CONDITIONS if now["weather_code"] <= code)
    return say(f"weather_{mood}", degrees=round(now["temperature_2m"]), sky=sky, city=place["name"])

import re

from core.replies import say
from skills.alert_skill import (cancel_alerts, list_alerts, set_alarm, set_reminder, set_timer, snooze, stop)
from skills.app_launcher import open_app
from skills.browser_skill import how_to, search
from skills.dictation_skill import start_dictation, type_text
from skills.random_skill import choose, flip_coin, magic_8_ball, pick_number, roll_dice
from skills.screenshot_skill import take_screenshot
from skills.system_skill import change_brightness, change_volume, control_media, get_battery, lock_screen, shtdwn
from skills.time_skill import get_date, get_time
from skills.weather_skill import get_weather
from skills.wikipedia_skill import ask_wikipedia

ALERT = r"\b(timer|alarm|reminder)s?\b"

# The first pattern found in the command decides the skill. Each skill gets the
# command text and returns what Lumi should say, or (what to say, a function to
# run after saying it). \b matches whole words, so
# "timer" isn't mistaken for "time".
SKILLS = [
    # These come first, because what follows can be anything: "remind me to open the window"
    (r"^\W*(please )?(type|write)\b", type_text),
    (r"^\W*(please )?((start|begin) )?(dictation|dictating|dictate|typing)\b", start_dictation),
    (r"^\W*(stop|be quiet|quiet|okay|ok|thanks|thank you|never ?mind)( it| that)?\W*$", stop),
    (r"\bremind me\b|\b(set|add|create|make)\b.*\breminder\b", set_reminder),
    (r"\bsnooze\b", snooze),
    (rf"\b(cancel|stop|delete|remove|clear|turn off)\b.*{ALERT}", cancel_alerts),
    (rf"\bhow (long|much|many)\b.*({ALERT}|\bleft\b)|\b(what|which|list|any|show|check|do i have)\b.*{ALERT}", list_alerts),
    (r"\btimer\b", set_timer),
    (r"\balarm\b|\bwake me\b", set_alarm),
    (r"^\W*(please )?(search|google|look up|browse)\b", search),
    (r"^\W*(please )?(show me |tell me )?(how to|how do i|how do you|how can i|how should i|(open |search )?wiki ?how)\b", how_to),
    (r"\b(flip|toss)\b.*\bcoin\b|\bheads or tails\b", flip_coin),
    (r"\broll\b.*\b(dice|die|\d*d\d+)\b|\broll (a )?\d*d\d+\b", roll_dice),
    (r"\b(random|pick a|choose a)\b.*\bnumber\b", pick_number),
    (r"\b(magic|eight|8) ?(8|eight)? ?-?ball\b", magic_8_ball),
    (r"\b(choose|pick|decide)\b.*\bor\b|\b(choose|pick|decide) (one )?(between|from)\b", choose),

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
    # Only when it's the whole command, so "shut down Firefox" or talking about it does nothing
    (r"^\W*((please|can you|could you|now)\W+)*(fuck ?off|shut ?down)"
     r"(\W+(the|my|this)\W+(computer|laptop|pc|system))?(\W+(please|now))*\W*$", shtdwn),

    # Last, because almost any question fits. Questions about you or Lumi aren't for Wikipedia.
    (r"\bwikipedia\b|^\W*((please|can you|could you|and|so)\W+)*(tell me about|about|define|what does|"
     r"(what|who)('s| is| are| was| were))\b(?!.*\b(you|your|my|i|me|we|us|this|that|it|up|going on)\b)", ask_wikipedia),
]

KEEPS_CAPITALS = {type_text}

def route_command(text: str):
    """Returns what to say, and a function to run afterwards or None."""
    said, text = text, text.lower()

    for pattern, skill in SKILLS:
        if re.search(pattern, text):
            result = skill(said if skill in KEEPS_CAPITALS else text)
            return result if isinstance(result, tuple) else (result, None)

    return say("not_understood"), None

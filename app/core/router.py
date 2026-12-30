import re

from core import replies
from core.brain import think
from core.replies import say
from skills.alert_skill import (cancel_alerts, list_alerts, set_alarm, set_reminder, set_timer, snooze, stop)
from skills.app_launcher import open_app
from skills.browser_skill import how_to, open_place, search
from skills.close_skill import CLOSING, close, close_meant
from skills.dictation_skill import start_dictation, type_text
from skills.music_skill import control_media, play_on
from skills.open_skill import OPENING, do_inside, split
from skills.random_skill import choose, flip_coin, magic_8_ball, pick_number, roll_dice
from skills.screenshot_skill import take_screenshot
from skills.system_skill import change_brightness, change_volume, get_battery, lock_screen, shtdwn
from skills.time_skill import get_date, get_time
from skills.weather_skill import get_weather
from skills.wikipedia_skill import ask_wikipedia

ALERT = r"\b(timer|alarm|reminder)s?\b"

def open_and_do(text):
    """ "open Spotify and play music", "open Discord and turn the volume down" """
    app, place, task = split(text)
    if task and OPENING.match(task):  # "open the browser and go to YouTube"
        if app != "Firefox":
            open_app(app.lower()) if app else open_place(place)
        return open_and_do(task)
    result = do_inside(app, place, task) if task else None
    if result:
        return result

    opened = open_place(place) if place else open_app(app.lower())
    # Something for another skill. Never a shutdown, which has to be the whole command.
    skill = next((skill for pattern, skill in SKILLS if task and re.search(pattern, task)), None)
    return skill(task) if skill and skill is not shtdwn else opened

# The first pattern found in the command decides the skill. Each skill gets the
# command text and returns what Lumi should say, or (what to say, a function to
# run after saying it), or None to let the next pattern try. \b matches whole words, so
# "timer" isn't mistaken for "time".
SKILLS = [
    # These come first, because what follows can be anything: "remind me to open the window"
    (r"^\W*(please )?(type|write)\b", type_text),
    (r"^\W*(please )?((start|begin) )?(dictation|dictating|dictate|typing)\b", start_dictation),
    (r"^\W*(stop|be quiet|quiet|okay|ok|never ?mind)( it| that)?\W*$", stop),
    (r"^\W*(thanks|thank you)\W*$", lambda text: say("talk_thanks")),
    (OPENING, open_and_do),
    (CLOSING, close),
    (r"^\W*((please|can you|could you|now)\b\W*)*(play|put on)\b.*\b(spotify|you ?tube)\b", play_on),
    (r"\bremind me\b|\b(set|add|create|make)\b.*\breminder\b", set_reminder),
    (r"\bsnooze\b", snooze),
    (rf"\b(cancel|stop|delete|remove|clear|turn off|close|kill)\b.*{ALERT}", cancel_alerts),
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
     r"(what|who)('s| is| are| was| were))\b(?!.*\b(you|your|my|i|me|we|us|yourself|this|that|it|up|going on|meaning of life)\b)", ask_wikipedia),
]

KEEPS_CAPITALS = {type_text}

# When no pattern matches, the brain names an intent, and one of these does it. The second part turns your words
# into a command the skill's own patterns understand: a fixed text, a function, or None to leave them alone.

def without(pattern, before=""):
    """Drops the parts of a command that match, and puts `before` in front."""
    return lambda text: before + re.sub(r"\s+", " ", re.sub(pattern, " ", text)).strip(" ,.?!")

ASKING = r"^\W*((please|hey|okay|so|and|can you|could you|would you|will you|i want to|i'd like to|i want you to)\b\W*)*"
TO_REMINDER = without(
    r"\b(((please|can you|could you|hey|and)\W+)*(don't let me forget|i (mustn't|can't|shouldn't|must not) forget|help me remember|"
    r"remember|make sure i|make sure|nudge me|tell me|poke me|bug me|ping me|note to self|i need|i have|i've got|i should|i must)"
    r"( to\b)?)", "remind me to ")
TO_SEARCH = without(
    ASKING + r"(((help me )?find( me)?|look|dig up|do|show me|pull up|read|see|check)\b\s*)?((what's|what|does|do|the|some|a|good|any)\b\s*)*"
    r"((people|reddit's|reddit|opinion|web|internet|research|something|information|info|stuff|articles?|posts?|results|reviews|online)\b\s*)*"
    r"((on reddit|says?|think|into|up on|up|about|for|on|of|online)\b\s*)*", "search for ")
TO_HOW_TO = without(
    ASKING + r"(((teach|show|help|walk) me( through)?|what's|the (best |right |easiest )?(way|trick)|steps|any tips|is there a trick|instructions|"
    r"i need|i don't know|i can't figure out|i have no idea|learn|know|how)\b\s*)*(to\b)?", "how to ")
TO_QUESTION = without(
    ASKING + r"((how|when|why|where|which|what|explain|teach me about|tell me|i'm curious about|do|does|did)\b\s*)+"
    r"((tall|old|big|far|heavy|deep|long|high|many|much|is|are|was|were|did|does|do|the|a|an)\b\s*)*", "wikipedia ")
TO_CHOICE = without(
    ASKING + r"((should i|do i|which is better|help me|i can't|you|make the choice for me|choose|decide|pick|between|have|get|go with|take)\b\W*)*",
    "choose ")

def to_alarm(text):
    return "wake me " + re.sub(r"\b(over)?sleep past\b", "at", text)

def to_cancel(text):
    if re.search(r"\b(wake|sleep|up)\b", text):
        text += " alarm"
    return text.replace("countdown", "timer")

MEANINGS = {
    "time": (get_time, None), "date": (get_date, None), "weather": (get_weather, None), "battery": (get_battery, None),
    "screenshot": (take_screenshot, None), "lock": (lock_screen, None), "open_app": (open_app, None), "close_app": (close_meant, None),
    "volume_up": (change_volume, "volume up"), "volume_down": (change_volume, "volume down"),
    "mute": (change_volume, "mute"), "unmute": (change_volume, "unmute"),
    "brightness_up": (change_brightness, "brightness up"), "brightness_down": (change_brightness, "brightness down"),
    "play": (control_media, "play"), "pause": (control_media, "pause"),
    "next_track": (control_media, "next song"), "previous_track": (control_media, "previous song"),
    "timer": (set_timer, lambda text: "timer " + text), "alarm": (set_alarm, to_alarm), "reminder": (set_reminder, TO_REMINDER),
    "list_alerts": (list_alerts, None), "cancel_alerts": (cancel_alerts, to_cancel),
    "dictation": (start_dictation, None), "search": (search, TO_SEARCH), "how_to": (how_to, TO_HOW_TO),
    "question": (ask_wikipedia, TO_QUESTION), "coin": (flip_coin, None), "dice": (roll_dice, None),
    "number": (pick_number, None), "choose": (choose, lambda text: TO_CHOICE(re.sub(r"\b(versus|vs)\b", "or", text))),
    "magic_ball": (magic_8_ball, None),
}

def knows_better(thought, skill, text):
    """The patterns win, except where they're known to guess badly."""
    if skill in (set_timer, set_alarm, set_reminder):  # "you can drop the timer"
        return thought.intent in ("list_alerts", "cancel_alerts")
    if skill is ask_wikipedia:  # "what's the trick to peeling garlic", "what's 5 times 7"
        return "wikipedia" not in text
    return False

def follow(thought, text):
    """Do what the brain understood."""
    if thought.intent not in MEANINGS:
        return say(f"talk_{thought.intent}")
    skill, command = MEANINGS[thought.intent]
    if thought.intent == "open_app" and re.search(r"\b(close|quit|exit|shut|kill|stop|uninstall|rid of|(done|finished|through) with)\b", text):
        return close_meant(text)
    if thought.intent == "cancel_alerts" and not re.search(ALERT, to_cancel(text)):
        return say("not_understood")  # or it would cancel everything
    return skill(command(text) if callable(command) else command or text)

def route_command(text: str):
    """Returns what to say, and a function to run afterwards or None."""
    thought = think(text)
    replies.mood = thought.moods if thought else ()
    try:
        result = find_answer(text, thought)
    finally:
        replies.mood = ()  # timers and alarms ring in any mood
    return result if isinstance(result, tuple) else (result, None)

def find_answer(text, thought):
    said, text = text, text.lower().replace("’", "'")
    if thought and thought.sure and thought.intent == "crisis":
        return say("talk_crisis")

    for pattern, skill in SKILLS:
        if re.search(pattern, text):
            if thought and thought.sure and knows_better(thought, skill, text):
                break
            answer = skill(said if skill in KEEPS_CAPITALS else text)
            if answer:
                return answer

    return follow(thought, text) if thought and thought.sure else say("not_understood")

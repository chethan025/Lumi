"""Understands times and durations, such as "half an hour" or "tomorrow at 7:30 am"."""
import re
from datetime import datetime, timedelta

SMALL = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
         "sixteen seventeen eighteen nineteen").split()
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
DAYS = "monday tuesday wednesday thursday friday saturday sunday".split()

LENGTH = r"\d+(?:\.\d+)? ?(?:hours?|hrs?|minutes?|mins?|seconds?|secs?)\b(?: and a half)?"
DURATION = re.compile(rf"{LENGTH}(?:(?:,? and |,? ){LENGTH})*")
CLOCK = re.compile(r"\b(?:(?P<shift>\d+|half|quarter) (?:minutes? )?(?P<side>past|to) )?"
                   r"(?P<hour>\d{1,2})(?:[:. ](?P<minute>[0-5]\d))?(?: ?(?P<half>am|pm)\b| o'?clock)?(?![\d:.]*\d)")
DAY = re.compile(rf"\b(?:on |next |this )?({'|'.join(DAYS)})\b")
PART = re.compile(r"\b(?:in the |this )?(morning|afternoon|evening|tonight|night)\b")


def tidy(text):
    """Numbers as digits, and one way to write everything that has several."""
    text = re.sub(r"\b([ap])\.? ?m\b\.?", r"\1m", text.lower())
    text = re.sub(rf"\b({'|'.join(TENS)})[ -]({'|'.join(SMALL[1:10])})\b",
                  lambda m: str(TENS[m[1]] + SMALL.index(m[2])), text)
    text = re.sub(r"\b[a-z]+\b", lambda m: str(TENS.get(m[0]) or (SMALL.index(m[0]) if m[0] in SMALL else m[0])), text)
    text = re.sub(r"\bhalf an? (hour|minute)\b", r"0.5 \1", text)
    text = re.sub(r"\ban? quarter of an hour\b", "15 minutes", text)
    text = re.sub(r"\b(\d+|an?) and a half (hour|minute)s?\b",
                  lambda m: f"{1 if m[1][0] == 'a' else m[1]}.5 {m[2]}", text)
    text = re.sub(r"\ban? (hour|minute|second)\b", r"1 \1", text)
    text = re.sub(r"\b(\d+)-(hour|minute|second)", r"\1 \2", text)
    text = re.sub(r"\bnoon\b|\bmidday\b", "12 pm", text)
    return re.sub(r"\bmidnight\b", "12 am", text)

def seconds_in(duration):
    total = 0
    for amount, unit, half in re.findall(r"(\d+(?:\.\d+)?) ?([hms])[a-z]*( and a half)?", duration):
        total += (float(amount) + (0.5 if half else 0)) * {"h": 3600, "m": 60, "s": 1}[unit]
    return round(total)

def find_duration(text):
    """(seconds, the text without it), or (None, text). The text must be tidy."""
    found = DURATION.search(text)
    if not found or not seconds_in(found[0]):
        return None, text
    return seconds_in(found[0]), text[:found.start()] + text[found.end():]

def find_time(text, now=None, early=False):
    """(the next time it's that time, the text without it), or (None, text). The text must be tidy.

    early: "7" means 7 AM, for waking up. Otherwise it means whichever 7 comes first.
    """
    now = now or datetime.now()

    soon = re.search(rf"\b(?:in|after) {DURATION.pattern}", text)
    if soon:
        return now + timedelta(seconds=seconds_in(soon[0])), text[:soon.start()] + text[soon.end():]

    rest, days, weekday = text, 0, None
    if re.search(r"\btomorrow\b", rest):
        days, rest = 1, re.sub(r"\btomorrow\b", "", rest)
    day = DAY.search(rest)
    if day:
        weekday, rest = DAYS.index(day[1]), rest[:day.start()] + rest[day.end():]
    part = PART.search(rest)
    clock = re.search(rf"\b(?:at|for|by) {CLOCK.pattern}", rest) or next(
        (m for m in CLOCK.finditer(rest) if m["half"] or m["minute"] or "clock" in m[0]), None)
    if not clock:
        return None, text

    hour, minute, half = int(clock["hour"]), int(clock["minute"] or 0), clock["half"]
    if hour > 23 or (half and not 1 <= hour <= 12):
        return None, text
    if part and not half and hour <= 12:
        half = "am" if part[1] == "morning" else "pm"
        if part[1] in ("tonight", "night") and (hour == 12 or hour < 5):
            half = "am"
    choices = [hour]
    if half:
        choices = [hour % 12 + (12 if half == "pm" else 0)]
    elif 1 <= hour <= 12 and not early:
        # On another day, 7 is in the morning and 3 in the afternoon
        choices = [hour % 12, hour % 12 + 12] if not days and weekday is None else [hour if 6 <= hour else hour + 12]
    elif hour == 12:
        choices = [0] if early else [12]

    shift = {"half": 30, "quarter": 15, None: 0}.get(clock["shift"]) if not (clock["shift"] or "").isdigit() else int(clock["shift"])
    shift = -shift if clock["side"] == "to" else shift
    if weekday is not None:
        days = (weekday - now.weekday()) % 7
    times = []
    for choice in choices:
        when = now.replace(hour=choice, minute=minute, second=0, microsecond=0) + timedelta(days=days, minutes=shift)
        while when <= now:
            when += timedelta(days=7 if weekday is not None else 1)
        times.append(when)

    rest = rest[:clock.start()] + rest[clock.end():]
    return min(times), PART.sub("", rest)

def say_duration(seconds):
    """ "1 hour and 5 minutes". Leaves out seconds when it's over 10 minutes."""
    seconds = max(1, round(seconds))
    if seconds > 600:
        seconds = round(seconds / 60) * 60
    parts = []
    for size, unit in ((3600, "hour"), (60, "minute"), (1, "second")):
        amount, seconds = divmod(seconds, size)
        if amount:
            parts.append(f"{amount} {unit}{'s' if amount > 1 else ''}")
    return " and ".join(parts) if len(parts) < 3 else f"{parts[0]}, {parts[1]} and {parts[2]}"

def say_time(when, now=None):
    now = now or datetime.now()
    clock = when.strftime("%I:%M %p").lstrip("0").replace(":00", "")
    days = (when.date() - now.date()).days
    if days == 0:
        return clock
    return f"{clock} tomorrow" if days == 1 else f"{clock} on {when.strftime('%A')}"

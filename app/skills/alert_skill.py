import re
import time
from datetime import datetime

from core import alerts
from core.replies import say
from core.when import find_duration, find_time, say_duration, say_time, tidy

KIND = re.compile(r"\b(timer|alarm|reminder)s?\b")
# Words that aren't a timer's name, as in "set another 5 minute timer"
NOT_A_NAME = {"a", "an", "the", "my", "new", "another", "set", "start", "for", "and", "to", "me", "please", "of", "called"}

def set_timer(text):
    seconds, rest = find_duration(tidy(text))
    if not seconds:
        return say("timer_which")
    name = re.search(r"([a-z]+) timer\b", rest) or re.search(r"\btimer\b.*? (?:for|called) (?:the |my )?([a-z]+)", rest)
    name = name[1] if name and name[1] not in NOT_A_NAME else ""
    alerts.add("timer", time.time() + seconds, name)
    length = say_duration(seconds)
    return say("timer_named", name=name, length=length) if name else say("timer_set", length=length)

def set_alarm(text):
    text = tidy(text)
    when, _ = find_time(text, early="wake" in text)
    if when is None:
        return say("alarm_which")
    alerts.add("alarm", when.timestamp())
    return say("alarm_set", time=say_time(when))

def set_reminder(text):
    text = re.sub(r"^.*?\b(remind me|reminder)\b", "", tidy(text))
    when, what = find_time(text)
    if when is None:
        return say("reminder_which")
    what = re.sub(r"^\W*(to|that|about|for|of)\b", "", re.sub(r"\s+", " ", what).strip(" .,?!"))
    what = re.sub(r"\b(at|on|by|please)$", "", what.strip(" .,")).strip(" .,")
    what = re.sub(r"\bmy\b", "your", re.sub(r"\bi\b", "you", what))
    alerts.add("reminder", when.timestamp(), what or "you asked me to remind you")
    return say("reminder_set", time=say_time(when))

def kind_in(text):
    found = KIND.search(text)
    return found[1] if found else None

def cancel_alerts(text):
    kind = kind_in(text)
    removed = alerts.cancel(kind)
    if not removed:
        return say("no_alerts", kind=kind or "alert")
    return say("cancelled_one") if removed == 1 else say("cancelled", count=removed, kind=kind or "alert")

def list_alerts(text):
    kind = kind_in(text) or ("timer" if "left" in text else None)
    found = alerts.of_kind(kind)
    if not found:
        return say("no_alerts", kind=kind or "alert")
    lines = []
    for alert in found[:4]:
        if alert.kind == "timer":
            left = say_duration(alert.due - time.time())
            lines.append(f"{left} left on your {alert.name + ' ' if alert.name else ''}timer")
        else:
            when = say_time(datetime.fromtimestamp(alert.due))
            lines.append(f"{alert.name} at {when}" if alert.kind == "reminder" else f"an alarm at {when}")
    more = f", and {len(found) - 4} more" if len(found) > 4 else ""
    reply = ", ".join(lines) + more
    return say("alerts", list=reply[0].upper() + reply[1:])

def snooze(text):
    return say("snoozed" if alerts.snooze() else "nothing_to_snooze")

def stop(text):
    """The ringing already stopped when you said "Lumi"."""
    return say("okay")

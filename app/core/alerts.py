"""Timers, alarms and reminders. They're saved, so they survive a restart.

Nothing runs in the background: the assistant asks `next_ring` between blocks of audio.
"""
import json
import os
import time
from dataclasses import asdict, dataclass

from config import ALERTS_FILE
from core.replies import say

RING_EVERY = 5  # seconds
RING_FOR = {"timer": 30, "alarm": 120, "reminder": 0}  # keep ringing this long, or until you say "Lumi"
LATE = 60  # older than this, it was missed while Lumi was off
SNOOZE = 10 * 60


@dataclass
class Alert:
    kind: str  # timer, alarm or reminder
    due: float  # seconds since 1970
    name: str = ""  # "pasta", or what to remind you of

    def message(self):
        if self.kind == "reminder":
            return say("reminder_due", what=self.name)
        if self.kind == "alarm":
            return say("alarm_ringing")
        return say("timer_named_done", name=self.name) if self.name else say("timer_done")


def load():
    try:
        return [Alert(**item) for item in json.loads(ALERTS_FILE.read_text())]
    except FileNotFoundError:
        return []
    except (ValueError, TypeError) as error:
        print(f"Couldn't read {ALERTS_FILE}: {error}")
        return []

def save():
    ALERTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    part = ALERTS_FILE.with_suffix(".part")
    part.write_text(json.dumps([asdict(alert) for alert in alerts], indent=2))
    os.replace(part, ALERTS_FILE)

alerts = load()
ringing = None
ring_until = next_time = 0
last_rung = None


def add(kind, due, name=""):
    alerts.append(Alert(kind, due, name))
    alerts.sort(key=lambda alert: alert.due)
    save()

def cancel(kind=None):
    """Removes all of a kind, or everything. Returns how many."""
    kept = [alert for alert in alerts if kind and alert.kind != kind]
    removed = len(alerts) - len(kept)
    alerts[:] = kept
    save()
    return removed

def of_kind(kind=None):
    return [alert for alert in alerts if kind in (None, alert.kind)]

def missed():
    """Takes out the alerts that were due while Lumi was off."""
    late = [alert for alert in alerts if alert.due < time.time() - LATE]
    if late:
        alerts[:] = [alert for alert in alerts if alert not in late]
        save()
    return late

def next_ring():
    """(whether to ring now, what to say or None)"""
    global ringing, ring_until, next_time, last_rung
    now = time.time()
    if alerts and alerts[0].due <= now:
        ringing = last_rung = alerts.pop(0)
        save()
        ring_until, next_time = now + RING_FOR[ringing.kind], now + RING_EVERY
        return True, ringing.message()
    if ringing and now >= next_time:
        if now > ring_until:
            ringing = None
            return False, None
        next_time = now + RING_EVERY
        return True, None
    return False, None

def stop_ringing():
    """Returns True if something was ringing."""
    global ringing
    was_ringing, ringing = ringing is not None, None
    return was_ringing

def snooze():
    if last_rung is None:
        return False
    add(last_rung.kind, time.time() + SNOOZE, last_rung.name)
    return True

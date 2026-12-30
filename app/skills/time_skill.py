from datetime import datetime

from core.replies import say

def get_time(text):
    now = datetime.now().strftime("%I:%M %p").lstrip("0")
    return say("time", time=now)

def get_date(text):
    return say("date", date=datetime.now().strftime("%A, %B %-d"))

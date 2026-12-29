from datetime import datetime

def get_time(text):
    now = datetime.now().strftime("%I:%M %p").lstrip("0")
    return f"The time is {now}"

def get_date(text):
    return datetime.now().strftime("Today is %A, %B %-d")

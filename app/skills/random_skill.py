import random
import re

from core.when import tidy

MAGIC_8_BALL = ["Yes, definitely.", "It looks good.", "Ask again later.", "Better not tell you now.",
                "Don't count on it.", "Very doubtful."]

def flip_coin(text):
    return random.choice(["Heads", "Tails"])

def roll_dice(text):
    found = re.search(r"\b(\d+)? ?d ?(\d+)\b", tidy(text))  # "2d6" or "d20"
    count = re.search(r"\b(\d+) (?:\d+.sided )?(?:dice|die)\b", tidy(text))
    sides = re.search(r"\b(\d+).sided\b", tidy(text))
    count = int((found and found[1]) or (count and count[1]) or 1)
    sides = int((found and found[2]) or (sides and sides[1]) or 6)
    if not 1 <= count <= 10 or not 2 <= sides <= 1000:
        return "I can't roll that."
    rolls = [random.randint(1, sides) for _ in range(count)]
    if count == 1:
        return f"You rolled {rolls[0]}"
    return f"You rolled {', '.join(map(str, rolls[:-1]))} and {rolls[-1]}. That's {sum(rolls)}."

def pick_number(text):
    limits = [int(number) for number in re.findall(r"-?\d+", tidy(text).replace(",", ""))]
    low, high = (limits + [1, 10])[:2] if len(limits) != 1 else (1, limits[0])
    return str(random.randint(min(low, high), max(low, high)))

def choose(text):
    options = re.sub(r"^.*?\b(choose|pick|decide)\b\s*(one )?(between|from|for me)?\W*", "", text)
    options = [option.strip(" .?!") for option in re.split(r",? or |,? and |, ", options)]
    options = [option for option in options if option]
    if len(options) < 2:
        return "Give me at least two things to choose from."
    return random.choice(options).capitalize()

def magic_8_ball(text):
    return random.choice(MAGIC_8_BALL)

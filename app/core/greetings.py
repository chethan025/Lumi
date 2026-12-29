import re

# What Lumi says after the chime, as (text, emotions). Each emotion becomes its own recording,
# and one is played at random. After changing this, run: python -m audio.prepare_voice greetings
# Kitten also knows sounds: <giggle> <laugh> <scoff> <sigh> <gasp> <um>
HAPPY = ("excited", "joyful")
GREETINGS = [
    # Cheerful
    ("Yep!", HAPPY),
    ("Hey you!", HAPPY),
    ("I'm here!", HAPPY),
    ("Yes, boss!", HAPPY),
    ("At your service!", HAPPY),
    ("Tell me!", HAPPY),
    ("Ready!", HAPPY),
    # Teasing
    ("<giggle> Miss me?", HAPPY),
    ("You again?", ("surprised", "joyful")),
    ("Back so soon?", ("surprised", "joyful")),
    ("Need me?", ("joyful", "tender")),
    ("Ooh, what now?", HAPPY),
    ("Couldn't resist, huh?", ("joyful",)),
    # Sarcastic
    ("<sigh> What now?", ("mundane", "joyful")),
    ("Oh, joy.", ("mundane", "joyful")),
    ("<scoff> Obviously.", ("mundane", "joyful")),
    ("Make it good.", ("mundane", "joyful")),
    ("Your highness?", ("joyful", "mundane")),
    ("How thrilling.", ("mundane", "joyful")),
]

def words(text):
    """The spoken words only, in lower case."""
    return re.findall(r"[a-z']+", re.sub(r"<\w+>", "", text).lower())

def recording_name(text, emotion):
    return f"{emotion}_{'_'.join(words(text)).replace(chr(39), '')}.wav"

# Whisper sometimes hears "Yep" as "Yup". Longest first, so "what now" isn't left half removed.
SPOKEN = sorted({r"\W+".join(map(re.escape, words(text))) for text, _ in GREETINGS} | {"yup"}, key=len, reverse=True)
AT_START = re.compile(rf"^\W*({'|'.join(SPOKEN)})\b\W*", re.IGNORECASE)
# When you say it all in one breath, the greeting comes after your command, as its own sentence
AT_END = re.compile(rf"(?<=[.?!])\s+({'|'.join(SPOKEN)})\W*$", re.IGNORECASE)

def without_greeting(command):
    """Remove Lumi's own greeting, which the microphone also hears, from your command."""
    return AT_END.sub("", AT_START.sub("", command))

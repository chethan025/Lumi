import re

# How Lumi should sound. The first pattern found in the reply wins. Kitten knows: angry,
# contemplative, excited, joyful, mundane, nervous, sad, stern, surprised, tender.
EMOTIONS = [
    (r"shutting down", "angry"),
    (r"couldn't|don't know|nothing is playing", "sad"),
    (r"^(opening|playing|next track|here you go|time's up|wake up|heads|tails|.* timer is done)", "excited"),
    (r"^(when|for (how long|what time)|give me|what (should|do))", "contemplative"),
]
DEFAULT_EMOTION = "stern"

def emotion_for(reply):
    for pattern, emotion in EMOTIONS:
        if re.search(pattern, reply.lower()):
            return emotion
    return DEFAULT_EMOTION

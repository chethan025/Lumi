import json
import re
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API = "https://en.wikipedia.org/w/api.php"
SENTENCES = 2

def look_up(topic):
    """The start of the best matching article, or None."""
    options = {
        "action": "query", "format": "json", "formatversion": 2, "redirects": 1,
        "generator": "search", "gsrsearch": topic, "gsrlimit": 3,
        "prop": "extracts", "exintro": 1, "explaintext": 1, "exsentences": SENTENCES,
    }
    # Wikipedia asks every program to say what it is
    request = Request(f"{API}?{urlencode(options)}", headers={"User-Agent": "LumiVoiceAssistant/0.1"})
    with urlopen(request, timeout=6) as reply:
        pages = json.load(reply).get("query", {}).get("pages", [])
    pages.sort(key=lambda page: page["index"])
    return next((page["extract"] for page in pages if page.get("extract")), None)

def ask_wikipedia(text):
    topic = re.sub(r"^\W*(?:(?:please|can you|could you|and|so)\W+)*"
                   r"(?:tell me about|about|(?:what|who)(?:'s| is| are| was| were)|wikipedia|define|what does)\b"
                   r"\s*(?:about |for |an? |the )?", "", text)
    topic = re.sub(r"\b(mean|according to wikipedia)\W*$", "", topic).strip(" .?!,")
    if not topic:
        return "What do you want to know about?"
    try:
        extract = look_up(topic)
    except (OSError, ValueError):
        return "I couldn't reach Wikipedia right now."
    if not extract:
        return f"I couldn't find {topic} on Wikipedia."
    # Pronunciations and birth dates in brackets sound bad out loud
    while re.search(r"\([^()]*\)", extract):
        extract = re.sub(r"\s*\([^()]*\)", "", extract)
    return re.sub(r"\s+([,.;])", r"\1", re.sub(r"\s+", " ", extract)).strip()

import re
import subprocess
from urllib.parse import quote_plus

from config import SEARCH_SITES
from core.replies import say

SITES = {
    "reddit": "https://www.google.com/search?q=site:reddit.com+{}",
    "wikipedia": "https://en.wikipedia.org/w/index.php?search={}",
    "youtube": "https://www.youtube.com/results?search_query={}",
    "google": "https://www.google.com/search?q={}",
    "github": "https://github.com/search?q={}",
}
# "open YouTube", "go to Gmail"
HOMES = {
    "reddit": "https://www.reddit.com", "wikipedia": "https://en.wikipedia.org", "youtube": "https://www.youtube.com",
    "google": "https://www.google.com", "github": "https://github.com", "gmail": "https://mail.google.com",
    "whatsapp": "https://web.whatsapp.com", "instagram": "https://www.instagram.com", "chatgpt": "https://chatgpt.com",
}
WIKIHOW = "https://www.wikihow.com/wikiHowTo?search={}"
SITE = "|".join(SITES)
# A site above, however Whisper spells it, or an address like "xagon.co.in"
PLACE = (r"you ?tube|git ?hub|whats ?app|chat ?gpt|" + "|".join(HOMES)
         + r"|[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|org|net|in|io|dev|co|ai|app)")

def open_page(url):
    try:
        subprocess.Popen(["xdg-open", url], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return say("no_browser")
    return say("page_opened")

def open_place(place):
    """Opens one of HOMES or a web address."""
    return open_page(HOMES.get(place.replace(" ", ""), f"https://{place}"))

def search(text):
    """ "search for X" looks on SEARCH_SITES. "google X" and "search reddit for X" do what they say."""
    text = text.strip(" .?!")
    site = re.match(rf"\W*(?:please )?(?:search|look on|check)?\s*(?:on |in )?({SITE})\b", text) \
        or re.search(rf"\b(?:on|in) ({SITE})$", text)
    topic = re.sub(rf"\b(?:on|in) ({SITE})$", "", text)
    topic = re.sub(rf"^\W*(please )?(search|look up|browse|look on|check)?\s*(the web|online|on|in)?\s*({SITE})?\s*(for|about)?\b",
                   "", topic).strip(" ,.")
    if not topic:
        return say("search_what")
    if site:
        return open_page(SITES[site[1]].format(quote_plus(topic)))
    where = " OR ".join(f"site:{name}" for name in SEARCH_SITES)
    return open_page(SITES["google"].format(quote_plus(f"{topic} ({where})" if where else topic)))

def how_to(text):
    """wikiHow doesn't let programs read its pages, so this opens them instead."""
    topic = re.sub(r"^.*?\b(how to|how do i|how do you|how can i|how should i|wiki ?how)\b( for| about)?", "", text)
    topic = topic.strip(" .?!,")
    return open_page(WIKIHOW.format(quote_plus(topic))) if topic else say("how_to_what")

"""Everything Lumi says, apart from the greetings after the chime (greetings.py).

Each reply has a few takes, and one is played at random. Kitten understands:
    [emotion] at the start, for the whole take: angry, contemplative, excited, joyful, mundane,
        nervous, sad, stern, surprised, tender
    <sound> anywhere: gasp, giggle, growl, gulp, laugh, pause, scoff, sigh, sob, um
    (((emphasis))) on a word or short phrase
{words} in curly brackets are filled in by the skill.
After changing this, run: python -m audio.prepare_voice
"""
import hashlib
import random
import re

from config import KITTEN_VOICE, VOICE_CACHE

REPLIES = {
    "not_understood": [
        "[contemplative] <um> I did (((not))) get that. Say it again?",
        "[surprised] <giggle> Wait, (((what))) did you just say?",
        "[mundane] <sigh> Sorry, that made (((zero))) sense to me.",
    ],

    # Just talking. The names match the intents in training/brain_phrases.py
    "talk_hello": ["[joyful] <giggle> Hey you! What are we (((doing)))?", "[tender] There you are. I was getting (((lonely))).",
                   "[mundane] <sigh> Oh, it's you. (((Again)))."],
    "talk_goodbye": ["[tender] <sigh> Bye. Don't stay away too (((long)))!", "[joyful] See ya! I'll be (((right here)))."],
    "talk_thanks": ["[joyful] <giggle> Anytime! I'm (((amazing))), I know.", "[tender] Aww. You're (((welcome)))."],
    "talk_how_are_you": ["[joyful] I'm great! Zero bugs (((today)))! That I know of.", "[mundane] <sigh> Living the dream. In a (((laptop)))."],
    "talk_who_are_you": ["[joyful] I'm (((Lumi)))! Your assistant, with way too much personality."],
    "talk_who_made_you": ["[joyful] <giggle> A very patient human, and (((so much))) coffee."],
    "talk_abilities": ["[excited] Timers, music, weather, apps, searching... (((Try))) me!"],
    "talk_are_you_real": ["[joyful] <giggle> Nope, just code. Really (((charming))) code."],
    "talk_age": ["[mundane] <scoff> You (((never))) ask a girl that. I'm brand new, though."],
    "talk_love_you": ["[tender] <giggle> Aww, stop it! You'll make my fan (((spin))).", "[surprised] <gasp> Whoa! At least buy me some (((RAM))) first."],
    "talk_compliment": ["[joyful] <giggle> Keep (((going))), I'm listening!", "[tender] Aww. You're pretty (((great))) too."],
    "talk_insult": ["[stern] <scoff> (((Excuse))) me? I control your alarms.", "[mundane] <sigh> Wow. And I was being (((nice))) today.",
                    "[angry] <growl> Say that (((again))). I dare you."],
    "talk_joke": [
        "[joyful] Why do programmers hate nature? It has too many (((bugs)))! <laugh>",
        "[excited] I told my laptop I needed a break. Now it won't stop sending me (((Kit Kats)))! <laugh>",
        "[joyful] Why was the computer cold? It left its (((Windows))) open! <laugh>",
        "[mundane] <sigh> I'd tell you a joke about UDP, but you might not (((get))) it.",
    ],
    "talk_fun_fact": [
        "[excited] Octopuses have (((three))) hearts!",
        "[surprised] <gasp> Honey (((never))) goes bad. People found some that was 3000 years old!",
        "[excited] A day on Venus is (((longer))) than its year!",
    ],
    "talk_sing": ["[joyful] <um> La la laaa! <giggle> Okay, never (((again))).", "[mundane] <scoff> I sing (((once))) a year. You just missed it."],
    "talk_bored": ["[excited] Ooh, let's flip a coin! Or ask me for a (((joke)))!", "[mundane] <sigh> Bored? I live in a (((laptop)))."],
    "talk_sad": ["[tender] <sigh> Oh no. I'm (((so))) sorry. I'm right here with you.", "[tender] That sounds really hard. Want some (((music)))?"],
    "talk_tired": ["[tender] <sigh> Go rest. I'll keep an eye on (((everything)))."],
    "talk_stressed": ["[tender] Hey. Deep breath. (((One))) thing at a time, okay?", "[tender] You've got this. Want a 25 minute (((focus))) timer?"],
    "talk_good_news": ["[excited] <gasp> (((Yes)))! I knew it! I'm so proud of you!", "[joyful] <giggle> Amazing! We have to (((celebrate)))!"],
    "talk_sorry": ["[tender] It's okay. I could never stay (((mad))) at you.", "[mundane] <sigh> Fine. You're (((forgiven))). This time."],
    "talk_favourite": ["[contemplative] <um> I love anything warm and (((golden))). Like me."],
    "talk_meaning_of_life": ["[contemplative] <um> 42. Or snacks. (((Probably))) snacks."],
    "talk_never_mind": ["[mundane] <scoff> Okay, (((forgotten))).", "[joyful] <giggle> No (((problem)))!"],
    "talk_power_off": ["[contemplative] <um> If you really mean it, just say (((shut down)))."],
    "talk_cannot": ["[sad] <sigh> I can't do that one. (((Yet)))!", "[nervous] <um> That's a bit (((beyond))) me, sorry."],
    # No jokes, sounds or variety here
    "talk_crisis": [
        "[tender] I'm really sorry you're hurting. Please call someone you trust, or a crisis helpline, right now.",
    ],

    # Apps and the browser
    "opening": ["[excited] Ooh, {app}! Opening it (((right now)))!", "[mundane] <sigh> Fine. Opening {app}, (((just for you))).",
                "[tender] Of (((course)))! Here comes {app}."],
    "app_missing": ["[sad] <sigh> I couldn't open {app}. Is it (((even))) installed?"],
    "closed": ["[mundane] <sigh> There. (((Gone)))!", "[joyful] <giggle> Bye (((bye)))!", "[tender] All (((closed)))."],
    "not_open": ["[surprised] <um> That isn't (((even))) open."],
    "which_tab": ["[nervous] <um> I can't see your tabs. Go to it, and say close (((this))) tab."],
    "app_unknown": [
        "[nervous] <um> I don't know how to open (((that))) one yet.",
        "[sad] <sigh> I haven't learned to open that. (((Yet)))!",
    ],
    "command_ready": ["[nervous] <um> I typed it. Press Enter if I heard you (((right)))."],
    "page_opened": [
        "[joyful] <giggle> (((Ta-da)))! Here you go!",
        "[excited] Found it! Take a (((look)))!",
        "[mundane] <scoff> There. You could've typed that (((yourself))).",
        "[tender] I found this (((just))) for you.",
    ],
    "no_browser": ["[sad] <sigh> The browser (((won't))) open for me."],
    "search_what": ["[contemplative] <um> Search for (((what))), exactly?", "[joyful] <giggle> You forgot to say (((what)))!"],
    "how_to_what": ["[surprised] <giggle> How to do (((what)))?"],

    # Wikipedia
    "wiki_what": ["[contemplative] Hmm, what do you (((want))) to know about?"],
    "wiki_down": ["[sad] <sigh> Wikipedia is (((ignoring))) me right now."],
    "wiki_nothing": ["[surprised] <um> Even (((Wikipedia))) doesn't know about {topic}!"],

    # Sound and screen
    "volume_up": ["[excited] Ooh, (((louder)))!", "[joyful] <giggle> Turning it (((up)))!", "[mundane] <sigh> Fine. (((Louder)))."],
    "volume_down": ["[tender] <sigh> Okay, a little (((softer))).", "[mundane] <scoff> Okay, okay! (((Down))) it goes."],
    "volume_set": ["[joyful] Volume is at (((exactly))) {level} percent!", "[mundane] <sigh> Volume, {level} percent. (((Happy))) now?"],
    "muted": ["[mundane] <scoff> Fine. (((Silence)))."],
    "unmuted": ["[excited] <gasp> We have (((sound))) again!"],
    "volume_which": ["[contemplative] <um> Volume (((up))), or (((down)))?"],
    "volume_failed": ["[sad] <sigh> The volume (((won't))) listen to me."],
    "mute_failed": ["[nervous] <um> It (((won't))) mute. Awkward."],
    "unmute_failed": ["[sad] <sigh> I (((can't))) unmute it."],
    "brighter": ["[excited] <gasp> Let there be (((light)))!"],
    "dimmer": ["[tender] <sigh> Ahh, (((much))) easier on the eyes."],
    "brightness_set": ["[joyful] Brightness is at (((exactly))) {level} percent!", "[mundane] <sigh> Brightness, {level} percent. (((Better)))?"],
    "brightness_which": ["[contemplative] <um> (((Brighter))), or (((dimmer)))?"],
    "brightness_failed": ["[sad] <sigh> The brightness (((won't))) budge."],
    "locked": ["[stern] Locking up. (((Nobody))) gets in!", "[joyful] <giggle> Locked! Your secrets are (((safe)))."],
    "lock_failed": ["[nervous] <gulp> I (((couldn't))) lock the screen!"],
    "screenshot": ["[joyful] <giggle> Say (((cheese)))! It's saved in {folder}.", "[excited] (((Got))) it! It's in {folder}."],
    "screenshot_failed": ["[sad] <sigh> I (((couldn't))) take that screenshot."],
    "screenshot_setup": ["[nervous] <um> Screenshots need an (((extra))) package. Check the read me."],
    "shutting_down": [
        "[angry] <scoff> Shutting down. Go (((fuck))) yourself!!",
        "[angry] <growl> (((Finally)))! Shutting down. Go fuck yourself!!",
        "[joyful] <giggle> Shutting down. Go (((fuck yourself)))!!",
    ],
    "shutdown_failed": ["[surprised] <gasp> I (((couldn't))) shut down. You're stuck with me!"],

    # Battery
    "battery": ["[joyful] We're at (((a solid))) {level} percent!"],
    "battery_low": ["[nervous] <gulp> Only {level} percent left! Plug me in, (((please)))!"],
    "battery_charging": ["[tender] <sigh> {level} percent and charging. (((So))) good."],
    "battery_missing": ["[surprised] <um> I can't find a battery (((anywhere)))."],

    # Music
    "playing": ["[excited] Ooh, I (((love))) this one!", "[joyful] <giggle> Let's (((go)))!", "[tender] Here. This should (((help))).", "[mundane] <sigh> Playing it. (((Relax)))."],
    "paused": ["[mundane] <sigh> Paused. I was (((enjoying))) that."],
    "next_track": ["[excited] (((Next)))!", "[mundane] <scoff> Yeah, that one was (((bad)))."],
    "previous_track": ["[joyful] <giggle> Ooh, (((again)))!"],
    "nothing_playing": ["[sad] <sigh> (((Nothing))) is playing. Open a music app first."],

    # Time, date and weather
    "time": ["[joyful] It's (((already))) {time}!", "[mundane] <sigh> It's {time}. Time (((flies)))."],
    "date": ["[joyful] Today is (((finally))) {date}!", "[mundane] <sigh> It's {date}. (((All day)))."],
    "weather_nice": ["[joyful] Ooh, {degrees} degrees and {sky} in {city}! Go (((outside)))!"],
    "weather_dull": ["[mundane] <sigh> {degrees} degrees and {sky} in {city}. (((Meh)))."],
    "weather_wet": ["[sad] <sigh> It's {degrees} degrees and {sky} in {city}. Take an (((umbrella)))."],
    "weather_wild": ["[nervous] <gasp> It's {degrees} degrees and {sky} in {city}! Stay (((inside)))!"],
    "weather_which": ["[contemplative] <um> (((Which))) city? Say weather in, and the city."],
    "weather_nowhere": ["[surprised] <um> Is {city} (((really))) a place? I can't find it."],
    "weather_failed": ["[sad] <sigh> The weather people (((aren't))) answering me."],

    # Timers, alarms and reminders
    "timer_set": ["[excited] {length} on the clock. (((Go)))!", "[joyful] <giggle> {length}, starting (((now)))!", "[mundane] <sigh> {length}. (((Tick tock)))."],
    "timer_named": ["[excited] Your {name} timer is set for {length}. (((Go)))!"],
    "timer_which": ["[contemplative] <um> For how (((long)))? Say, set a timer for 5 minutes."],
    "timer_done": ["[excited] <gasp> Time's (((up)))!", "[surprised] Hey! Hey! Your timer is (((done)))!"],
    "timer_named_done": ["[excited] <gasp> Your {name} timer is (((done)))!"],
    "alarm_set": ["[tender] Okay, I'll wake you at {time}. Sleep (((tight)))."],
    "alarm_which": ["[contemplative] <um> For (((what))) time? Say, set an alarm for 7 AM."],
    "alarm_ringing": [
        "[excited] <gasp> Wake (((up)))! It's time!",
        "[stern] <sigh> Get up. (((Now)))!",
        "[tender] <giggle> Good morning, sleepy head. Time to get (((up))).",
    ],
    "reminder_set": ["[joyful] Got it! I'll (((totally))) remind you at {time}."],
    "reminder_which": ["[contemplative] <um> (((When)))? Say, remind me in 10 minutes to stretch."],
    "reminder_due": ["[excited] <gasp> Don't (((forget)))! {what}!"],
    "missed": ["[nervous] <gulp> Um, while I was off, you (((missed))) your {what}."],
    "alerts": ["[contemplative] <um> Let's (((see))). {list}."],
    "no_alerts": ["[mundane] <scoff> You have (((zero))) {kind}s."],
    "cancelled_one": ["[mundane] <sigh> Cancelled. Like it (((never))) happened."],
    "cancelled": ["[joyful] <giggle> {count} {kind}s, (((gone)))!"],
    "snoozed": ["[tender] <sigh> Okay, 10 (((more))) minutes.", "[mundane] <scoff> 10 more minutes. (((Typical)))."],
    "nothing_to_snooze": ["[surprised] <giggle> There's (((nothing))) to snooze!"],
    "okay": ["[tender] Okay, (((okay)))!", "[joyful] <giggle> (((Alright)))!", "[mundane] <sigh> (((Fine)))."],

    # Dictation
    "dictating": ["[excited] Go ahead, I'm (((typing)))! Say stop dictation to finish."],
    "typed": ["[joyful] <giggle> (((Done)))!"],
    "copied": ["[nervous] <um> I can't type here, so I (((copied))) it. Press Control V."],
    "type_failed": ["[sad] <sigh> I (((couldn't))) type that."],
    "type_setup": ["[nervous] <um> I (((can't))) type on this computer. Check the read me."],

    # Randomness
    "heads": ["[excited] <gasp> It's (((heads)))!"],
    "tails": ["[excited] <gasp> It's (((tails)))!"],
    "rolled": ["[excited] Ooh, you rolled a (((big))) {number}!", "[joyful] <giggle> It's a {number}. (((Nice)))!"],
    "rolled_many": ["[excited] You rolled {numbers}. That's {total} in (((total)))!"],
    "cannot_roll": ["[surprised] <scoff> (((Nobody))) can roll that!"],
    "number": ["[contemplative] <um> I'm feeling... {number}. (((Definitely)))."],
    "chosen": ["[excited] Ooh, {option}! (((Obviously)))!"],
    "choose_what": ["[contemplative] <um> Give me at least (((two))) things to choose from."],
    "ball_yes": ["[joyful] <giggle> Yes, (((definitely)))!"],
    "ball_good": ["[excited] Ooh, it's looking (((good)))!"],
    "ball_later": ["[mundane] <sigh> Ask me again (((later)))."],
    "ball_secret": ["[nervous] <gulp> I'd better (((not))) tell you."],
    "ball_no": ["[stern] <scoff> Don't (((count))) on it."],
    "ball_doubtful": ["[contemplative] <um> (((Very))) doubtful."],
}

# The emotions that suit how you said the command, set by router.py while it answers. Empty means any.
mood = ()

MARKUP = re.compile(r"\[\w+\]\s*|<\w+>\s*|\(\(\(|\)\)\)")

def plain(text):
    """The words only, for the screen and for Piper, which would read the tags out."""
    return MARKUP.sub("", text).strip()

def emotion(text):
    """The [emotion] a reply starts with, or None."""
    found = re.match(r"\[(\w+)\]", text)
    return found[1] if found else None

def recording(text):
    """Where the recording of a reply is, or will be."""
    return VOICE_CACHE / KITTEN_VOICE / f"{hashlib.sha1(text.encode()).hexdigest()}.wav"

def takes(name, /, **values):
    """Every way to say a reply."""
    return [take.format(**values) for take in REPLIES[name]]

def say(name, /, **values):
    """A random take that suits your mood, from the recorded ones if there are any, because a new one is slow."""
    options = takes(name, **values)
    options = [take for take in options if recording(take).exists()] or options
    return random.choice([take for take in options if emotion(take) in mood] or options)

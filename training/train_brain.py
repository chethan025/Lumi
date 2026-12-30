"""Train Lumi's brain: a small text model that reads what Whisper heard and says what you want, and in what tone.

    pip install -r training/requirements.txt
    python training/train_brain.py download
    python training/train_brain.py train       # writes models/brain/, no GPU needed
    python training/train_brain.py evaluate

It starts from all-MiniLM-L6-v2, a small model that already understands English, and learns from brain_phrases.py plus
three public collections of things people really said:
    CLINC150 (CC BY 3.0) and Amazon MASSIVE (CC BY 4.0) for commands, GoEmotions (Apache 2.0) for tone.
"""
import argparse
import csv
import json
import re
import subprocess
import tarfile
from collections import defaultdict
from pathlib import Path

import numpy as np

from brain_phrases import FRESH, PHRASES, SLOTS, TEST, TEST_TONES, TONES

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "training" / "data" / "brain"
OUTPUT = ROOT / "models" / "brain"
BASE = "sentence-transformers/all-MiniLM-L6-v2"
SOURCES = {
    "clinc.json": "https://raw.githubusercontent.com/clinc/oos-eval/master/data/data_full.json",
    "massive.tar.gz": "https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.1.tar.gz",
    **{f"go_{split}.tsv": f"https://raw.githubusercontent.com/google-research/google-research/master/goemotions/data/{split}.tsv"
       for split in ("train", "dev", "test")},
}

INTENTS = list(PHRASES)
TONE_NAMES = ["neutral", *TONES]
# Everything up to "magic_ball" makes something happen. The rest is talk, where a wrong guess does no harm.
ACTIONS = INTENTS[:INTENTS.index("hello")]
WRONG_ACTIONS = 0.03  # how many requests she can't do may still set something off

MASSIVE = {
    "alarm_query": "list_alerts", "alarm_remove": "cancel_alerts", "alarm_set": "alarm",
    "audio_volume_down": "volume_down", "audio_volume_up": "volume_up", "audio_volume_mute": "mute",
    "general_joke": "joke", "play_music": "play", "qa_definition": "question", "qa_factoid": "question", "weather_query": "weather",
}
CLINC = {
    "alarm": "alarm", "timer": "timer", "weather": "weather", "time": "time", "date": "date", "reminder": "list_alerts",
    "reminder_update": "reminder", "next_song": "next_track", "play_music": "play", "flip_coin": "coin", "roll_dice": "dice",
    "tell_joke": "joke", "fun_fact": "fun_fact", "goodbye": "goodbye", "thank_you": "thanks", "are_you_a_bot": "are_you_real",
    "how_old_are_you": "age", "who_made_you": "who_made_you", "who_do_you_work_for": "who_made_you",
    "where_are_you_from": "who_made_you", "what_is_your_name": "who_are_you", "what_can_i_ask_you": "abilities",
    "meaning_of_life": "meaning_of_life", "do_you_have_pets": "favourite", "what_are_your_hobbies": "favourite",
    "definition": "question", "recipe": "how_to", "tire_change": "how_to", "jump_start": "how_to", "oil_change_how": "how_to",
    "improve_credit_score": "how_to", "cancel": "never_mind",
}
TALK_TONES = {"cannot": "neutral", "thanks": "kind", "love_you": "kind", "compliment": "kind", "sorry": "kind", "insult": "rude",
              "good_news": "happy", "sad": "down", "tired": "down", "stressed": "down", "crisis": "down", "abilities": "neutral",
              "never_mind": "neutral", "age": "neutral", "who_made_you": "neutral", "who_are_you": "neutral"}
# Too mixed to be useful, or something the skills would answer either way
SKIP = {"general_quirky", "general_greet", "music_likeness", "music_dislikeness", "music_settings", "music_query",
        "play_radio", "play_podcasts", "play_audiobook", "play_game", "audio_volume_other", "datetime_convert", "greeting",
        "yes", "no", "maybe", "repeat", "directions", "distance", "nutrition_info", "calories", "vaccines", "smart_home",
        "travel_suggestion", "ingredients_list", "cook_time", "food_last", "ingredient_substitution", "todo_list", "timezone",
        "change_speed", "find_phone", "social_query", "recommendation_locations", "recommendation_events",
        "recommendation_movies", "calendar", "meal_suggestion", "restaurant_suggestion", "restaurant_reviews", "plug_type",
        "carry_on", "international_visa", "how_busy", "next_holiday", "sync_device", "reset_settings", "whisper_mode"}

EMOTIONS = """admiration amusement anger annoyance approval caring confusion curiosity desire disappointment disapproval disgust
    embarrassment excitement fear gratitude grief joy love nervousness optimism pride realization relief remorse sadness
    surprise neutral""".split()
EMOTION_TONES = {"gratitude": "kind", "love": "kind", "caring": "kind", "admiration": "kind", "anger": "rude", "annoyance": "rude",
                 "disgust": "rude", "joy": "happy", "excitement": "happy", "sadness": "down", "grief": "down",
                 "disappointment": "down", "neutral": "neutral"}


# ---------------------------------------------------------------- data

def download():
    DATA.mkdir(parents=True, exist_ok=True)
    for name, url in SOURCES.items():
        if not (DATA / name).exists():
            subprocess.run(["curl", "-sfL", "--retry", "4", "-o", str(DATA / f"{name}.part"), url], check=True)
            (DATA / f"{name}.part").rename(DATA / name)
            print("Downloaded", name)

def options(text):
    """Split on | that aren't inside brackets."""
    parts, depth = [""], 0
    for letter in text:
        depth += (letter == "{") - (letter == "}")
        if letter == "|" and depth == 0:
            parts.append("")
        else:
            parts[-1] += letter
    return [re.sub(r"\s+", " ", part) for part in parts]

def fill(template, rng):
    """One random way to say a template."""
    while found := re.search(r"\{([^{}]*)\}", template):
        inside = found[1]
        choices = options(SLOTS[inside]) if inside in SLOTS else options(inside)
        choice = choices[rng.integers(len(choices))]
        template = template[:found.start()] + (choice.lstrip() if inside in SLOTS else choice) + template[found.end():]
    return re.sub(r"\s+", " ", template).strip()

def clean(text):
    """The way the app gives it to the model, see app/core/brain.py."""
    text = re.sub(r"\b(olly|alexa|siri)\b", "", text.lower().replace("’", "'"))
    text = re.sub(r"\b([ap])\. ?m\b\.?", r"\1m", text)
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s':%]", " ", text)).strip()

def public(split):
    """(phrase, intent) from the public collections. split: train, dev or test."""
    examples = []
    clinc = json.loads((DATA / "clinc.json").read_text())
    for text, name in clinc[{"dev": "val"}.get(split, split)]:
        if name == "change_volume":
            up, down = re.search(r"\b(up|raise|increase|louder|higher)\b", text), re.search(r"\b(down|lower|decrease|reduce|quieter)\b", text)
            if bool(up) != bool(down):
                examples.append((text, "volume_up" if up else "volume_down"))
        elif name not in SKIP:
            examples.append((text, CLINC.get(name, "cannot")))
    with tarfile.open(DATA / "massive.tar.gz") as archive:
        member = next(m for m in archive if m.name.endswith("/en-US.jsonl"))
        for line in archive.extractfile(member):
            row = json.loads(line)
            text, name = row["utt"], row["intent"]
            if row["partition"] != split or name in SKIP:
                continue
            if name == "datetime_query":
                kind = re.search(r"\b(time|day|date|month|year)\b", text)
                if kind:
                    examples.append((text, "time" if kind[1] == "time" else "date"))
            elif name == "cooking_recipe":
                if text.startswith("how"):
                    examples.append((text, "how_to"))
            elif name.startswith("calendar"):
                if "remind" not in text:
                    examples.append((text, "cannot"))
                elif name == "calendar_set":
                    examples.append((text, "reminder"))
            elif name.startswith("iot_hue") and not re.search(r"light|lamp", text):
                continue
            else:
                examples.append((text, MASSIVE.get(name, "cannot")))
    return [(clean(text), intent) for text, intent in examples]

def feelings(split):
    """(comment, tone) from Reddit, where the people who labelled it agreed on one emotion."""
    with open(DATA / f"go_{split}.tsv") as file:
        for text, labels, _ in csv.reader(file, delimiter="\t", quoting=csv.QUOTE_NONE):
            tone = EMOTION_TONES.get(EMOTIONS[int(labels)]) if labels.isdigit() else None
            if tone and len(text) < 90 and "[NAME]" not in text:
                yield clean(text), tone

def training_data(rng):
    """Lists of (phrase, intent number, tone number), with -1 where it isn't known."""
    by_intent = defaultdict(list)
    for text, intent in public("train"):
        by_intent[intent].append(text)
    examples = []
    for number, intent in enumerate(INTENTS):
        templates = options(PHRASES[intent])
        mine = {clean(fill(templates[i % len(templates)], rng)) for i in range(max(600, 14 * len(templates)))}
        theirs = by_intent[intent]
        limit = 3500 if intent == "cannot" else 450
        theirs = [theirs[i] for i in rng.permutation(len(theirs))[:limit]]
        # Every skill counts about the same, however many ways there are to say it
        own = list(mine) * max(1, round(400 / len(mine)))
        for text in own + theirs:
            tone = TONE_NAMES.index(TALK_TONES.get(intent, "neutral")) if number < len(ACTIONS) or intent in TALK_TONES else -1
            examples.append((text, number, tone))
            if rng.random() < (0.35 if number < len(ACTIONS) else 0.05) and intent not in ("crisis", "insult"):
                name = list(TONES)[rng.integers(len(TONES))]
                where = "before" if rng.random() < 0.5 else "after"
                extra = options(TONES[name][where])
                extra = extra[rng.integers(len(extra))].strip()
                joined = f"{extra} {text}" if where == "before" else f"{text} {extra}"
                examples.append((clean(joined), number, TONE_NAMES.index(name)))
    for name in TONES:  # the tone alone
        for extra in options(TONES[name]["before"]) + options(TONES[name]["after"]):
            examples += [(clean(extra), -1, TONE_NAMES.index(name))] * 8
    tones = defaultdict(list)
    for text, tone in feelings("train"):
        tones[tone].append(text)
    # Talk that isn't meant for Lumi
    examples += [(tones["neutral"][i], INTENTS.index("cannot"), 0) for i in range(1000)]
    for tone, texts in tones.items():
        examples += [(texts[i], -1, TONE_NAMES.index(tone)) for i in rng.permutation(len(texts))[:1800]]
    tested = {clean(text) for texts in [*TEST.values(), *FRESH.values(), *TEST_TONES.values()] for text in texts}
    return [example for example in examples if example[0] and example[0] not in tested]


# ---------------------------------------------------------------- train

def train(epochs):
    import torch
    from tokenizers import Tokenizer
    from torch import nn
    from transformers import AutoModel, AutoTokenizer
    torch.manual_seed(0)
    torch.set_num_threads(4)
    rng = np.random.default_rng(0)

    OUTPUT.mkdir(parents=True, exist_ok=True)
    AutoTokenizer.from_pretrained(BASE).backend_tokenizer.save(str(OUTPUT / "tokenizer.json"))
    tokenizer = Tokenizer.from_file(str(OUTPUT / "tokenizer.json"))
    tokenizer.enable_truncation(48)
    tokenizer.enable_padding()

    class Brain(nn.Module):
        def __init__(self):
            super().__init__()
            self.reader = AutoModel.from_pretrained(BASE, attn_implementation="eager")
            self.drop = nn.Dropout(0.2)
            self.intent, self.tone = nn.Linear(384, len(INTENTS)), nn.Linear(384, len(TONE_NAMES))

        def forward(self, ids, mask):
            words = self.reader(input_ids=ids, attention_mask=mask).last_hidden_state
            mask = mask.unsqueeze(-1).to(words.dtype)
            meaning = self.drop((words * mask).sum(1) / mask.sum(1))
            return self.intent(meaning).softmax(-1), self.tone(meaning).softmax(-1)

    def batch(texts):
        rows = tokenizer.encode_batch(texts)
        return torch.tensor([row.ids for row in rows]), torch.tensor([row.attention_mask for row in rows])

    examples = training_data(rng)
    print(f"{len(examples)} examples", flush=True)
    size = 64
    model = Brain()
    heads = [*model.intent.parameters(), *model.tone.parameters()]
    steps = epochs * (len(examples) // size)
    optimizer = torch.optim.AdamW([{"params": model.reader.parameters(), "lr": 1e-4}, {"params": heads, "lr": 1e-3}], weight_decay=0.01)
    schedule = torch.optim.lr_scheduler.OneCycleLR(optimizer, [1e-4, 1e-3], steps, pct_start=0.1)
    # Being sure of the wrong thing is worse than being unsure, so don't push it to be 100% certain
    def loss_of(guess, wanted):
        known = wanted >= 0
        if not known.any():
            return 0
        logs = guess[known].clamp(1e-7).log()
        return -(0.9 * logs.gather(1, wanted[known, None])[:, 0] + 0.1 * logs.mean(1)).sum() / len(wanted)

    done = 0
    for epoch in range(epochs):
        order = rng.permutation(len(examples))
        order = order[:len(order) // size * size].reshape(-1, size)
        # Similar lengths together, so little time goes on padding
        flat = sorted(order.flatten().tolist(), key=lambda i: len(examples[i][0]) + rng.random() * 12)
        for start in rng.permutation(len(flat) // size) * size:
            some = [examples[i] for i in flat[start:start + size]]
            intent, tone = model(*batch([text for text, _, _ in some]))
            loss = loss_of(intent, torch.tensor([i for _, i, _ in some])) + 0.5 * loss_of(tone, torch.tensor([t for _, _, t in some]))
            optimizer.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1)
            optimizer.step()
            schedule.step()
            done += 1
            if done % 100 == 0:
                print(f"step {done}/{steps}, loss {loss.item():.2f}", flush=True)

    export(model.eval(), batch(["what time is it", "hello"]))

def export(model, example):
    import torch
    from onnxruntime.quantization import QuantType, quantize_dynamic
    full = DATA / "brain_full.onnx"
    torch.onnx.export(model, example, str(full), input_names=["ids", "mask"], output_names=["intent", "tone"], dynamo=False,
                      dynamic_axes={"ids": {0: "batch", 1: "words"}, "mask": {0: "batch", 1: "words"}})
    quantize_dynamic(str(full), str(OUTPUT / "brain.onnx"), weight_type=QuantType.QInt8, per_channel=True)
    names = {"intents": INTENTS, "tones": TONE_NAMES, "sure": 0.5}
    (OUTPUT / "brain.json").write_text(json.dumps(names, indent=1))
    names["sure"] = round(pick_sure(), 2)
    (OUTPUT / "brain.json").write_text(json.dumps(names, indent=1))
    print("Saved", OUTPUT, f"- acts when at least {names['sure']:.0%} sure")


# ---------------------------------------------------------------- evaluate

def read(texts):
    """The exported model's answers, as (intent probabilities, tone probabilities)."""
    import onnxruntime
    from tokenizers import Tokenizer
    tokenizer = Tokenizer.from_file(str(OUTPUT / "tokenizer.json"))
    session = onnxruntime.InferenceSession(str(OUTPUT / "brain.onnx"), providers=["CPUExecutionProvider"])
    answers = []
    for text in texts:  # one at a time, like the app
        row = tokenizer.encode(clean(text))
        answers.append(session.run(None, {"ids": [row.ids], "mask": [row.attention_mask]}))
    return np.concatenate([a[0] for a in answers]), np.concatenate([a[1] for a in answers])

def pick_sure():
    """How sure it must be, so that few of the things she can't do set something off."""
    asked = [text for text, intent in public("dev") if intent == "cannot"]
    guesses = read(asked)[0]
    sure = np.where(guesses.argmax(1) < len(ACTIONS), guesses.max(1), 0)
    return min(0.95, max(0.45, float(np.quantile(sure, 1 - WRONG_ACTIONS))))

def evaluate():
    sure = json.loads((OUTPUT / "brain.json").read_text())["sure"]
    print(f"Acts when at least {sure:.0%} sure\n")
    mine = [(text, intent) for intent, texts in TEST.items() for text in texts]
    fresh = [(text, intent) for intent, texts in FRESH.items() for text in texts]
    for title, examples in (("My test phrases", mine), ("My fresh phrases", fresh), ("Real people's phrases", public("test"))):
        guesses = read([text for text, _ in examples])[0]
        best, certain = guesses.argmax(1), guesses.max(1)
        wanted = np.array([INTENTS.index(intent) for _, intent in examples])
        cannot = wanted == INTENTS.index("cannot")
        acts = (best < len(ACTIONS)) & (certain >= sure)
        right, action = best == wanted, wanted < len(ACTIONS)
        print(f"{title} ({len(examples)})")
        print(f"  skills: {(right & (certain >= sure))[action].mean():.1%} right, "
              f"{(acts & ~right)[action].mean():.1%} did the wrong thing, the rest not sure  of {action.sum()}")
        talk = ~action & ~cannot
        print(f"  talk: {right[talk].mean():.1%} right, {acts[talk].mean():.1%} set something off  of {talk.sum()}")
        print(f"  things she can't do: {acts[cannot].mean():.1%} set something off  of {cannot.sum()}")
        if len(examples) < 1000:
            for i in np.flatnonzero(~right):
                print(f"    {examples[i][0]!r}: {INTENTS[best[i]]} ({certain[i]:.0%}), wanted {examples[i][1]}")

    clinc = [text for text, _ in json.loads((DATA / "clinc.json").read_text())["oos_test"]]
    guesses = read(clinc)[0]
    risky = [i for i, name in enumerate(INTENTS) if name in ACTIONS and name not in ("question", "search", "how_to")]
    print(f"Unrelated requests: {np.mean([g.argmax() in risky and g.max() >= sure for g in guesses]):.1%} set something off "
          f"(not counting looking it up)  of {len(clinc)}\n")

    tones = [(text, tone) for tone, texts in TEST_TONES.items() for text in texts]
    for title, examples in (("My tone phrases", tones), ("Reddit comments", list(feelings("test")))):
        guesses = read([text for text, _ in examples])[1].argmax(1)
        print(f"{title}: " + ", ".join(
            f"{name} {np.mean([guesses[i] == n for i, (_, tone) in enumerate(examples) if tone == name]):.0%}"
            for n, name in enumerate(TONE_NAMES)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train Lumi's brain")
    parser.add_argument("stage", choices=["download", "train", "evaluate"])
    parser.add_argument("--epochs", type=int, default=4)
    args = parser.parse_args()
    train(args.epochs) if args.stage == "train" else {"download": download, "evaluate": evaluate}[args.stage]()

"""Understands commands that no pattern in router.py matches, and how you said them.

The model (models/brain, trained by training/train_brain.py) picks one intent and one tone from a list. The skills
still find the times, names and cities in the text themselves. Without the model, Lumi uses only the patterns.
"""
import json
import re
from dataclasses import dataclass

from config import BRAIN

# Lumi's personality: the emotions she prefers when you talk to her this way. Anything goes for the rest.
MOODS = {
    "kind": ("tender", "joyful"),
    "rude": ("mundane", "angry", "stern"),
    "happy": ("excited", "joyful"),
    "down": ("tender",),
}

@dataclass
class Thought:
    intent: str
    sure: bool  # enough to act on it
    tone: str

    @property
    def moods(self):
        return MOODS.get(self.tone, ())

def load():
    """(the model, the tokenizer, the names of the answers), or None."""
    if not (BRAIN / "brain.onnx").exists():
        print(f"No brain at {BRAIN}, using only the patterns.")
        return None
    import onnxruntime
    from tokenizers import Tokenizer
    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = 2
    # The CPU, because Whisper and Kitten need all of the GPU's memory
    model = onnxruntime.InferenceSession(str(BRAIN / "brain.onnx"), options, providers=["CPUExecutionProvider"])
    return model, Tokenizer.from_file(str(BRAIN / "tokenizer.json")), json.loads((BRAIN / "brain.json").read_text())

brain = load()

def clean(text):
    """The same as in training, so change both or neither."""
    text = text.lower().replace("’", "'")
    text = re.sub(r"\b([ap])\. ?m\b\.?", r"\1m", text)
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s':%]", " ", text)).strip()

def think(text):
    """What the text means, or None if there's no brain or nothing was said."""
    text = clean(text)
    if brain is None or not text:
        return None
    model, tokenizer, names = brain
    words = tokenizer.encode(text)
    intents, tones = model.run(None, {"ids": [words.ids[:48]], "mask": [words.attention_mask[:48]]})
    best = int(intents[0].argmax())
    return Thought(names["intents"][best], float(intents[0][best]) >= names["sure"], names["tones"][int(tones[0].argmax())])

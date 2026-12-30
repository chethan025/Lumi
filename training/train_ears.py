"""Teach a copy of the wake word model two more words, "stop" and "snooze", for when something is ringing.

    python training/train_wakeword.py download     # once
    python training/train_ears.py generate         # synthetic speech, once
    python training/train_ears.py train            # writes models/wakeword/ears.onnx
    python training/train_ears.py evaluate

lumi.onnx is only read. Its network goes into ears.onnx unchanged, so "Lumi" works exactly as before, and a
second small network for the new words is trained next to it on the same features.
"""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import train_wakeword as base
from train_wakeword import DATA, FEATURES, FRAMES, RATE, ROOT, WINDOW, WORKERS

LUMI = ROOT / "models" / "wakeword" / "lumi.onnx"
EARS = ROOT / "models" / "wakeword" / "ears.onnx"
WORDS = ["stop", "snooze"]
WRONG_PER_HOUR = 20  # in ordinary talk and music; Whisper checks each one, and only while something is ringing

PHRASES = {
    "stop": ["Stop", "Stop!", "Stop.", "Stop it!", "Please stop", "Okay, stop", "Stop, stop!", "Just stop", "Stop that!"],
    "snooze": ["Snooze", "Snooze!", "Snooze.", "Snooze it", "Please snooze", "Okay, snooze", "Snooze, snooze", "Just snooze"],
    # Close to one of the words, and must not count
    "other": """
        shop|top|step|stock|stoop|stuff|drop|pop|hop|start|store|stuck|stomp|stamp|staff|stab|state|star|stone|stood|spot|
        swap|scoop|soup|cop|chop|flop|mop|prop|the top|at the shop|stay|steep|strap|stripe|strong|is it hot|stand up|step up|
        story|stopwatch|a stock pot|it's hot|that's odd|what's up|sit up|stoppage time|let's hop|start it|
        news|sneeze|snows|nose|choose|whose|snoop|cruise|lose|use|shoes|snoozing off|snore|snow|snooty|knew he's|soon|
        smooth|snacks|snaps|blues|booze|bruise|the news|it's new|is new|this news|snooker|sues|zoos|moves|he snoops|
        Lumi|Hey Lumi|good morning|wake up|what time is it|I'm awake|five more minutes|turn it down|breakfast is ready|
        who is calling|can you get that|where is my phone|it's so early|close the door|I'm coming|yes|no|okay|hello|
        that was a good movie|did you sleep well|the kettle is on|we're going to be late
    """.replace("\n", "").split("|"),
}
PHRASES["other"] = [phrase.strip() for phrase in PHRASES["other"]]
# Only ever used for testing
UNSEEN = {
    "stop": ["Lumi, stop", "Stop now", "Hey, stop"],
    "snooze": ["Lumi, snooze", "Snooze now", "Hey, snooze"],
    "other": ["shot", "stub", "a mountain top", "stubborn", "sixty", "snooping around", "excuse me", "the zoo is open",
              "new shoes", "is she up yet", "turn on the lights", "I had a strange dream", "it's step two"],
}


# ---------------------------------------------------------------- generate

def pick_phrase(kind, unseen, rng):
    phrases = (UNSEEN if unseen else PHRASES)[kind]
    return phrases[rng.integers(len(phrases))]

def generate_voice(*job):
    base.pick_phrase = pick_phrase
    return base.generate_voice(*job)

def generate():
    batches = [("en_US-libritts_r-medium", 350)] * 4 + [("en_GB-vctk-medium", 350)] * 2
    batches += [("en_US-l2arctic-medium", 350), ("en_US-arctic-medium", 350)]
    batches += [(voice, 50) for voice in base.VOICES[4:]]
    for kind, amount in (("stop", 1), ("snooze", 1), ("other", 2)):
        if (DATA / f"train_{kind}.npz").exists():
            continue
        everything = defaultdict(list)
        with ProcessPoolExecutor(WORKERS) as pool:
            for clips in pool.map(generate_voice, *zip(*[(voice, kind, seed, count * amount)
                                                         for seed, (voice, count) in enumerate(batches, 500)])):
                for name, some in clips.items():
                    everything[name] += some
        for name, clips in everything.items():
            base.save_clips(DATA / f"{name}.npz", clips)
            print(name, len(clips), flush=True)


# ---------------------------------------------------------------- train

def ring():
    """The chimes Lumi rings with, which the microphone hears too. The same notes as app/audio/tone.py."""
    t = np.arange(int(RATE * 0.09)) / RATE
    notes = [np.sin(np.pi * t / 0.09) * np.sin(2 * np.pi * note * t) for note in (660, 990)]
    return np.concatenate([*notes, np.zeros(RATE // 8)] * 3).astype(np.float32)

def add_ring(window, rng):
    chimes = ring() * rng.uniform(0.02, 0.5) * 32767
    start = rng.integers(-len(chimes) // 2, len(window) - len(chimes) // 2)
    first, last = max(0, start), min(len(window), start + len(chimes))
    window = window.astype(np.float32)
    window[first:last] += chimes[first - start:last - start]
    return np.clip(window, -32768, 32767).astype(np.int16)

class RingingRooms(base.Rooms):
    """The usual echoes and noises, and often Lumi's own ringing."""
    def apply(self, window, snr=None):
        window = super().apply(window, snr)
        return add_ring(window, self.rng) if self.rng.random() < 0.4 else window

def make_features(*job):
    base.Rooms = RingingRooms
    return base.make_features(*job)

def chime_features(count, seed, split="train"):
    """Lumi's own ringing with nobody speaking, in quiet and noisy rooms. It must never stop itself."""
    from openwakeword.utils import AudioFeatures
    rooms, extractor, features = base.Rooms(split, seed), AudioFeatures(), []
    for start in range(0, count, 1000):
        windows = []
        for _ in range(min(1000, count - start)):
            window = rooms.apply(np.zeros(WINDOW)) if rooms.rng.random() < 0.7 else \
                rooms.rng.normal(0, rooms.rng.uniform(1, 60), WINDOW).astype(np.int16)
            windows.append(add_ring(window, rooms.rng))
        features.append(extractor.embed_clips(np.stack(windows), batch_size=64).astype(np.float16))
    return np.concatenate(features)

def features():
    cache = DATA / "ears_features.npz"
    if not cache.exists():
        made = {}
        with ProcessPoolExecutor(WORKERS) as pool:
            for split in ("train", "dev"):
                others = [clip for _, clip in base.load_clips(f"{split}_negative")[::29]]
                for kind in [*WORDS, "other"]:
                    clips, wanted = base.load_clips(f"{split}_{kind}"), kind != "other"
                    copies = (4 if wanted else 2) if split == "train" else 1
                    runs = [pool.submit(make_features, clips[i::WORKERS], others, wanted, split, copies, 300 + i)
                            for i in range(WORKERS)]
                    made[f"{split}_{kind}"] = np.concatenate([run.result() for run in runs])
                    print("Features:", split, kind, len(made[f"{split}_{kind}"]), flush=True)
            made["train_chimes"] = np.concatenate(list(pool.map(chime_features, [3000] * WORKERS, range(400, 400 + WORKERS))))
        np.savez(cache, **made)
    return dict(np.load(cache))

def train(steps):
    import torch
    from torch import nn
    data = features()
    torch.manual_seed(0)
    torch.set_num_threads(WORKERS)
    rng = np.random.default_rng(0)
    # "Lumi" and everything that sounds like it are neither of the new words
    old = np.load(DATA / "features.npz")
    other = np.concatenate([data["train_other"], old["train_negative"][::3], old["train_positive"][::4]])
    chimes = data["train_chimes"]
    ambient = base.background()
    dev_ambient = base.validation_windows("dev")

    class SwapAxes(nn.Module):
        def forward(self, x):
            return x.transpose(1, 2)

    model = nn.Sequential(
        SwapAxes(), nn.Conv1d(FEATURES, 64, 3, padding=1), nn.BatchNorm1d(64), nn.ReLU(),
        nn.Conv1d(64, 48, 3, padding=1), nn.BatchNorm1d(48), nn.ReLU(),
        nn.Flatten(), nn.Dropout(0.3), nn.Linear(48 * FRAMES, 64), nn.ReLU(), nn.Linear(64, len(WORDS)), nn.Sigmoid())
    optimizer = torch.optim.AdamW(model.parameters(), 2e-3, weight_decay=1e-2)
    schedule = torch.optim.lr_scheduler.OneCycleLR(optimizer, 2e-3, steps)

    def score(x):
        model.eval()
        with torch.no_grad():
            result = torch.cat([model(torch.from_numpy(np.array(x[i:i + 8192], np.float32)))
                                for i in range(0, len(x), 8192)]).numpy()
        model.train()
        return result

    hard, best, best_state, thresholds = None, -1, None, None
    for step in range(1, steps + 1):
        starts = rng.integers(len(ambient) - 64, size=12)
        parts = [data[f"train_{word}"][rng.integers(len(data[f"train_{word}"]), size=128)] for word in WORDS]
        parts += [other[rng.integers(len(other), size=256)], chimes[rng.integers(len(chimes), size=96)],
                  *[ambient[s:s + 64] for s in starts]]
        if hard is not None:
            parts.append(hard[rng.integers(len(hard), size=192)])
        x = torch.from_numpy(np.concatenate(parts).astype(np.float32))
        y = torch.zeros(len(x), len(WORDS))
        for i in range(len(WORDS)):
            y[128 * i:128 * (i + 1), i] = 1
        out = model(x).clamp(1e-6, 1 - 1e-6)
        loss = nn.functional.binary_cross_entropy(out, y, reduction="none")
        useful = torch.where(y == 1, out < 0.95, out > 0.02).float()
        weight = torch.where(y == 1, 1.0, 1 + 3 * step / steps)
        loss = (loss * useful * weight).sum() / useful.sum().clamp(min=32)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        schedule.step()

        if step in (steps // 4, steps // 2, steps * 3 // 4):  # the background that fools it most
            some = ambient[rng.integers(8):: 8]
            hard = np.array(some[np.sort(np.argsort(score(some).max(1))[-10000:])])
        if step % 500 == 0:
            heard = score(dev_ambient)
            limits = [base.threshold_for(heard[:, i], WRONG_PER_HOUR) for i in range(len(WORDS))]
            found = [float((score(data[f"dev_{word}"])[:, i] > limits[i]).mean()) for i, word in enumerate(WORDS)]
            confused = (score(data["dev_other"]) > limits).mean(0)
            print(f"step {step}: " + ", ".join(f"{word} {found[i]:.1%} (others {confused[i]:.1%}, threshold {limits[i]:.2f})"
                                               for i, word in enumerate(WORDS)), flush=True)
            if min(found) - confused.max() > best and step >= steps // 2:
                best, thresholds = min(found) - confused.max(), limits
                best_state = {k: v.clone() for k, v in model.state_dict().items()}

    model.load_state_dict(best_state)
    print("Suggested ALARM_WORDS for app/config.py, at most 0.2 because Whisper checks:",
          {word: round(min(limit, 0.2), 2) for word, limit in zip(WORDS, thresholds)})
    export(model.eval())

def export(model):
    """Put the untouched "Lumi" network and the new one in one file, with one score per word."""
    import onnx
    import torch
    from onnx import TensorProto, helper
    from onnx.compose import add_prefix
    new_file = DATA / "alarm_words.onnx"
    torch.onnx.export(model, (torch.zeros(1, FRAMES, FEATURES),), str(new_file),
                      input_names=["input"], output_names=["score"], dynamo=False)
    lumi, new = add_prefix(onnx.load(LUMI), "lumi/"), add_prefix(onnx.load(new_file), "alarm/")
    nodes, weights, scores = [], [], []
    for part in (lumi, new):
        name = part.graph.input[0].name
        for node in part.graph.node:
            node.input[:] = ["input" if i == name else i for i in node.input]
        nodes += part.graph.node
        weights += part.graph.initializer
        scores.append(part.graph.output[0].name)
    nodes.append(helper.make_node("Concat", scores, ["scores"], axis=1))
    graph = helper.make_graph(
        nodes, "ears", [helper.make_tensor_value_info("input", TensorProto.FLOAT, [1, FRAMES, FEATURES])],
        [helper.make_tensor_value_info("scores", TensorProto.FLOAT, [1, 1 + len(WORDS)])], weights)
    ears = helper.make_model(graph, opset_imports=lumi.opset_import, ir_version=lumi.ir_version)
    onnx.checker.check_model(ears)
    onnx.save(ears, EARS)
    print("Saved", EARS)


# ---------------------------------------------------------------- evaluate

def play(jobs, seed):
    rooms = base.Rooms("test", seed)
    listener = base.app_listener()
    listener.voice = None  # it would turn away every voice but yours
    results = []
    for label, clip, snr, chimes in jobs:
        end = RATE * 2 + len(clip)
        audio = rooms.apply(base.place(clip, end, end + RATE), snr)
        if chimes:
            audio = add_ring(audio, rooms.rng)
        heard = next((word for i in range(0, len(audio) - 1279, 1280)
                      if (word := listener.hear(audio[i:i + 1280], ringing=True))), None)
        results.append((label, heard))
        listener.reset()
    return results

def evaluate():
    """The app's own listener, with voices never used in training, while something is ringing."""
    rng = np.random.default_rng(3)
    jobs = []
    for kind in [*WORDS, "other"]:
        clips = base.load_clips(f"test_{kind}")
        for name, snr, chimes in (("quiet", 30, False), ("some noise", 15, False), ("chimes ringing", 20, True)):
            for i in rng.choice(len(clips), min(len(clips), 50), replace=False):
                unseen = "new phrases" if clips[i][0] in UNSEEN[kind] else "trained phrases"
                jobs.append((f"{kind}, {name}, {unseen}", clips[i][1], snr, chimes))
    jobs += [("nobody speaking, chimes ringing", np.zeros(RATE), 0, True)] * 150
    results = defaultdict(list)
    with ProcessPoolExecutor(WORKERS) as pool:
        for part in pool.map(play, [jobs[i::WORKERS] for i in range(WORKERS)], range(WORKERS)):
            for label, heard in part:
                results[label].append(heard)
    for label, heard in sorted(results.items()):
        counts = ", ".join(f"{word} {heard.count(word) / len(heard):.0%}" for word in ["Lumi", *WORDS] if word in heard)
        print(f"  {label:42} heard: {counts or 'nothing'}  of {len(heard)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Add "stop" and "snooze" to a copy of the Lumi model')
    parser.add_argument("stage", choices=["generate", "train", "evaluate"])
    parser.add_argument("--steps", type=int, default=4000)
    args = parser.parse_args()
    train(args.steps) if args.stage == "train" else {"generate": generate, "evaluate": evaluate}[args.stage]()

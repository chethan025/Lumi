"""Train the "Lumi" wake word model. It responds to "Lumi" on its own or after any other words.

    pip install -r training/requirements.txt
    python training/train_wakeword.py download     # about 5 GB, once
    python training/train_wakeword.py generate     # synthetic speech, once
    python training/train_wakeword.py train        # writes models/wakeword/lumi.onnx
    python training/train_wakeword.py evaluate

If you have recorded yourself with record_positive.py, `train` uses those clips too.

How it works: openWakeWord ships a frozen speech model that turns audio into
features. Only a small classifier on top of those features is trained here, so
no GPU is needed. Voices are split into train/dev/test groups so the reported
numbers come from voices the model has never heard.
"""
import argparse
import io
import json
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import fftconvolve, resample_poly

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "training" / "data"
RECORDINGS = ROOT / "training_dataset" / "wakeword" / "lumi" / "positive"
OUTPUT = ROOT / "models" / "wakeword" / "lumi.onnx"

SPEECH_SHARE = 2  # test on 1 in 2 of the read-aloud clips

RATE = 16000
WINDOW = 2 * RATE  # 2 s of audio gives the 16 feature frames the model looks at
FRAMES, FEATURES = 16, 96
FRAME_SECONDS = 0.08
GUESSES_PER_HOUR = 20  # wrong guesses the detector may make; the app has Whisper check each one
WORKERS = 4

HF = "https://huggingface.co/datasets/davidscripka"
BACKGROUND_BYTES = 3_072_000_000  # first ~350 of 2000 hours
NPY_HEADER = 128

VOICES = [
    "en_US-libritts_r-medium",  # 904 speakers
    "en_GB-vctk-medium",        # 109 speakers, many accents
    "en_US-l2arctic-medium",    # 24 non-native speakers
    "en_US-arctic-medium",      # 18 speakers, including Indian and Scottish English
    "en_US-lessac-medium", "en_US-ryan-medium", "en_GB-alan-medium",
    "en_US-amy-medium", "en_US-joe-medium", "en_GB-cori-medium",
]
SINGLE_VOICE_SPLIT = {"en_US-amy-medium": "test", "en_US-joe-medium": "test", "en_GB-cori-medium": "dev"}

ALONE = ["Lumi", "Lumi!", "Lumi.", "Lumi?", "Lumi,", "loomy"]
PREFIXES = ["Hey", "Hey,", "Hi", "Hello", "Okay", "OK,", "Yo", "Oh", "So,", "Um,", "Please,", "Thanks,", "Good morning",
            "Good night", "Alright", "Wake up,", "Ask", "Tell", "Now", "And", "Dear", "Come on,"]
# Only ever used for testing
PREFIXES_UNSEEN = ["Listen,", "Excuse me,", "Hey there", "Good evening", "Right,", "Can you hear me,", "Well"]

# Things that sound close, and must not trigger. ("Halloumi" is left out: it genuinely contains "Lumi", as does "Lumia".)
NEGATIVE = [
    "Hey", "Hey!", "Hey Lou", "Hey Louis", "Hey Lucy", "Hey Luna", "Hey Louie",
    "Hey Julie", "Hey Jimmy", "Hey Tommy", "Hey Ruby", "Hey Rumi", "Hey Romy", "Hey Naomi", "Hey Lenny",
    "Hey Lily", "Hey Laura", "Hey Mommy", "Hey you", "Hey you and me", "Hey do me a favour",
    "Hey look at me", "Hey let me see", "Hey listen to me", "Hey tell me", "Hey Siri", "Hey Google",
    "Alexa", "Hey Jarvis", "Okay Google", "gloomy", "a gloomy day", "it looks gloomy", "roomy",
    "a roomy car", "Say Lucy", "They knew me", "May loom", "illuminate", "luminous", "aluminium",
    "the volume", "who, me", "to me", "you knew me", "stay with me", "a loony", "hey, true",
    "Hey, how are you doing today", "Hey, what time is it", "They looked at me", "He blew me a kiss",
    "I'd like to open the window please", "What's the weather like tomorrow",
    "Can you turn the volume down a little", "We should leave in about ten minutes",
    "The meeting has been moved to Thursday afternoon", "She said the movie was really good",
    "Let me know when you get home", "I'm going to the shop, do you need anything",
]
# "Hey" plus something else, so the model can't rely on "Hey" alone
NEGATIVE += [f"Hey {word}" for word in """
Amy Jamie Emmy Mimi Sammy Remy Romeo Mummy Maisie Lucas Luke Lou-Anne Lulu Lola Loretta Lena Leo Lizzie Lauren
Liam Logan Molly Milly Mia Maya Emily Emma Anna Hannah Sarah Sophie Susie Suzy Judy Trudy Rudy Zoe Chloe Joey Bruno
Hugo Cooper Tony Danny Johnny Ravi Rahul Priya Mohammed Ahmed Siri buddy everyone there guys mate dude roomie
""".split()]
NEGATIVE += [
    "Hey Lou, meet me", "Hey Lou, me too", "Hey Lou, move it", "Hey Sue, meet me", "Hey, room eight", "Hey, room me",
    "Hey, blue one", "Hey, blue moon", "Hey, too many", "Hey, do me", "Hey, new me", "Hey, who made this", "Hey, movie time",
    "Hey, you mean it", "Hey, I knew many of them", "Hey, loosen it", "Hey, look", "Hey, let's go", "Hey, leave me alone",
    "Hey, come here", "Hey, what's up", "Hey, wait for me", "Hey, can you help me", "Hey, give me that",
    "a doomy song", "They threw me out", "Paloma", "It's too gloomy in here", "bloomy", "plumy",
    "They do mean it", "day to me", "pay you me", "stay, loony", "Lou", "Lucy", "Luna", "Louie", "Lily", "Rumi", "Romy", "Ruby", "Julie", "Jimmy", "Tommy",
    "Lenny", "Louis", "Lou, meet me", "loony", "loosely", "alumni", "loom", "looming", "to be", "you see", "movie",
    "OK Lucy", "Hi Louis", "Hello Luna", "Hi Lily", "Hello Julie", "OK Jimmy", "Good morning Lucy", "Yo Tommy",
    "Do you want coffee or tea", "I can't find my keys anywhere", "The train leaves at half past nine",
]
# Only ever used for testing. If you move one of these into training, replace it with a new phrase.
NEGATIVE_UNSEEN = [
    "Hey Louisa", "Hey Lewis", "Hey Jeremy", "Hey Naomi and Tom", "Hey Tammy", "Hey Lucy, meet me", "Hey, two minutes",
    "Hey, blooming lovely", "Hey, newbie", "Hey Stuart", "He may lose me", "They consume it", "Costume party",
    "Say hello to me", "The room is empty", "Could you pass the salt", "My phone battery is almost dead",
    "We watched a film about penguins",
]

# ---------------------------------------------------------------- download

def fetch(url, path):
    if path.exists():
        return
    part = path.with_name(path.name + ".part")
    subprocess.run(["curl", "-sfL", "--retry", "4", "-o", str(part), *url], check=True)
    part.rename(path)
    print("Downloaded", path.name)

def download():
    for folder in ("voices", "rir", "background"):
        (DATA / folder).mkdir(parents=True, exist_ok=True)

    with urllib.request.urlopen(HF.replace("/datasets/", "/api/datasets/")
                                + "/MIT_environmental_impulse_responses/tree/main/16khz") as reply:
        rooms = [item["path"] for item in json.load(reply)]

    features = f"{HF}/openwakeword_features/resolve/main"
    jobs = [([f"{features}/validation_set_features.npy"], DATA / "validation.npy"),
            (["https://www.openslr.org/resources/12/dev-clean.tar.gz"], DATA / "speech.tar.gz"),
            (["https://github.com/karolpiczak/ESC-50/archive/refs/heads/master.zip"], DATA / "esc50.zip")]
    chunk = BACKGROUND_BYTES // 6
    for i in range(6):
        jobs.append((["-r", f"{i * chunk}-{(i + 1) * chunk - 1}",
                      f"{features}/openwakeword_features_ACAV100M_2000_hrs_16bit.npy"],
                     DATA / "background" / f"{i}.bin"))
    for room in rooms:
        jobs.append(([f"{HF}/MIT_environmental_impulse_responses/resolve/main/{room}"],
                     DATA / "rir" / Path(room).name))
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda job: fetch(*job), jobs))

    subprocess.run([sys.executable, "-m", "piper_tts.download_voices",
                    "--download-dir", str(DATA / "voices"), *VOICES], check=True)


# ---------------------------------------------------------------- generate

def speaker_split(voice, speaker, speakers):
    if speakers == 1:
        return SINGLE_VOICE_SPLIT.get(voice, "train")
    return {0: "test", 1: "dev"}.get(speaker % 8, "train")

def trim(audio, level=0.02):
    loud = np.flatnonzero(np.abs(audio) > level * np.abs(audio).max())
    return audio[loud[0]:loud[-1] + 1] if len(loud) else audio

def pick_phrase(kind, unseen, rng):
    if kind == "negative":
        phrases = NEGATIVE_UNSEEN if unseen else NEGATIVE
        return phrases[rng.integers(len(phrases))]
    name = ALONE[rng.integers(len(ALONE))]
    prefixes = PREFIXES_UNSEEN if unseen else PREFIXES
    if rng.random() < 0.5:
        return name
    return f"{prefixes[rng.integers(len(prefixes))]} {name}"

def generate_voice(voice, kind, seed, count):
    """Say random phrases with random speakers of one voice file."""
    import onnxruntime
    from piper_tts import PiperVoice, SynthesisConfig
    rng = np.random.default_rng(seed)
    path = DATA / "voices" / f"{voice}.onnx"
    model = PiperVoice.load(path)
    # One thread per worker. By default each worker would start one per core and they'd fight.
    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = 1
    model.session = onnxruntime.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])
    speakers = model.config.num_speakers
    clips = defaultdict(list)

    for _ in range(count):
        speaker = int(rng.integers(speakers))
        split = speaker_split(voice, speaker, speakers)
        phrase = pick_phrase(kind, split == "test" and rng.random() < 0.5, rng)

        config = SynthesisConfig(
            speaker_id=speaker if speakers > 1 else None,
            length_scale=float(rng.uniform(0.75, 1.35)),
            noise_scale=float(rng.uniform(0.4, 0.9)),
            noise_w_scale=float(rng.uniform(0.5, 1.0)),
        )
        audio = np.concatenate([c.audio_int16_array for c in model.synthesize(phrase, config)])
        audio = trim(resample_poly(audio.astype(np.float32), 320, 441))
        audio = np.clip(audio, -32768, 32767).astype(np.int16)
        if len(audio) > 0.3 * RATE or kind != "positive":
            clips[f"{split}_{kind}"].append((phrase, audio))
    return clips

def generate():
    """Makes whichever clips are missing. Delete a .npz file in training/data to redo it."""
    batches = [("en_US-libritts_r-medium", 900)] * 8 + [("en_GB-vctk-medium", 750)] * 3
    batches += [("en_US-l2arctic-medium", 1000)] * 2 + [("en_US-arctic-medium", 1000)]
    batches += [(voice, 200) for voice in VOICES[4:]]

    for kind, amount in (("positive", 1), ("negative", 2)):
        if (DATA / f"train_{kind}.npz").exists():
            continue
        everything = defaultdict(list)
        with ProcessPoolExecutor(WORKERS) as pool:
            runs = [pool.submit(generate_voice, voice, kind, seed, count * amount)
                    for seed, (voice, count) in enumerate(batches)]
            for done, run in enumerate(runs, 1):
                for name, clips in run.result().items():
                    everything[name] += clips
                print(f"{kind}: {done}/{len(runs)} batches", flush=True)
        for name, clips in everything.items():
            save_clips(DATA / f"{name}.npz", clips)
            print(name, len(clips))

def save_clips(path, clips):
    np.savez(path, phrases=np.array([p for p, _ in clips]),
             lengths=np.array([len(a) for _, a in clips]),
             audio=np.concatenate([a for _, a in clips]))

def load_clips(name):
    with np.load(DATA / f"{name}.npz") as data:
        ends = np.cumsum(data["lengths"])
        return list(zip(data["phrases"].tolist(), np.split(data["audio"], ends[:-1])))


# ---------------------------------------------------------------- augmentation

class Rooms:
    """Echo, background noise and volume changes. Test uses its own noises and rooms."""

    def __init__(self, split, seed):
        self.rng = np.random.default_rng(seed)
        test = split != "train"

        files = sorted((DATA / "rir").glob("*.wav"))
        self.echoes = [sf.read(f, dtype="float32")[0] for i, f in enumerate(files) if (i % 5 == 0) == test]

        self.noises = []
        with zipfile.ZipFile(DATA / "esc50.zip") as archive:
            names = [n for n in archive.namelist() if n.endswith(".wav") and (Path(n).name[0] == "5") == test]
            for name in self.rng.permutation(names)[:400]:
                with archive.open(name) as file:
                    audio, rate = sf.read(file, dtype="float32")
                noise = resample_poly(audio, 160, rate // 100)
                if np.abs(noise).max() > 0.001:
                    self.noises.append(noise)

    def noise(self, length):
        if self.rng.random() < 0.25:  # hiss or hum
            spectrum = np.fft.rfft(self.rng.normal(size=length))
            spectrum /= np.maximum(np.arange(len(spectrum)), 1) ** self.rng.uniform(0, 1)
            return np.fft.irfft(spectrum, length).astype(np.float32)
        noise = self.noises[self.rng.integers(len(self.noises))]
        return np.roll(np.resize(noise, max(length, len(noise))), self.rng.integers(len(noise)))[:length]

    def apply(self, window, snr=None):
        """window: float audio. snr: loudness of speech over noise in dB, random if not given."""
        window = window.astype(np.float32)
        if self.rng.random() < 0.6:
            echo = self.echoes[self.rng.integers(len(self.echoes))]
            window = fftconvolve(window, echo[np.argmax(np.abs(echo)):])[:len(window)]
        if snr is None:
            snr = self.rng.uniform(0, 30)
        noise = self.noise(len(window))
        speech_power = np.mean(window ** 2) + 1e-9
        noise = noise * np.sqrt(speech_power / (np.mean(noise ** 2) + 1e-12) / 10 ** (snr / 10))
        mixed = window + noise
        peak = 10 ** self.rng.uniform(-1.6, -0.02) * 32767
        return (mixed / (np.abs(mixed).max() + 1e-9) * peak).astype(np.int16)

def place(clip, end, length=WINDOW):
    """Put a clip in a silent window so that it finishes at sample `end`."""
    window = np.zeros(length, np.float32)
    clip = clip[max(0, len(clip) - end):]
    start = end - len(clip)
    window[start:start + len(clip)] = clip[:length - start]
    return window

def sounds_like_lumi_so_far(phrase):
    """Cutting these off part way ("Lou, me|et me") would leave something that really is "Lumi"."""
    return any(part in phrase.lower() for part in ("lumi", "lou, m", "loomin"))

def make_features(clips, others, positive, split, copies, seed):
    from openwakeword.utils import AudioFeatures
    rooms = Rooms(split, seed)
    rng = rooms.rng
    extractor = AudioFeatures()
    windows, features = [], []

    def flush():  # work in chunks to keep memory use low
        if windows:
            features.append(extractor.embed_clips(np.stack(windows), batch_size=64).astype(np.float16))
            windows.clear()

    for phrase, clip in clips:
        for _ in range(copies):
            if positive or sounds_like_lumi_so_far(phrase):
                end = WINDOW - int(rng.uniform(0, 0.35) * RATE)  # fire just after the phrase ends
            else:  # anywhere, including cut off part way
                end = WINDOW + int(rng.uniform(-0.6, max(0.05, len(clip) / RATE - 0.4)) * RATE)
            window = place(clip, end, max(end, WINDOW))[:WINDOW]

            # Often there is other speech straight before or after
            if rng.random() < 0.4:
                other = others[rng.integers(len(others))]
                stop = end - len(clip) - int(rng.uniform(0.02, 0.4) * RATE)
                if stop > 0:
                    window += place(other, stop)
            if rng.random() < 0.4:
                other = others[rng.integers(len(others))]
                start = end + int(rng.uniform(0.02, 0.2) * RATE)
                if start < WINDOW:
                    tail = other[:WINDOW - start]
                    window[start:start + len(tail)] += tail
            windows.append(rooms.apply(window))
        if len(windows) >= 1000:
            flush()
    if not positive:  # noise with no speech at all
        windows += [rooms.apply(np.zeros(WINDOW)) for _ in range(len(clips) // 5)]
    flush()
    return np.concatenate(features)

def features_for(pool, clips, positive, split, copies):
    parts = [clips[i::WORKERS] for i in range(WORKERS)]
    others = [clip for _, clip in load_clips(f"{split}_negative")[::7]]
    runs = [pool.submit(make_features, part, others, positive, split, copies, 100 + i)
            for i, part in enumerate(parts) if part]
    return np.concatenate([run.result() for run in runs])

def load_recordings():
    """The user's own clips. Every fifth one is kept back for testing."""
    files = sorted(RECORDINGS.glob("*.wav")) if RECORDINGS.exists() else []
    clips = [("recording", trim(sf.read(f, dtype="int16")[0], 0.1)) for f in files]
    return [c for i, c in enumerate(clips) if i % 5], clips[::5]


# ---------------------------------------------------------------- train

def background():
    """Join the downloaded pieces once, then read them from disk as needed."""
    joined = DATA / "background.bin"
    if not joined.exists():
        with open(joined, "wb") as out:
            for i in range(6):
                out.write((DATA / "background" / f"{i}.bin").read_bytes())
    rows = (joined.stat().st_size - NPY_HEADER) // (FRAMES * FEATURES * 2)
    return np.memmap(joined, np.float16, "r", NPY_HEADER, (rows, FRAMES, FEATURES))

def validation_windows(half):
    """About 11 h of dinner parties, conversation and music. First half picks the model, second half tests it."""
    data = np.load(DATA / "validation.npy", mmap_mode="r")
    middle = len(data) // 2
    data = np.asarray(data[:middle] if half == "dev" else data[middle:], np.float32)
    return np.lib.stride_tricks.sliding_window_view(data, FRAMES, axis=0).transpose(0, 2, 1)

def false_alarms_per_hour(scores, threshold):
    """Count at most one alarm every 2 seconds, like someone hearing it go off."""
    alarms, last = 0, -np.inf
    for hit in np.flatnonzero(scores > threshold):
        if hit - last > 2 / FRAME_SECONDS:
            alarms, last = alarms + 1, hit
    return alarms / (len(scores) * FRAME_SECONDS / 3600)

def threshold_for(ambient, limit):
    """The lowest threshold that keeps wrong guesses under the limit."""
    for threshold in np.arange(0.05, 1, 0.01):
        if false_alarms_per_hour(ambient, threshold) <= limit:
            return float(threshold)
    return 1.0

def train(steps):
    import torch
    from torch import nn
    torch.manual_seed(0)
    torch.set_num_threads(WORKERS)
    rng = np.random.default_rng(0)

    cache = DATA / "features.npz"
    if not cache.exists():
        with ProcessPoolExecutor(WORKERS) as pool:
            np.savez(cache, **{
                f"{split}_{kind}": features_for(pool, load_clips(f"{split}_{kind}"), kind == "positive", split,
                                                2 if split == "train" else 1)
                for split in ("train", "dev") for kind in ("positive", "negative")})
        print("Features ready")
    data = np.load(cache)
    positive, negative = data["train_positive"], data["train_negative"]

    recordings, _ = load_recordings()
    if recordings:
        with ProcessPoolExecutor(WORKERS) as pool:
            recorded = features_for(pool, recordings, True, "train", 40)
        print(f"Using {len(recordings)} of your recordings")
    else:
        recorded = None

    ambient = background()
    dev_positive = torch.from_numpy(data["dev_positive"].astype(np.float32))
    dev_negative = torch.from_numpy(data["dev_negative"].astype(np.float32))
    dev_ambient = validation_windows("dev")
    print(f"{len(positive)} positive, {len(negative)} sound-alike and {len(ambient)} background windows")

    class SwapAxes(nn.Module):  # convolve over time
        def forward(self, x):
            return x.transpose(1, 2)

    model = nn.Sequential(
        SwapAxes(), nn.Conv1d(FEATURES, 96, 3, padding=1), nn.BatchNorm1d(96), nn.ReLU(),
        nn.Conv1d(96, 64, 3, padding=1), nn.BatchNorm1d(64), nn.ReLU(),
        nn.Flatten(), nn.Dropout(0.3), nn.Linear(64 * FRAMES, 64), nn.ReLU(), nn.Linear(64, 1), nn.Sigmoid())
    optimizer = torch.optim.AdamW(model.parameters(), 2e-3, weight_decay=1e-2)
    schedule = torch.optim.lr_scheduler.OneCycleLR(optimizer, 2e-3, steps)

    def score(x):
        model.eval()
        with torch.no_grad():
            result = torch.cat([model(torch.from_numpy(np.array(x[i:i + 8192], np.float32)))[:, 0]
                                for i in range(0, len(x), 8192)]).numpy()
        model.train()
        return result

    hard = None
    best, best_state = -np.inf, None
    for step in range(1, steps + 1):
        start = rng.integers(len(ambient) - 64, size=16)  # short runs keep disk reads cheap
        parts = [positive[rng.integers(len(positive), size=192)], negative[rng.integers(len(negative), size=256)],
                 *[ambient[s:s + 64] for s in start]]
        if hard is not None:
            parts.append(hard[rng.integers(len(hard), size=128)])
        if recorded is not None:
            parts[0] = np.concatenate([parts[0], recorded[rng.integers(len(recorded), size=64)]])
        x = torch.from_numpy(np.concatenate(parts).astype(np.float32))
        y = torch.zeros(len(x))
        y[:len(parts[0])] = 1

        out = model(x)[:, 0].clamp(1e-6, 1 - 1e-6)
        loss = nn.functional.binary_cross_entropy(out, y, reduction="none")
        # Ignore examples that are already right, and grow the cost of false alarms over time
        useful = torch.where(y == 1, out < 0.95, out > 0.02).float()
        weight = torch.where(y == 1, 1.0, 1 + 2 * step / steps)
        loss = (loss * useful * weight).sum() / useful.sum().clamp(min=32)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        schedule.step()

        if step % 1500 == 0:  # collect the background audio that fools the model most
            hard = ambient[np.sort(np.argsort(score(ambient))[-20000:])]

        if step % 500 == 0:
            threshold = threshold_for(score(dev_ambient), GUESSES_PER_HOUR)
            recall = float((score(dev_positive) > threshold).mean())
            confused = float((score(dev_negative) > threshold).mean())
            print(f"step {step}: detects {recall:.1%}, sound-alikes {confused:.1%} "
                  f"(at {GUESSES_PER_HOUR} wrong guesses/hour, threshold {threshold:.2f})", flush=True)
            if recall > best:
                best, best_threshold = recall, threshold
                best_state = {k: v.clone() for k, v in model.state_dict().items()}

    model.load_state_dict(best_state)
    print(f"Best detects {best:.1%}. Set WAKEWORD_THRESHOLD = {best_threshold:.2f} in app/config.py")
    export(model.eval())

def export(model):
    import torch
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    torch.onnx.export(model, (torch.zeros(1, FRAMES, FEATURES),), str(OUTPUT),
                      input_names=["input"], output_names=["score"], dynamo=False)
    print("Saved", OUTPUT)


# ---------------------------------------------------------------- evaluate

def app_listener():
    """The very same code the assistant runs."""
    sys.path.insert(0, str(ROOT / "app"))
    from audio.listener import WakeListener
    return WakeListener(threads=1)  # each worker already has its own core

def play_clips(jobs, seed):
    """For each clip, did the detector guess, and did Lumi wake up?"""
    rooms = Rooms("test", seed)
    listener = app_listener()
    results = []
    for label, clip, snr in jobs:
        end = RATE * 2 + len(clip)
        audio = rooms.apply(place(clip, end, end + RATE), snr)
        listener.guesses = 0
        woke = any(listener.hear(audio[i:i + 1280]) for i in range(0, len(audio) - 1279, 1280))
        results.append((label, listener.guesses > 0, woke))
        listener.reset()
    return results

def play_speech(part):
    """People reading books, none of whom say "Lumi"."""
    listener = app_listener()
    samples = wakes = 0
    with tarfile.open(DATA / "speech.tar.gz") as archive:
        for i, member in enumerate(m for m in archive if m.name.endswith(".flac")):
            if i % (WORKERS * SPEECH_SHARE) != part:
                continue
            audio, _ = sf.read(io.BytesIO(archive.extractfile(member).read()), dtype="int16")
            samples += len(audio)
            for start in range(0, len(audio) - 1279, 1280):
                if listener.hear(audio[start:start + 1280]):
                    wakes += 1
                    listener.reset()
    return samples / RATE / 3600, listener.guesses, wakes

def evaluate():
    rng = np.random.default_rng(1)
    groups = defaultdict(list)
    for phrase, clip in load_clips("test_positive"):
        if phrase in ALONE:
            groups['"Lumi" alone'].append(clip)
        elif any(phrase.startswith(f"{prefix} ") for prefix in PREFIXES_UNSEEN):
            groups["new prefix"].append(clip)
        else:
            groups["trained prefix"].append(clip)

    jobs = []
    for name, snr in (("quiet room", 30), ("some noise", 15), ("noisy", 5)):
        for group, clips in groups.items():
            jobs += [(f"{group}, {name}", clips[i], snr) for i in rng.choice(len(clips), 100, replace=False)]
    negative = load_clips("test_negative")
    jobs += [(f"no: {negative[i][0]}", negative[i][1], 20) for i in rng.choice(len(negative), 500, replace=False)]
    jobs += [("noise only", np.zeros(RATE), 0)] * 200
    _, recordings = load_recordings()
    jobs += [("your recordings", clip, 20) for _, clip in recordings]

    results = defaultdict(list)
    with ProcessPoolExecutor(WORKERS) as pool:
        for part in pool.map(play_clips, [jobs[i::WORKERS] for i in range(WORKERS)], range(WORKERS)):
            for label, guessed, woke in part:
                results[label].append((guessed, woke))
        print("Voices never used in training       detector   wakes up", flush=True)
        for label, hits in results.items():
            if not label.startswith("no: "):
                print(f"  {label:32} {np.mean(hits, axis=0)[0]:8.1%} {np.mean(hits, axis=0)[1]:10.1%}  of {len(hits)}")
        for title, chosen in (("trained on", NEGATIVE), ("never seen", NEGATIVE_UNSEEN)):
            hits = [hit for phrase in set(chosen) for hit in results.get(f"no: {phrase}", [])]
            print(f"  other phrases ({title}){'':7} {np.mean(hits, axis=0)[0]:8.1%} "
                  f"{np.mean(hits, axis=0)[1]:10.1%}  of {len(hits)}")
        wrong = {label[4:]: sum(woke for _, woke in hits) for label, hits in results.items() if label.startswith("no: ")}
        print("  wrongly woken by:", ", ".join(f"{p} ({n})" for p, n in sorted(wrong.items(), key=lambda x: -x[1]) if n),
              flush=True)

        hours, guesses, wakes = np.sum(list(pool.map(play_speech, range(WORKERS))), axis=0)
        print(f"{hours:.1f} hours of people reading aloud: {guesses:.0f} guesses, {wakes:.0f} false wake-ups")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train the Lumi wake word model")
    parser.add_argument("stage", choices=["download", "generate", "train", "evaluate"])
    parser.add_argument("--steps", type=int, default=6000)
    args = parser.parse_args()
    if args.stage == "train":
        train(args.steps)
    else:
        {"download": download, "generate": generate, "evaluate": evaluate}[args.stage]()

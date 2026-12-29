"""Teach Lumi your voice, so it stops confusing "Lumi" with "gloomy" and "roomy".

    python training/train_voice.py

Trains a small extra check from your own recordings in training_dataset/wakeword/lumi
(positive/ and negative/), plus some generated speech for variety. Takes a few minutes
and writes models/wakeword/my_voice.npz, which the app then uses automatically.
Delete that file to turn the check off.
"""
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
from config import VOICE_MODEL, WAKEWORD_MODEL, WAKEWORD_THRESHOLD

RECORDINGS = ROOT / "training_dataset" / "wakeword" / "lumi"
VOICES = ROOT / "training" / "data" / "voices"
VOICE = "en_US-libritts_r-medium"  # 904 speakers

SAY = ["Lumi", "Hey Lumi", "Lumi!", "Okay Lumi"]
CONFUSING = ["gloomy", "bloomy", "Bloomi", "roomy", "It is gloomy", "loony", "Rumi", "plumy",
             "Hey Lucy", "illuminate", "aluminium", "let me"]
WORKERS = 4
RECORDING_WEIGHT = 3  # your voice counts for more than a generated one


def generate(phrases, count, seed):
    from piper import PiperVoice, SynthesisConfig
    rng = np.random.default_rng(seed)
    voice = PiperVoice.load(VOICES / f"{VOICE}.onnx")
    clips = []
    for i in range(count):
        config = SynthesisConfig(speaker_id=int(rng.integers(904)), length_scale=float(rng.uniform(0.85, 1.25)))
        speech = np.concatenate([c.audio_int16_array for c in voice.synthesize(phrases[i % len(phrases)], config)])
        speech = resample_poly(speech.astype(float), 320, 441)[-28000:]
        clip = np.zeros(32000)
        clip[28000 - len(speech):28000] = speech
        clip = clip * rng.uniform(0.2, 1) + rng.normal(0, 60, len(clip))
        clips.append(np.clip(clip, -32768, 32767).astype(np.int16))
    return clips

def features(clips):
    """What the detector hears around the moment it goes off, for each clip."""
    from openwakeword.model import Model
    model = Model([str(WAKEWORD_MODEL)])
    rows = []
    for clip in clips:
        for _ in range(35):
            model.predict(np.zeros(1280, np.int16))
        clip = np.concatenate([clip, np.zeros(8000, np.int16)])
        scores, heard = [], []
        for i in range(0, len(clip) - 1279, 1280):
            scores.append(model.predict(clip[i:i + 1280])[WAKEWORD_MODEL.stem])
            heard.append(model.preprocessor.get_features(16).flatten())
        hits = np.flatnonzero(np.array(scores) > WAKEWORD_THRESHOLD)
        start = hits[0] if len(hits) else int(np.argmax(scores))
        rows += heard[start:start + 4]
    return np.array(rows)

def main():
    mine = {kind: [sf.read(f, dtype="int16")[0] for f in sorted((RECORDINGS / kind).glob("*.wav"))]
            for kind in ("positive", "negative")}
    print(f"Your recordings: {len(mine['positive'])} positive, {len(mine['negative'])} negative")
    if min(map(len, mine.values())) < 20:
        sys.exit("Record at least 20 of each first.")

    if not (VOICES / f"{VOICE}.onnx").exists():
        VOICES.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, "-m", "piper.download_voices", "--download-dir", str(VOICES), VOICE], check=True)

    with ProcessPoolExecutor(WORKERS) as pool:
        generated = pool.submit(generate, SAY, 120, 1), pool.submit(generate, CONFUSING, 240, 2)
        groups = [(mine["positive"], 1, RECORDING_WEIGHT), (mine["negative"], 0, RECORDING_WEIGHT),
                  (generated[0].result(), 1, 1), (generated[1].result(), 0, 1)]
        x, y, weight = [], [], []
        for clips, label, importance in groups:
            for part in pool.map(features, [clips[i::WORKERS] for i in range(WORKERS)]):
                x.append(part)
                y += [label] * len(part)
                weight += [importance] * len(part)

    x = np.concatenate(x)
    scaler = StandardScaler().fit(x)
    model = LogisticRegression(C=0.01, max_iter=500, class_weight="balanced")
    model.fit(scaler.transform(x), y, sample_weight=weight)

    # Fold the scaling into the weights, so the app only needs one multiplication
    weights = model.coef_[0] / scaler.scale_
    np.savez(VOICE_MODEL, weights=weights, bias=model.intercept_[0] - weights @ scaler.mean_)
    print("Saved", VOICE_MODEL)


if __name__ == "__main__":
    main()

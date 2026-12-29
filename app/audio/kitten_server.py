"""Runs Kitten-TTS for Lumi, in its own Python environment (.venv-tts).

tts.py starts this and sends one JSON line per reply: {"text": ..., "path": ...}
It answers "ready" once loaded, then "done" or "failed" for each reply.
"""
import json
import os
import sys

voice, threads = sys.argv[1], int(sys.argv[2])

# Kitten's own messages must not mix with our answers
answers = os.fdopen(os.dup(1), "w", buffering=1)
os.dup2(2, 1)
os.nice(10)

import soundfile as sf
from kitten_tts_cpp import KittenTTS

model = KittenTTS("KittenML/kitten-tts-2", decoder="student_w4", threads=threads)
print("ready", file=answers)

for line in sys.stdin:
    job = json.loads(line)
    try:
        # Skipping the voice sample's text saves a lot of time on every reply
        audio = model.generate(job["text"], voice=voice, preset="expressive", use_reference_prompt=False)
        # Written under another name first, so a half-finished file is never played
        sf.write(job["path"] + ".part", audio, model.sample_rate, format="WAV", subtype="PCM_16")
        os.replace(job["path"] + ".part", job["path"])
        print("done", file=answers)
    except Exception as error:
        print(error, file=sys.stderr)
        print("failed", file=answers)

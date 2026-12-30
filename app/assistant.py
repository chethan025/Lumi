import fcntl
import sys
import time
import queue
from dataclasses import asdict
import numpy as np
import sounddevice as sd
import soundfile as sf
from faster_whisper.vad import get_speech_timestamps
from rich.console import Console

from audio.stt import STT
from audio.tts import speak, start_kitten
from audio.listener import BLOCKSIZE, SAMPLE_RATE, WakeListener, after_name
from audio.tone import play_ring, play_tone

from config import ALARM_WORDS, LOCK_FILE
from core import alerts
from core.events import commands, tell
from core.greetings import without_greeting
from core.replies import plain, say
from core.router import route_command
from skills import dictation_skill


console = Console()

PAUSE_SECONDS = 0.8  # how long you must stop talking before Lumi answers
START_SECONDS = 4  # how long to wait for you to start
MAX_SECONDS = 12  # stop here even if it still hears talking, such as a TV
DICTATION = dict(pause=1.2, start=10, longest=30)  # the same, while dictating
CHECK_BLOCKS = 3  # look for the end of speech about four times a second

audio_queue = queue.Queue()

def audio_callback(indata, frames, time_info, status):
    if status:
        console.print(f"[red]Audio status:[/red] {status}")
    audio_queue.put(indata.copy())

def last_speech(audio):
    """When the last speech in the recording ended, in seconds, or 0 if there's none."""
    speech = get_speech_timestamps(
        audio.astype(np.float32) / 32768,
        min_speech_duration_ms=100, min_silence_duration_ms=100, speech_pad_ms=0)
    return speech[-1]["end"] / SAMPLE_RATE if speech else 0

def record_command(tone_seconds, pause=PAUSE_SECONDS, start=START_SECONDS, longest=MAX_SECONDS):
    """Record until you stop talking. Returns the audio, or None if nobody spoke.

    tone_seconds: how long Lumi's own greeting is playing.
    """
    console.print("[yellow]Listening...[/yellow]")

    # Read from the running stream, so nothing said straight after the wake word is lost
    blocks = []
    greeting_ends = tone_seconds + 0.3  # with some room for it to reach the microphone
    while True:
        blocks += [audio_queue.get() for _ in range(CHECK_BLOCKS)]
        audio = np.concatenate(blocks)
        seconds = len(audio) / SAMPLE_RATE

        spoke_until = last_speech(audio[:, 0])
        if spoke_until > greeting_ends:
            done = seconds - spoke_until >= pause
        else:
            done = seconds >= greeting_ends + start
        if done or seconds >= longest:
            break
    return audio[:, 0] if spoke_until else None

def transcribe_command(stt, before, audio):
    """before: the last two seconds up to when Lumi noticed its name.

    By then you may have started your command, so without them "Lumi, search for..." loses its first word.
    """
    if audio is None:
        audio = before[:0]
    everything = np.concatenate([before, audio])
    sf.write("command.wav", everything, SAMPLE_RATE)  # handy for checking what Lumi heard

    text = after_name(stt.transcribe(everything))
    if text is None:
        text = stt.transcribe(audio) if len(audio) else ""
    return without_greeting(text)

def forget_audio():
    """Drop what the microphone heard while Lumi was busy, including its own voice."""
    while not audio_queue.empty():
        audio_queue.get()

def ring_if_due(listener):
    """Timers, alarms and reminders. Between rings Lumi listens, so saying its name stops them."""
    ring, message = alerts.next_ring()
    if ring:
        play_ring()
    if message:
        console.print(f"[green]Lumi:[/green] {plain(message)}\n")
        time.sleep(1)  # let the chimes finish
        speak(message)
        listener.reset(audio_queue)
        tell_alerts()
        tell("waiting")

def tell_alerts():
    tell("alerts", alerts=[asdict(alert) for alert in alerts.of_kind()])

def answer(text, listener):
    """Do what the text says, and speak the reply."""
    tell("thinking", text=text)
    response, then = route_command(text)
    tell_alerts()

    console.print(f"[green]Lumi:[/green] {plain(response)}\n")
    speak(response)
    if then:
        forget_audio()
        then()

    time.sleep(1)

    # Forget everything heard while busy, including Lumi's own voice
    listener.reset(audio_queue)
    tell("waiting")

def only_one():
    """Two Lumis would both answer, and don't fit on the GPU. Returns the lock, which must be kept."""
    LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
    lock = open(LOCK_FILE, "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        console.print("[red]Lumi is already running.[/red]")
        tell("already_running")
        sys.exit(1)
    return lock

def main():
    lock = only_one()
    console.print("[bold cyan]Lumi Assistant v0.1[/bold cyan]")

    # Voice
    start_kitten()

    # Wake word
    listener = WakeListener()

    # STT
    stt = STT("small")

    def hear_sentence():
        if not microphone.active:
            return ""
        tell("dictating")
        audio = record_command(0, **DICTATION)
        return "" if audio is None else stt.transcribe(audio)

    dictation_skill.hear = hear_sentence

    for alert in alerts.missed():
        speak(say("missed", what=f"{alert.kind}: {alert.name}" if alert.name else alert.kind))

    console.print(f"[green]Listening for: {', '.join(listener.names)}[/green]\n")

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype='int16',
        blocksize=BLOCKSIZE,
        callback=audio_callback
    ) as microphone:
        tell_alerts()
        tell("waiting")
        while True:
            ring_if_due(listener)

            # From the desktop app
            if not commands.empty():
                command = commands.get()
                if "say" in command:
                    alerts.stop_ringing()
                    answer(command["say"], listener)
                elif command["microphone"] and not microphone.active:
                    microphone.start()
                elif not command["microphone"] and microphone.active:
                    microphone.stop()
                    listener.reset(audio_queue)
                tell("microphone", on=microphone.active)

            try:
                audio = audio_queue.get(timeout=0.5)
            except queue.Empty:  # the microphone is off
                continue
            audio = np.squeeze(audio)

            wakeword = listener.hear(audio, ringing=alerts.ringing is not None)
            if not wakeword:
                continue
            if wakeword in ALARM_WORDS:
                console.print(f"[bold green]Heard while ringing:[/bold green] {wakeword}")
                alerts.stop_ringing()
                answer(wakeword, listener)
                continue

            was_ringing = alerts.stop_ringing()
            tell("listening")
            tone_seconds = play_tone()
            console.print(f"\n[bold green]Wake word detected:[/bold green] {wakeword}")

            # Record command
            before = np.concatenate(listener.recent)
            audio = record_command(tone_seconds)

            # Transcribe
            tell("thinking", text="")
            text = transcribe_command(stt, before, audio)

            console.print(f"[cyan]You said:[/cyan] {text}")

            if was_ringing and not text:
                listener.reset(audio_queue)
                tell("waiting")
                continue

            answer(text, listener)

if __name__ == "__main__":
    main()

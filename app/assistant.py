import time
import queue
import numpy as np
import sounddevice as sd
import soundfile as sf
from faster_whisper.vad import get_speech_timestamps
from rich.console import Console

from audio.stt import STT
from audio.tts import speak, start_kitten
from audio.listener import BLOCKSIZE, SAMPLE_RATE, WakeListener, after_name
from audio.tone import play_ring, play_tone

from core import alerts
from core.greetings import without_greeting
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
        console.print(f"[green]Lumi:[/green] {message}\n")
        time.sleep(1)  # let the chimes finish
        speak(message)
        listener.reset(audio_queue)

def main():
    console.print("[bold cyan]Lumi Assistant v0.1[/bold cyan]")

    # Voice
    start_kitten()

    # Wake word
    listener = WakeListener()

    # STT
    stt = STT("small")

    def hear_sentence():
        audio = record_command(0, **DICTATION)
        return "" if audio is None else stt.transcribe(audio)

    dictation_skill.hear = hear_sentence

    for alert in alerts.missed():
        speak(f"While I was off, you missed your {alert.kind}{': ' + alert.name if alert.name else ''}")

    console.print(f"[green]Listening for: {', '.join(listener.names)}[/green]\n")

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype='int16',
        blocksize=BLOCKSIZE,
        callback=audio_callback
    ):
        while True:
            audio = audio_queue.get()
            audio = np.squeeze(audio)

            ring_if_due(listener)
            wakeword = listener.hear(audio)
            if not wakeword:
                continue

            was_ringing = alerts.stop_ringing()
            tone_seconds = play_tone()
            console.print(f"\n[bold green]Wake word detected:[/bold green] {wakeword}")

            # Record command
            before = np.concatenate(listener.recent)
            audio = record_command(tone_seconds)

            # Transcribe
            text = transcribe_command(stt, before, audio)

            console.print(f"[cyan]You said:[/cyan] {text}")

            if was_ringing and not text:
                listener.reset(audio_queue)
                continue

            response, then = route_command(text)

            console.print(f"[green]Lumi:[/green] {response}\n")
            speak(response)
            if then:
                forget_audio()
                then()

            time.sleep(1)

            # Forget everything heard while busy, including Lumi's own voice
            listener.reset(audio_queue)

if __name__ == "__main__":
    main()

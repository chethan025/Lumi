import time
import queue
import numpy as np
import sounddevice as sd
import soundfile as sf
from faster_whisper.vad import get_speech_timestamps
from rich.console import Console

from audio.stt import STT
from audio.tts import speak, start_kitten
from audio.listener import BLOCKSIZE, SAMPLE_RATE, WakeListener
from audio.tone import play_tone

from core.greetings import without_greeting
from core.router import route_command


console = Console()

PAUSE_SECONDS = 0.8  # how long you must stop talking before Lumi answers
START_SECONDS = 4  # how long to wait for you to start
MAX_SECONDS = 12  # stop here even if it still hears talking, such as a TV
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

def record_command(tone_seconds):
    """Record until you stop talking. tone_seconds: how long Lumi's own greeting is playing."""
    console.print("[yellow]Listening for command...[/yellow]")

    # Read from the running stream, so nothing said straight after the wake word is lost
    blocks = []
    greeting_ends = tone_seconds + 0.3  # with some room for it to reach the microphone
    while True:
        blocks += [audio_queue.get() for _ in range(CHECK_BLOCKS)]
        audio = np.concatenate(blocks)
        seconds = len(audio) / SAMPLE_RATE

        spoke_until = last_speech(audio[:, 0])
        if spoke_until > greeting_ends:
            done = seconds - spoke_until >= PAUSE_SECONDS
        else:
            done = seconds >= greeting_ends + START_SECONDS
        if done or seconds >= MAX_SECONDS:
            break

    filename = "command.wav"
    sf.write(filename, audio, SAMPLE_RATE)

    return filename

def main():
    console.print("[bold cyan]Lumi Assistant v0.1[/bold cyan]")

    # Voice
    start_kitten()

    # Wake word
    listener = WakeListener()

    # STT
    stt = STT("small")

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

            wakeword = listener.hear(audio)
            if not wakeword:
                continue

            tone_seconds = play_tone()
            console.print(f"\n[bold green]Wake word detected:[/bold green] {wakeword}")

            # Record command
            file = record_command(tone_seconds)

            # Transcribe
            text = without_greeting(stt.transcribe(file))


            console.print(f"[cyan]You said:[/cyan] {text}")

            response, then = route_command(text)

            console.print(f"[green]Lumi:[/green] {response}\n")
            speak(response)
            if then:
                then()

            time.sleep(1)

            # Forget everything heard while busy, including Lumi's own voice
            listener.reset(audio_queue)

if __name__ == "__main__":
    main()

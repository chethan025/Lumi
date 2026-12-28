import time
import queue
import numpy as np
import sounddevice as sd
import soundfile as sf
from rich.console import Console

from audio.stt import STT
from audio.tts import speak
from audio.listener import BLOCKSIZE, SAMPLE_RATE, WakeListener

from core.router import route_command


console = Console()

RECORD_SECONDS = 4

audio_queue = queue.Queue()

def audio_callback(indata, frames, time_info, status):
    if status:
        console.print(f"[red]Audio status:[/red] {status}")
    audio_queue.put(indata.copy())

def record_command():
    console.print("[yellow]Listening for command...[/yellow]")

    # Read from the running stream, so nothing said straight after the wake word is lost
    blocks = [audio_queue.get() for _ in range(RECORD_SECONDS * SAMPLE_RATE // BLOCKSIZE)]
    audio = np.concatenate(blocks)

    filename = "command.wav"
    sf.write(filename, audio, SAMPLE_RATE)

    return filename

def main():
    console.print("[bold cyan]Lumi Assistant v0.1[/bold cyan]")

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

            console.print(f"\n[bold green]Wake word detected:[/bold green] {wakeword}")

            # Record command
            file = record_command()

            # Transcribe
            text = stt.transcribe(file)


            console.print(f"[cyan]You said:[/cyan] {text}")

            response = route_command(text)

            console.print(f"[green]Lumi:[/green] {response}\n")
            speak(response)

            time.sleep(1)

            # Forget everything heard while busy, including Lumi's own voice
            listener.reset(audio_queue)

if __name__ == "__main__":
    main()

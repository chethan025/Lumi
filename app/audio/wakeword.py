"""Try out the wake word on its own.

Run from the app/ folder: python -m audio.wakeword
"""
import queue
import numpy as np
import sounddevice as sd
from rich.console import Console

from audio.listener import BLOCKSIZE, SAMPLE_RATE, WakeListener

console = Console()

audio_queue = queue.Queue()

def audio_callback(indata, frames, time_info, status):
    if status:
        console.print(f"[red]Audio status:[/red] {status}")
    audio_queue.put(indata.copy())

def main():
    console.print("[bold cyan]Lumi Wake Engine[/bold cyan]")
    console.print("[yellow]Loading wake word model...[/yellow]")

    listener = WakeListener()

    console.print(f"[green]Listening for: {', '.join(listener.names)}[/green]\n")

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype='int16',
        blocksize=BLOCKSIZE,
        callback=audio_callback
    ):
        while True:
            wakeword = listener.hear(np.squeeze(audio_queue.get()))
            if wakeword:
                console.print(f"[bold green]Heard {wakeword}[/bold green]")
                listener.reset()

if __name__ == "__main__":
    main()

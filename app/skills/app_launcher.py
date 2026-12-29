import re
import subprocess

# What you might say, the name Lumi says back, and the command to run
APPS = [
    (r"firefox|browser", "Firefox", ["firefox"]),
    (r"terminal|kitty", "the terminal", ["kitty"]),
    (r"vs ?code|visual studio|code editor", "VS Code", ["code"]),
    (r"spotify", "Spotify", ["spotify"]),
    (r"discord", "Discord", ["flatpak", "run", "com.discordapp.Discord"]),
    (r"files|file manager", "Files", ["nautilus"]),
    (r"calculator", "Calculator", ["gnome-calculator"]),
    (r"settings", "Settings", ["gnome-control-center"]),
]

def open_app(text):
    for pattern, name, command in APPS:
        if re.search(rf"\b({pattern})\b", text):
            try:
                # Its own session, so the app stays open when Lumi stops
                subprocess.Popen(command, start_new_session=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError:
                return f"I couldn't open {name}. Is it installed?"
            return f"Opening {name}"

    return "I don't know how to open that yet."

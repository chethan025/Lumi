import subprocess

def launch(command, name):
    try:
        subprocess.Popen([command])
    except OSError:
        return f"I couldn't open {name}. Is it installed?"

    return f"Opening {name}"

def open_app(text):
    if "firefox" in text:
        return launch("firefox", "Firefox")

    if "terminal" in text:
        return launch("gnome-terminal", "Terminal")

    return "I don't know how to open that yet."

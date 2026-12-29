import subprocess

APP_MAP = {
    "firefox": "firefox",
    "chrome": "google-chrome",
    "terminal": "gnome-terminal",
    "code": "code",
    "vscode": "code"
}

def open_app(app_name):
    app_name = app_name.lower()

    for key in APP_MAP:
        if key in app_name:
            subprocess.Popen([APP_MAP[key]])
            return f"Opening {key}"

    return f"I don't know how to open {app_name}"
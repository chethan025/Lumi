"""Lumi's window. Starts the assistant and shows what it's doing.

Run with the system Python, which has GTK: /usr/bin/python3 app/ui/lumi_app.py
With --hidden it starts without a window. Closing the window doesn't stop Lumi; Quit in the menu does.
"""
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk

APP_FOLDER = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP_FOLDER))

from config import PROJECT_ROOT
from ui.face import Face

APP_ID = "com.chethan.Lumi"  # also the name of the .desktop file and icon
LOG = PROJECT_ROOT / "data" / "logs" / "lumi.log"
VENV = PROJECT_ROOT / ".venv"
# The Python that has Lumi's packages: .venv if they're installed there, otherwise the system's
PYTHON = VENV / "bin" / "python" if any(VENV.glob("lib/python*/site-packages/openwakeword")) else Path(sys.executable)
AUTOSTART = Path(GLib.get_user_config_dir()) / "autostart" / f"{APP_ID}.desktop"
LAUNCHER = Path(GLib.get_user_data_dir()) / "applications" / f"{APP_ID}.desktop"
RETRIES = 3  # after a crash, such as when sound isn't ready yet at login
RETRY_SECONDS = 5
SHOWN_ALERTS = 3
# Kitten, her voice, is only loaded when there's a new reply to make (audio/tts.py)
VOICE_STATES = {
    "asleep": ("TTS asleep", "Not loaded, so it uses no GPU memory. Recorded replies still work. A new reply wakes it."),
    "waking": ("TTS waking up…", "Loading. This takes about 15 seconds."),
    "working": ("TTS working…", "Making a new reply"),
    "idle": ("TTS idle", "Loaded and ready. It goes to sleep after a while without new replies."),
    "unavailable": ("Backup TTS", "Kitten isn't available, so Piper speaks. Open the log to see why."),
}
HOLD_SECONDS = 3  # how long she keeps her expression after speaking

CSS = """
window.lumi { background: #1b1613; color: #f7ecdb; }
window.lumi headerbar, window.lumi toolbarview > .top-bar { background: transparent; box-shadow: none; border: none; }
.status { color: #b9a78f; font-size: 14px; }
.voice { color: #b9a78f; font-size: 13px; }
.voice .dot { font-size: 11px; }
.voice .asleep { color: #75685a; }
.voice .waking, .voice .working { color: #ffd36b; }
.voice .idle { color: #8fd694; }
.voice .unavailable { color: #ff9b7a; }
.heard { color: #b9a78f; font-size: 16px; }
.reply { font-size: 23px; font-weight: 700; }
.alerts { background: #28211c; border-radius: 16px; padding: 6px 16px; }
.alerts label { font-size: 15px; }
.alerts .left { color: #ffd36b; font-weight: 700; font-feature-settings: "tnum"; }
entry.ask { background: #28211c; color: #f7ecdb; border-radius: 16px; min-height: 46px; padding: 0 14px; font-size: 15px; }
entry.ask:focus-within { outline-color: #ffd36b; }
"""

class Lumi(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.window = self.assistant = None
        self.alerts = []
        self.failures = 0
        self.stopping = False
        self.microphone_on = True
        self.clock = 0
        self.hold_until = self.holding = 0
        self.mood = "off"

    def do_startup(self):
        Adw.Application.do_startup(self)
        self.hold()  # keep running without a window
        self.get_style_manager().set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        css = Gtk.CssProvider()
        css.load_from_string(CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)  # above custom themes

        for name, run in (("restart", self.restart), ("log", self.open_log), ("quit", self.stop_everything)):
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", lambda *_, run=run: run())
            self.add_action(action)
        self.set_accels_for_action("app.quit", ["<Control>q"])
        self.set_accels_for_action("window.close", ["<Control>w"])

        login = Gio.SimpleAction.new_stateful("login", None, GLib.Variant("b", AUTOSTART.exists()))
        login.connect("change-state", self.change_login)
        self.add_action(login)

        self.build_window()
        self.start_assistant()

    def do_command_line(self, line):
        if "--hidden" not in line.get_arguments():
            self.window.present()
        return 0

    # The window

    def build_window(self):
        self.window = Adw.ApplicationWindow(application=self, title="Lumi", default_width=400, default_height=640,
                                            width_request=340, height_request=520, hide_on_close=True)
        self.window.add_css_class("lumi")
        self.window.connect("map", self.start_clock)
        self.window.connect("unmap", self.stop_clock)

        self.microphone = Gtk.Button(icon_name="audio-input-microphone-symbolic", tooltip_text="Turn the microphone off")
        self.microphone.connect("clicked", lambda *_: self.send(microphone=not self.microphone_on))
        menu = Gio.Menu()
        first, last = Gio.Menu(), Gio.Menu()
        first.append("Start when I log in", "app.login")
        first.append("Restart Lumi", "app.restart")
        first.append("Open the log", "app.log")
        last.append("Quit Lumi", "app.quit")
        menu.append_section(None, first)
        menu.append_section(None, last)
        header = Adw.HeaderBar(show_title=False)
        header.pack_start(self.microphone)
        self.voice_dot, self.voice_text = Gtk.Label(label="●"), Gtk.Label()
        self.voice = Gtk.Box(spacing=6)
        self.voice.add_css_class("voice")
        self.voice.append(self.voice_dot)
        self.voice.append(self.voice_text)
        header.pack_start(self.voice)
        header.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu, tooltip_text="Menu", primary=True))

        self.face = Face()
        self.status = self.label("status")
        self.heard = self.label("heard", lines=2)
        self.reply = self.label("reply", lines=5)
        words = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, height_request=130)
        for label in (self.status, self.heard, self.reply):
            words.append(label)

        self.alert_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, visible=False)
        self.alert_box.add_css_class("alerts")
        self.entry = Gtk.Entry(placeholder_text="Or type it here", secondary_icon_name="go-next-symbolic",
                               secondary_icon_tooltip_text="Send")
        self.entry.add_css_class("ask")
        self.entry.connect("activate", self.ask)
        self.entry.connect("icon-press", lambda *_: self.ask())

        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14,
                       margin_start=20, margin_end=20, margin_bottom=20)
        for child in (self.face, words, self.alert_box, self.entry):
            page.append(child)
        view = Adw.ToolbarView(content=page)
        view.add_top_bar(header)
        self.window.set_content(view)
        self.microphone.grab_focus()

    def label(self, style, lines=1):
        label = Gtk.Label(wrap=True, justify=Gtk.Justification.CENTER, lines=lines, ellipsize=3, max_width_chars=30)
        label.add_css_class(style)
        return label

    def show(self, status, mood, moving=None):
        if self.holding:
            GLib.source_remove(self.holding)
            self.holding = 0
        self.hold_until = 0
        self.mood = mood
        self.status.set_text(status)
        self.face.show(mood, moving)

    def show_voice(self, state):
        text, explanation = VOICE_STATES[state]
        self.voice_dot.set_css_classes(["dot", state])
        self.voice_text.set_text(text)
        self.voice.set_tooltip_text(explanation)
        self.voice.set_visible(True)

    def ask(self, *_):
        text = self.entry.get_text().strip()
        if text and self.send(say=text):
            self.entry.set_text("")

    def start_clock(self, *_):
        self.show_alerts()
        self.clock = self.clock or GLib.timeout_add_seconds(1, self.show_alerts)

    def stop_clock(self, *_):
        if self.clock:
            GLib.source_remove(self.clock)
            self.clock = 0

    def show_alerts(self):
        while child := self.alert_box.get_first_child():
            self.alert_box.remove(child)
        for alert in self.alerts[:SHOWN_ALERTS]:
            left = max(0, round(alert["due"] - time.time()))
            if alert["kind"] == "timer":
                hours, minutes = left // 3600, left // 60 % 60
                when = f"{hours}:{minutes:02}:{left % 60:02}" if hours else f"{minutes}:{left % 60:02}"
            else:
                due = time.localtime(alert["due"])
                today = due[:3] == time.localtime()[:3]
                when = time.strftime("%-I:%M %p" if today else "%a %-I:%M %p", due)
            name = alert["name"] if alert["kind"] == "reminder" else f"{alert['name']} {alert['kind']}".strip()
            row = Gtk.Box(spacing=12, margin_top=7, margin_bottom=7)
            row.append(Gtk.Label(label=name[:1].upper() + name[1:], xalign=0, hexpand=True, ellipsize=3))
            count = Gtk.Label(label=when)
            count.add_css_class("left")
            row.append(count)
            self.alert_box.append(row)
        if len(self.alerts) > SHOWN_ALERTS:
            self.alert_box.append(Gtk.Label(label=f"and {len(self.alerts) - SHOWN_ALERTS} more", xalign=0, margin_bottom=7))
        self.alert_box.set_visible(bool(self.alerts))
        return True

    # The assistant

    def start_assistant(self):
        self.show("Waking up…", "off")
        self.show_voice("asleep")
        self.microphone_on = True
        self.microphone.set_sensitive(False)
        self.entry.set_sensitive(False)
        LOG.parent.mkdir(parents=True, exist_ok=True)
        # pip puts programs here, such as piper, and apps started from the desktop may not look there
        programs = f"{PYTHON.parent}:{Path.home() / '.local' / 'bin'}"
        env = {**os.environ, "LUMI_APP": "1", "PYTHONUNBUFFERED": "1", "PATH": f"{programs}:{os.environ['PATH']}"}
        self.already_running = False
        try:
            with open(LOG, "w") as log:
                self.assistant = subprocess.Popen(
                    [PYTHON, APP_FOLDER / "assistant.py"], cwd=PROJECT_ROOT, env=env, text=True,
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=log)
        except OSError as error:
            self.show(f"Couldn't start: {error.strerror}. See Installation in the README.", "sad")
            return False
        threading.Thread(target=self.follow, args=(self.assistant,), daemon=True).start()
        return False

    def follow(self, assistant):
        for line in assistant.stdout:
            GLib.idle_add(self.on_event, assistant, json.loads(line))
        assistant.wait()
        GLib.idle_add(self.on_stopped, assistant)

    def send(self, **command):
        """Returns True if the assistant got it."""
        try:
            self.assistant.stdin.write(json.dumps(command) + "\n")
            self.assistant.stdin.flush()
            return True
        except (AttributeError, OSError):
            return False

    def on_event(self, assistant, details):
        if assistant is not self.assistant:
            return
        event = details["event"]
        if event == "waiting":
            self.failures = 0
            self.microphone.set_sensitive(True)
            self.entry.set_sensitive(True)
            self.show_waiting()
        elif event == "listening":
            self.heard.set_text("")
            self.reply.set_text("")
            self.show("Listening…", "awake", "listening")
        elif event == "dictating":
            self.show("Typing what you say. Say “stop dictation” to finish.", "awake", "listening")
        elif event == "thinking":
            self.heard.set_text(f"“{details['text']}”" if details["text"] else "")
            self.reply.set_text("")
            self.show("Thinking…", "thinking", "thinking")
        elif event == "speaking":
            self.reply.set_text(details["text"])
            self.show("", details["emotion"] or "awake", "speaking")
        elif event == "spoke":
            self.face.show(self.mood)  # the same expression, with her mouth closed
            self.hold_until = time.monotonic() + HOLD_SECONDS
        elif event == "voice":
            self.show_voice(details["state"])
        elif event == "alerts":
            self.alerts = details["alerts"]
            self.show_alerts()
        elif event == "microphone":
            self.microphone_on = details["on"]
            self.microphone.set_icon_name(
                "audio-input-microphone-symbolic" if self.microphone_on else "microphone-disabled-symbolic")
            self.microphone.set_tooltip_text(f"Turn the microphone {'off' if self.microphone_on else 'on'}")
            self.show_waiting()
        elif event == "already_running":
            self.already_running = True

    def show_waiting(self):
        status, mood = ("Say “Lumi”", "bored") if self.microphone_on else ("The microphone is off", "off")
        left = self.hold_until - time.monotonic()
        if left <= 0:
            self.show(status, mood)
            return
        # She's ready to listen already, but her face takes its time
        self.status.set_text(status)
        if not self.holding:
            self.holding = GLib.timeout_add(int(left * 1000) + 1, self.stop_holding)

    def stop_holding(self):
        self.holding = self.hold_until = 0
        self.show_waiting()
        return False

    def on_stopped(self, assistant):
        if assistant is not self.assistant or self.stopping:
            return
        self.assistant = None
        self.voice.set_visible(False)
        self.microphone.set_sensitive(False)
        self.entry.set_sensitive(False)
        self.failures += 1
        if self.already_running:
            self.show("Lumi is already running in a terminal. Stop it there, then choose Restart Lumi in the menu.", "mundane")
        elif self.failures <= RETRIES:
            self.show("Something went wrong. Trying again…", "nervous")
            GLib.timeout_add_seconds(RETRY_SECONDS, lambda: self.start_assistant() if self.assistant is None else False)
        else:
            self.show("Lumi keeps stopping. Choose Open the log in the menu to see why.", "sad")

    def stop_assistant(self):
        assistant, self.assistant = self.assistant, None
        if assistant:
            assistant.terminate()
            try:
                assistant.wait(5)
            except subprocess.TimeoutExpired:
                assistant.kill()

    # The menu

    def restart(self):
        self.stop_assistant()
        self.failures = 0
        self.heard.set_text("")
        self.reply.set_text("")
        self.start_assistant()

    def open_log(self):
        Gtk.FileLauncher(file=Gio.File.new_for_path(str(LOG))).launch(self.window, None, None)

    def change_login(self, action, on):
        if on.get_boolean():
            if not LAUNCHER.exists():
                self.status.set_text("Run tools/desktop/install.sh first.")
                return
            AUTOSTART.parent.mkdir(parents=True, exist_ok=True)
            AUTOSTART.write_text(LAUNCHER.read_text().replace("lumi_app.py\"", "lumi_app.py\" --hidden"))
        else:
            AUTOSTART.unlink(missing_ok=True)
        action.set_state(on)

    def stop_everything(self):
        self.stopping = True
        self.quit()

    def do_shutdown(self):
        self.stopping = True
        self.stop_assistant()
        Adw.Application.do_shutdown(self)


if __name__ == "__main__":
    GLib.set_prgname(APP_ID)
    sys.exit(Lumi().run(sys.argv))

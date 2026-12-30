"""Types into the focused window through the desktop portal, which works on GNOME with Wayland.

GNOME asks for permission the first time, then remembers it.
"""
from config import KEYBOARD_TOKEN

NAME, PATH = "org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop"
REMOTE = "org.freedesktop.portal.RemoteDesktop"
KEYBOARD = 1
KEEP_PERMISSION = 2  # until you take it away in Settings
ANSWER_SECONDS = 60  # time to answer the permission question


def key_for(character):
    """The key symbol for a character, as X11 and Wayland number them."""
    if character == "\n":
        return 0xFF0D
    code = ord(character)
    return code if 0x20 <= code <= 0x7E or 0xA0 <= code <= 0xFF else 0x01000000 | code


class Keyboard:
    def __init__(self):
        self.bus = self.session = None
        self.requests = 0

    def call(self, method, signature, *values):
        from gi.repository import Gio, GLib
        return self.bus.call_sync(NAME, PATH, REMOTE, method, GLib.Variant(signature, values),
                                  None, Gio.DBusCallFlags.NONE, 5000)

    def ask(self, method, signature, *values, options=None):
        """Call a method whose answer arrives later. Returns the answer, or None if refused."""
        from gi.repository import Gio, GLib
        self.requests += 1
        token = f"lumi_key_{self.requests}"
        sender = self.bus.get_unique_name()[1:].replace(".", "_")
        loop, answer = GLib.MainLoop(), []

        def on_response(connection, name, path, interface, signal, parameters):
            code, results = parameters.unpack()
            answer.append(results if code == 0 else None)
            loop.quit()

        listening = self.bus.signal_subscribe(
            None, "org.freedesktop.portal.Request", "Response",
            f"{PATH}/request/{sender}/{token}", None, Gio.DBusSignalFlags.NONE, on_response)
        timer = GLib.timeout_add_seconds(ANSWER_SECONDS, loop.quit)
        try:
            self.call(method, signature, *values, {"handle_token": GLib.Variant("s", token), **(options or {})})
            loop.run()
        finally:
            self.bus.signal_unsubscribe(listening)
            if answer:
                GLib.source_remove(timer)
        return answer[0] if answer else None

    def connect(self):
        """Returns True when it's ready to type."""
        if self.session:
            return True
        try:
            from gi.repository import Gio, GLib
        except ImportError:
            return False

        try:
            self.bus = Gio.bus_get_sync(Gio.BusType.SESSION)
            created = self.ask("CreateSession", "(a{sv})", options={"session_handle_token": GLib.Variant("s", "lumi")})
            if not created:
                return False
            session = created["session_handle"]
            options = {"types": GLib.Variant("u", KEYBOARD), "persist_mode": GLib.Variant("u", KEEP_PERMISSION)}
            if KEYBOARD_TOKEN.exists():
                options["restore_token"] = GLib.Variant("s", KEYBOARD_TOKEN.read_text())
            if self.ask("SelectDevices", "(oa{sv})", session, options=options) is None:
                return False
            started = self.ask("Start", "(osa{sv})", session, "")
            if not started or not started.get("devices", 0) & KEYBOARD:
                return False
        except GLib.Error as error:
            print(f"Can't type: {error.message}")
            return False

        if started.get("restore_token"):
            KEYBOARD_TOKEN.parent.mkdir(parents=True, exist_ok=True)
            KEYBOARD_TOKEN.write_text(started["restore_token"])
        self.session = session
        return True

    def press(self, *keys):
        """A shortcut such as Control and W, sent to the focused window. Returns False if it couldn't."""
        if not self.connect():
            return False
        from gi.repository import GLib
        try:
            for key, pressed in [(key, 1) for key in keys] + [(key, 0) for key in reversed(keys)]:
                self.call("NotifyKeyboardKeysym", "(oa{sv}iu)", self.session, {}, key, pressed)
        except GLib.Error as error:
            print(f"Can't press keys: {error.message}")
            self.session = None  # ask again next time
            return False
        return True

    def type(self, text):
        """Returns False if it couldn't type."""
        if not self.connect():
            return False
        from gi.repository import GLib
        try:
            for character in text:
                for pressed in (1, 0):
                    self.call("NotifyKeyboardKeysym", "(oa{sv}iu)", self.session, {}, key_for(character), pressed)
        except GLib.Error as error:
            print(f"Can't type: {error.message}")
            self.session = None  # ask again next time
            return False
        return True

from pathlib import Path

def take_screenshot(text):
    """Asks the desktop for a screenshot, the only way that works on GNOME with Wayland."""
    try:
        from gi.repository import Gio, GLib
    except ImportError:
        return "Screenshots need an extra package. See the read me."

    loop = GLib.MainLoop()
    saved = []

    def on_response(connection, sender, path, interface, signal, parameters):
        code, results = parameters.unpack()
        if code == 0:
            saved.append(results["uri"])
        loop.quit()

    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        # The answer arrives later, at an address made from our bus name and this token
        token = "lumi"
        sender = bus.get_unique_name()[1:].replace(".", "_")
        listening = bus.signal_subscribe(
            None, "org.freedesktop.portal.Request", "Response",
            f"/org/freedesktop/portal/desktop/request/{sender}/{token}",
            None, Gio.DBusSignalFlags.NONE, on_response)
        bus.call_sync(
            "org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop",
            "org.freedesktop.portal.Screenshot", "Screenshot",
            GLib.Variant("(sa{sv})", ("", {"handle_token": GLib.Variant("s", token),
                                           "interactive": GLib.Variant("b", False)})),
            None, Gio.DBusCallFlags.NONE, 5000)
    except GLib.Error:
        return "I couldn't take a screenshot."

    timer = GLib.timeout_add_seconds(30, loop.quit)  # time to answer the permission question
    loop.run()
    bus.signal_unsubscribe(listening)
    if not saved:
        return "I couldn't take a screenshot."
    GLib.source_remove(timer)

    folder = Path(GLib.filename_from_uri(saved[0])[0]).parent.name
    return f"Screenshot saved in {folder}"

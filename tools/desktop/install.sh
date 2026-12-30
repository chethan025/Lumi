#!/usr/bin/env bash
# Add Lumi to your apps, and start it when you log in. Run it again if you move the project.
# To remove: tools/desktop/install.sh remove
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
ID=com.chethan.Lumi
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICONS="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/scalable/apps"
AUTOSTART="${XDG_CONFIG_HOME:-$HOME/.config}/autostart"

if [ "${1:-}" = remove ]; then
    rm -f "$APPS/$ID.desktop" "$AUTOSTART/$ID.desktop" "$ICONS/$ID.svg"
    echo "Removed Lumi from your apps."
    exit
fi

/usr/bin/python3 -c 'import gi; gi.require_version("Adw", "1"); from gi.repository import Adw' 2>/dev/null \
    || { echo "Install GTK first: sudo dnf install python3-gobject gtk4 libadwaita"; exit 1; }

mkdir -p "$APPS" "$ICONS" "$AUTOSTART"
cp "$HERE/$ID.svg" "$ICONS/"

launcher() {  # launcher [options]
    cat << END
[Desktop Entry]
Type=Application
Name=Lumi
Comment=Your voice assistant
Exec=/usr/bin/python3 "$ROOT/app/ui/lumi_app.py"${1:+ $1}
Icon=$ID
Categories=Utility;GTK;
Keywords=voice;assistant;timer;
StartupWMClass=$ID
END
}
launcher > "$APPS/$ID.desktop"
launcher --hidden > "$AUTOSTART/$ID.desktop"
echo "Done. Lumi is in your apps, and starts when you log in."

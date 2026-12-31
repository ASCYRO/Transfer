#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
output=$(realpath -m "${1:-../../out/packages/transfer/qa}")
mkdir -p "$output"
export HOME=$(mktemp -d)
trap 'rm -rf -- "$HOME"' EXIT
export XDG_RUNTIME_DIR="$HOME/run" XDG_DATA_HOME=$HOME/.local/share XDG_CONFIG_HOME=$HOME/.config XDG_CACHE_HOME=$HOME/.cache
mkdir -m700 "$XDG_RUNTIME_DIR"
export GDK_BACKEND=x11 GIO_USE_VFS=local GTK_THEME=Adwaita GSK_RENDERER=cairo GTK_A11Y=none GSETTINGS_BACKEND=memory
unset GNOME_KEYRING_CONTROL WAYLAND_DISPLAY DBUS_SESSION_BUS_ADDRESS
export output
export TRANSFER_LANGUAGE=${TRANSFER_LANGUAGE:-de}
export LANGUAGE="$TRANSFER_LANGUAGE"
xvfb-run -a -s '-screen 0 1160x786x24' dbus-run-session -- bash -ec '
echo test | gnome-keyring-daemon --unlock --components=secrets >/dev/null
TRANSFER_TEST_KEYRING=isolated python3 -B -m unittest -v test_transfer test_cloud
TRANSFER_EDITOR=1 TRANSFER_TEST_RESULT=1 TRANSFER_SCREENSHOT="$output/transfer-test.png" python3 -B preview.py
TRANSFER_EDITOR=1 TRANSFER_GITHUB=1 TRANSFER_SCREENSHOT="$output/transfer-github.png" python3 -B preview.py
TRANSFER_EDITOR=1 TRANSFER_NEXTCLOUD=1 GTK_THEME=Adwaita:dark TRANSFER_SCREENSHOT="$output/transfer-nextcloud.png" python3 -B preview.py
TRANSFER_CHOOSER=1 TRANSFER_SCREENSHOT="$output/transfer-language.png" python3 -B preview.py
TRANSFER_HELP=start TRANSFER_SCREENSHOT="$output/transfer-hilfe.png" python3 -B preview.py
TRANSFER_HELP=SMB GTK_THEME=Adwaita:dark TRANSFER_SCREENSHOT="$output/transfer-hilfe-nas.png" python3 -B preview.py
TRANSFER_NAS=1 TRANSFER_EDITOR=1 TRANSFER_SCREENSHOT="$output/transfer-nas.png" python3 -B preview.py
TRANSFER_SCREENSHOT="$output/transfer-hell.png" python3 -B preview.py
TRANSFER_NAS=1 GTK_THEME=Adwaita:dark TRANSFER_SCREENSHOT="$output/transfer-dunkel.png" python3 -B preview.py
'

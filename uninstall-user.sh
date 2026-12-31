#!/bin/bash
set -euo pipefail
base="$HOME/.local"
data=${XDG_DATA_HOME:-$base/share}
dest="$base/opt/ascyro-transfer"
id=org.ascyro.Transfer
if [[ -L "$dest" || ! -f "$dest/main.py" ]] || ! grep -Fq 'ascyro-transfer/main.py' "$base/bin/transfer"; then
    echo "Keine passende Benutzerinstallation gefunden." >&2
    exit 1
fi
rm -f -- "$base/bin/transfer" "$data/applications/$id.desktop" \
    "$data/icons/hicolor/scalable/apps/$id.svg" "$data/metainfo/$id.metainfo.xml"
rm -f -- "$dest"/{LICENSE,main.py,backend.py,help_view.py,cloud.py,style.css,style-dark.css,code.svg,folder.svg,harz.svg,harz-dark.svg,picture.svg,web.svg,org.ascyro.Transfer.svg,uninstall-user.sh}
rmdir --ignore-fail-on-non-empty "$dest"
if command -v update-desktop-database >/dev/null; then update-desktop-database "$data/applications"; fi
echo "Transfer wurde entfernt. Die Schlüsselbundprofile bleiben erhalten."

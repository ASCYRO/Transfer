#!/bin/bash
set -euo pipefail
cd -P -- "$(dirname "$0")"
language=$(/usr/bin/python3 -IB transfer_language.py)
base="$HOME/.local"
data=${XDG_DATA_HOME:-$base/share}
dest="$base/opt/ascyro-transfer"
id=org.ascyro.Transfer
entry="$data/applications/$id.desktop"
launcher="$base/bin/transfer"
if [[ -e "$launcher" || -L "$launcher" ]]; then
    if [[ -L "$launcher" ]] || ! grep -Fq 'ascyro-transfer/main.py' "$launcher"; then
        if [[ $language == de ]]; then
            echo "Vorhandener fremder Starter bleibt unverändert: $launcher" >&2
        else
            echo "Leaving the existing launcher unchanged: $launcher" >&2
        fi
        exit 1
    fi
fi
/usr/bin/python3 -I check.py
/usr/bin/python3 -I main.py --version
install -d "$dest" "$base/bin" "$data/applications"
install -m644 backend.py main.py help_view.py help_en.py transfer_language.py cloud.py LICENSE style.css style-dark.css *.svg "$dest/"
install -m755 uninstall-user.sh "$dest/"
install -Dm644 "$id.svg" "$data/icons/hicolor/scalable/apps/$id.svg"
install -Dm644 "$id.metainfo.xml" "$data/metainfo/$id.metainfo.xml"
cat > "$launcher" <<'END'
#!/bin/sh
exec /usr/bin/python3 -IB "$HOME/.local/opt/ascyro-transfer/main.py" "$@"
END
chmod 755 "$launcher"
/usr/bin/python3 -I - "$launcher" "$entry" <<'PY'
import sys
from pathlib import Path
launcher, dest = sys.argv[1:]
if '\n' in launcher or '\r' in launcher:
    sys.path.insert(0, ".")
    from transfer_language import LANG
    sys.exit("Ungültiger Installationspfad." if LANG == "de" else "Invalid installation path.")
path = ''.join('\\' + ch if ch in '\\"$`' else ch for ch in launcher)
path = path.replace('\\', '\\\\').replace('%', '%%')
source = Path('org.ascyro.Transfer.desktop').read_text(encoding="utf-8")
Path(dest).write_text(source.replace('Exec=transfer', f'Exec="{path}"'), encoding="utf-8")
PY
if command -v desktop-file-validate >/dev/null; then desktop-file-validate "$entry"; fi
if command -v update-desktop-database >/dev/null; then update-desktop-database "$data/applications"; fi
if [[ $language == de ]]; then
    echo "Transfer ist installiert. Start über das Programmmenü oder $launcher"
else
    echo "Transfer is installed. Start it from the application menu or run $launcher"
fi

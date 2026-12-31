#!/bin/bash
set -euo pipefail
cd -P -- "$(dirname "$0")"
prefix=${1:?Zielverzeichnis fehlt}/usr
id=org.ascyro.Transfer
install -Dm644 backend.py main.py help_view.py help_en.py transfer_language.py cloud.py style.css style-dark.css *.svg -t "$prefix/lib/ascyro-transfer"
install -Dm755 transfer "$prefix/bin/transfer"
install -Dm644 "$id.desktop" "$prefix/share/applications/$id.desktop"
install -Dm644 "$id.svg" "$prefix/share/icons/hicolor/scalable/apps/$id.svg"
install -Dm644 "$id.metainfo.xml" "$prefix/share/metainfo/$id.metainfo.xml"
install -Dm644 LICENSE "$prefix/share/doc/ascyro-transfer/copyright"
install -Dm644 README.md "$prefix/share/doc/ascyro-transfer/README.md"

#!/bin/bash
set -euo pipefail
umask 022
cd -P -- "$(dirname "$0")"
version=$(sed -n 's/^VERSION = "\(.*\)"/\1/p' main.py)
test "$version" = "$(awk '/^Version:/{print $2}' transfer.spec)"
out=$(realpath -m "${1:-../../out/packages/transfer/$version}")
mkdir -p "$out"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
id=org.ascyro.Transfer
desktop-file-validate "$id.desktop"
appstreamcli validate --no-net "$id.metainfo.xml"
files=()
src=transfer-$version
mkdir "$work/$src"
install -m644 *.py *.svg *.css *.desktop *.metainfo.xml README.md LICENSE transfer.spec "$work/$src/"
install -m755 *.sh transfer "$work/$src/"
tar --sort=name --owner=0 --group=0 --numeric-owner --mtime="@${SOURCE_DATE_EPOCH:-0}" -C "$work" -cJf "$out/$src.tar.xz" "$src"
files+=("$src.tar.xz")
if command -v dpkg-deb >/dev/null; then
    root="$work/deb"
    bash stage.sh "$root"
    mkdir "$root/DEBIAN"
    cat > "$root/DEBIAN/control" <<META
Package: ascyro-transfer
Version: $version-1
Architecture: all
Section: net
Priority: optional
Maintainer: Mario Gerloff <maintainer@ascyro.org>
Homepage: https://ascyro.de/transfer.html
Depends: python3 (>= 3.11), python3-gi, gir1.2-gtk-4.0 (>= 4.8), gir1.2-secret-1, python3-paramiko (>= 2.12), python3-smbc, ca-certificates, librsvg2-common, adwaita-icon-theme
Recommends: gnome-keyring
X-Ascyro-Name: Transfer
X-Ascyro-Desktop: $id.desktop
X-Ascyro-Icon: $id
X-Ascyro-Category: Network
Description: Transfer – Dateien über SFTP, FTPS, SMB, GitHub oder Nextcloud übertragen
 Lokale Ordner, NAS-Freigaben und Serverordner vergleichen, Serverprofile mit Secret Service
 speichern und jeden Upload im Fenster bestätigen. Die Oberfläche und Offline-Hilfe sind auf Deutsch und Englisch verfügbar. Die Hilfe
 erklärt Verbindungen, Übertragungen und Fehlerbehebung. Transfer prüft gespeicherte Profile im Schlüsselbund. Der Verbindungstest
 zeigt den Fortschritt und meldet Lesezugriff oder Fehler direkt im Dialog.
META
    dpkg-deb --root-owner-group -b "$root" "$out/"
    files+=("ascyro-transfer_${version}-1_all.deb")
fi
if command -v rpmbuild >/dev/null; then
    rpmbuild -bb --define "_tmppath $work" --define "_dbpath $work/rpmdb" --define "_topdir $work/rpmbuild" --define "_sourcedir $out" transfer.spec
    rpmfile="ascyro-transfer-$version-1.noarch.rpm"
    cp "$work/rpmbuild/RPMS/noarch/$rpmfile" "$out/"
    files+=("$rpmfile")
fi
(cd "$out"; sha256sum "${files[@]}" >SHA256SUMS; sha256sum -c SHA256SUMS)

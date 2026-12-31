Name:           ascyro-transfer
Version:        0.6.0
Release:        1
Summary:        Two-pane SFTP, FTPS, SMB, GitHub and Nextcloud file transfer
Summary(de):    Dateien zwischen Rechner, NAS, Server, GitHub und Nextcloud übertragen
License:        MIT
URL:            https://ascyro.de/transfer.html
BuildArch:      noarch
Source0:        transfer-%{version}.tar.xz
Requires:       python3 >= 3.11
Requires:       python3-gobject
Requires:       python3-paramiko >= 2.12
Requires:       python3-smbc
Requires:       gtk4 >= 4.8
Requires:       libsecret
Requires:       librsvg2
Requires:       ca-certificates
Requires:       adwaita-icon-theme
Recommends:     gnome-keyring

%description
Compare folders side by side, save server profiles via Secret Service and
review transfers before uploading files over SFTP, explicit FTPS, SMB, GitHub or Nextcloud.
The connection test displays progress, read access and errors in the editor.
Transfer reads back saved profiles from the keyring to confirm storage.
The interface and searchable offline guide are available in English and German.

%prep
%setup -q -n transfer-%{version}

%install
bash stage.sh "%{buildroot}"

%files
/usr/bin/transfer
/usr/lib/ascyro-transfer
/usr/share/applications/org.ascyro.Transfer.desktop
/usr/share/icons/hicolor/scalable/apps/org.ascyro.Transfer.svg
/usr/share/metainfo/org.ascyro.Transfer.metainfo.xml
/usr/share/doc/ascyro-transfer

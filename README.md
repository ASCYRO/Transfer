# Transfer

**Deutsch** · [English](README.en.md)

Einfacher Dateiübertragungsclient für Linux mit SFTP, FTPS, NAS, GitHub und Nextcloud.

**[Release 0.6.0](https://github.com/ASCYRO/Transfer/releases/tag/v0.6.0)** · [Installation](#installation) · [Bilder](#bilder) · [Pakete bauen](#pakete-bauen) · [Tests](#tests)

Transfer zeigt links deine lokalen Dateien und rechts den verbundenen Server. Wähle Dateien oder Ordner aus und ziehe sie in die andere Spalte. Vor dem Start siehst du, was neu hinzukommt und welche Dateien ersetzt werden. Jeden Upload bestätigst du im Programm.

![Lokale Dateien und SFTP-Server in Transfer](docs/images/transfer-hell.png)

## Sprache

Transfer 0.6.0 übernimmt standardmäßig die Systemsprache. Wähle im Menü **Sprache / Language**, dann **Deutsch**, **English** oder **System**. Speichere die Auswahl und öffne Transfer erneut. Die Oberfläche und die durchsuchbare Offline-Hilfe verwenden dieselbe Sprache. Im Verbindungsdialog öffnet **F1** die passende Anleitung.

![Sprachwahl in Transfer](docs/images/transfer-language.png)

## Installation

Transfer läuft als eigenständige Linux-Anwendung. Die Links in der Tabelle laden das passende Paket direkt aus dem GitHub-Release herunter. Die Pakete sind lokale Builds ohne separate Paketsignatur und ohne eigene Updatequelle.

| System | Download für Version 0.6.0 |
| --- | --- |
| Debian und Ubuntu | [DEB herunterladen](https://github.com/ASCYRO/Transfer/releases/download/v0.6.0/ascyro-transfer_0.6.0-1_all.deb) |
| Fedora | [RPM herunterladen](https://github.com/ASCYRO/Transfer/releases/download/v0.6.0/ascyro-transfer-0.6.0-1.noarch.rpm) |
| Weitere Linux-Distributionen | [TAR.XZ mit Installationsskript herunterladen](https://github.com/ASCYRO/Transfer/releases/download/v0.6.0/transfer-0.6.0.tar.xz) |

Lade [SHA256SUMS](https://github.com/ASCYRO/Transfer/releases/download/v0.6.0/SHA256SUMS) in denselben Ordner. Mit `sha256sum --ignore-missing -c SHA256SUMS` prüfst du die heruntergeladenen Dateien. Verwende bei Updates möglichst dieselbe Installationsart.

## Debian und Ubuntu mit passenden Abhängigkeiten

Öffne im Ordner der heruntergeladenen Datei ein Terminal und installiere das DEB mit APT. Dabei löst APT die Abhängigkeiten auf.

```sh
sudo apt install ./ascyro-transfer_0.6.0-1_all.deb
```

Entfernen mit `sudo apt remove ascyro-transfer`.

## Fedora

```sh
sudo dnf install ./ascyro-transfer-0.6.0-1.noarch.rpm
```

Entfernen mit `sudo dnf remove ascyro-transfer`. Das RPM verwendet Fedora-Paketnamen.

## Andere Linux-Distributionen und Installation im Benutzerkonto

Vorausgesetzt werden Python ab 3.11 unter `/usr/bin/python3`, PyGObject, GTK 4 ab 4.8, libsecret mit GObject-Introspection, Paramiko ab 2.12, CA-Zertifikate, SVG-Unterstützung und Adwaita-Symbole. In der grafischen D-Bus-Sitzung muss ein entsperrbarer Secret Service verfügbar sein, etwa GNOME Keyring. Ein vollständiger GNOME-Desktop ist nicht erforderlich.

```sh
tar -xf transfer-0.6.0.tar.xz
cd transfer-0.6.0
./install-user.sh
```

Der Installer prüft die Python-Komponenten und installiert nur für das aktuelle Konto. Ohne Installation kannst du aus dem entpackten Ordner `/usr/bin/python3 -IB main.py` starten. Entferne eine Benutzerinstallation mit `~/.local/opt/ascyro-transfer/uninstall-user.sh`. Schlüsselbundprofile bleiben erhalten. Zum Löschen einzelner Profile vor der Deinstallation „Server entfernen“ verwenden.

## Hilfe im Programm

Öffne die Offline-Hilfe über das Fragezeichen, das Menü oder F1. Im Verbindungsdialog führt F1 direkt zur ausgewählten Verbindungsart. Strg+F aktiviert die Suche. Esc löscht zuerst den Suchtext und schließt anschließend die Hilfe.

## GitHub und Nextcloud

Unter „＋ Verbindung“ den Dienst auswählen. F1 öffnet die passende Anleitung. Die Profile einschließlich Token oder App-Passwort werden im Schlüsselbund gespeichert.

„Verbindung testen“ zeigt direkt über den Schaltflächen, ob Transfer den Startordner lesen kann. Der Test prüft keine Schreibrechte. Wähle anschließend „Speichern“ und „Verbinden“.

- **GitHub** – Unter Repository `Besitzer/Projekt` oder die GitHub-URL eintragen. Branch leer lassen für den Standardbranch. Das Repository muss bereits einen Commit enthalten. Öffentliches Lesen funktioniert ohne Token. Für private Inhalte einen Fine-grained Token mit „Contents“ für das gewählte Repository verwenden. Zum Hochladen Schreibzugriff erlauben. Vor „Commit erstellen“ Branch und Dateien einschließlich versteckter Dateien auf Geheimnisse prüfen. Ein Auftrag erzeugt bei Änderungen einen Commit und kann Workflows auslösen. Keine Git-Synchronisation, maximal 100 MiB je Datei. Keine leeren Ordner, Links oder .git-Verzeichnisse.
- **Nextcloud** – HTTPS-Basisadresse inklusive Installationspfad oder die WebDAV-Adresse aus den Dateien-Einstellungen verwenden. Unter persönlichen Einstellungen → Sicherheit ein App-Passwort erstellen. Anmeldenamen und App-Passwort eingeben. Startordner relativ zum Kontostamm wählen, etwa `/Fotos`. Ordner direkt in Nextcloud löschen.

## NAS-Freigabe speichern

1. „＋ Verbindung“ öffnen und „NAS (SMB)“ als Protokoll wählen.
2. Einen Profilnamen vergeben, zum Beispiel „Familien-NAS“. Unter NAS-Adresse nur den Gerätenamen oder die IP eintragen. Der Standardport ist 445.
3. Bei der Adresse `smb://nas.local/Fotos/Reisen` lautet die NAS-Adresse `nas.local`, die Freigabe `Fotos` und der Startordner `/Reisen`. Mit `/` öffnest du die oberste Ebene der Freigabe.
4. NAS-Benutzername und Passwort eintragen. Eine Domäne kannst du als `DOMÄNE\Benutzer` angeben. „Verbindung testen“ prüft den Lesezugriff. Danach „Speichern“ wählen.
5. Das Profil in der Auswahlliste wählen und auf „Verbinden“ klicken. Für jede weitere Freigabe kannst du ein eigenes Profil anlegen.

Für SMB benötigt Transfer PySMBC (`python3-smbc` bei Debian und Fedora) und einen aktiven SMB-Dienst auf dem NAS. Eine Einbindung als Laufwerk ist nicht nötig. Transfer erzwingt keine SMB-Verschlüsselung. Nutze SMB nur im vertrauenswürdigen Netz oder über VPN. Ordnerpfade in Transfer beziehen sich auf die ausgewählte Freigabe. Auch die Option `--target` verwendet diesen Bezug.

## Start und Verbindungen

Starte über das Programmmenü oder mit `transfer`, bei der Benutzerinstallation mit `~/.local/bin/transfer`. Bei Problemen prüfe mit `transfer --version`, welcher Starter aufgerufen wird. Die grafische Sitzung kann bei mehreren parallel installierten Versionen den persönlichen Menüeintrag bevorzugen.

Für SFTP und FTPS über „＋ Verbindung“ einen frei gewählten Namen, Host ohne URL-Schema, Port, Benutzer,
Passwort und absolute Startordner eingeben. „Verbindung testen“ prüft auch
die Lesbarkeit des Serverordners. Beim ersten SFTP-Kontakt den SHA256-Fingerabdruck
mit dem beim Betreiber hinterlegten Wert vergleichen. Ein geänderter Schlüssel
wird blockiert. Nach unabhängiger Prüfung ein neues Profil anlegen.
FTPS verwendet explizites TLS, passive Datenverbindungen und MLSD.
SFTP benötigt zum Ersetzen bestehender Dateien die OpenSSH-Erweiterung posix-rename.
Der Server muss temporäre Dateien und Umbenennen erlauben.

Der Profilname ist ein sichtbares Schlüsselbund-Label. Server, Freigabe, Benutzer,
Passwort, Pfade und SSH-Fingerabdruck liegen im geheimen Wert. Einen geschützten
GNOME-Anmeldeschlüsselbund verwenden. Programme mit Zugriff auf denselben
entsperrten Schlüsselbund können Geheimnisse abrufen. Die Bestätigung gilt
innerhalb von Transfer. Sie schützt nicht vor fremden Programmen im Benutzerkonto.

Doppelklick öffnet Ordner. Ein Klick auf den Pfad erlaubt die direkte Eingabe.
Mehrere Einträge auswählen und mit den Pfeilen oder per Ziehen übertragen.
Rechtsklick für Dateiaktionen. Löschen betrifft den angeklickten Eintrag und ist endgültig.
Bei Ordnerübertragung werden versteckte Dateien einbezogen und symbolische Links
übersprungen. Vor jeder Freigabe die Liste überprüfen. Teilweise abgeschlossene
Aufträge behalten bereits übertragene Dateien. Bei Verbindungsverlust können
temporäre Dateien mit Präfix `.transfer-` zurückbleiben. Erneut versuchen
baut eine neue Verbindung auf und zeigt die Liste nochmals zur Bestätigung.

## Upload über die Befehlszeile

```sh
transfer upload --profile "Meine Webseite" --source ./index.html --source ./Bilder --target /htdocs
```

Legt nach Bestätigung im grafischen Fenster `/htdocs/index.html` und
`/htdocs/Bilder` samt Inhalt an. Ziel ist ein vorhandener Ordner.
Ein Auftrag öffnet eine eigene Instanz in der grafischen Benutzersitzung.
Es gibt keine automatische Freigabe. Die JSON-Antwort enthält status und message.
Exitcodes 0 für Erfolg, 1 für Fehler, 2 für Abbruch oder falsche Argumente.

Bei einer Benutzerinstallation ohne `~/.local/bin` im Suchpfad verwende als Befehl `~/.local/bin/transfer`.

## Pakete bauen

`./package.sh "$PWD/dist"` erzeugt das Archiv, mit dpkg-deb das DEB und mit rpmbuild das RPM. Benötigt werden außerdem Bash, GNU tar, xz, desktop-file-utils und appstreamcli. Vergleiche die Prüfsummen im Ausgabeordner mit `sha256sum -c SHA256SUMS`.

## Tests

`./test.sh "$PWD/qa"` nutzt Xvfb, eine eigene D-Bus-Sitzung, ein temporäres Home, einen
Testschlüsselbund und lokale Testserver. Benötigt zusätzlich python3-pil,
openssl, xauth und xvfb. Die Ansichten mit Beispieldaten werden unter
`qa/` gespeichert.


## Bilder

| Verbindung einrichten | Dateien verwalten |
| --- | --- |
| ![GitHub mit Repository und Branch](docs/images/transfer-github.png) | ![Transfer im Dunkelmodus](docs/images/transfer-dunkel.png) |
| ![Nextcloud über WebDAV](docs/images/transfer-nextcloud.png) | ![Erfolgreicher Verbindungstest mit Beispieldaten](docs/images/transfer-test.png) |
| ![NAS-Freigabe speichern](docs/images/transfer-nas.png) | ![NAS-Freigaben in der Hilfe](docs/images/transfer-hilfe-nas.png) |

![Die integrierte Offline-Hilfe](docs/images/transfer-hilfe.png)

## Projekt

ASCYRO, Mario Gerloff · [Transfer für Linux](https://ascyro.de/transfer.html)

## Lizenz

Transfer steht unter der [MIT-Lizenz](LICENSE). Du kannst das Programm nutzen, verändern und weitergeben. Behalte dabei den Urheberrechtsvermerk und den Lizenztext bei. Für die AppStream-Metadaten gilt CC0-1.0. Externe Abhängigkeiten behalten ihre jeweiligen Lizenzen.

Copyright © 2026 Mario Gerloff

"""Language for this Transfer process. Never translate protocol or profile data."""
import os
from pathlib import Path
import tempfile

LANGUAGES = ("system", "de", "en")


def preference_path():
    root = os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(root) / "ascyro-transfer" / "language"


def preference():
    try:
        value = preference_path().read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return "system"
    return value if value in LANGUAGES else "system"


def save_language(value):
    if value not in LANGUAGES:
        raise ValueError(value)
    dest = preference_path()
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as tmp:
        tmp.write(value.encode("ascii"))
    try:
        os.replace(tmp.name, dest)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def language(choice, env):
    if choice in ("de", "en"):
        return choice
    for key in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        if env.get(key):
            for locale in env[key].lower().split(":"):
                code = locale.replace("-", "_").split("_")[0].split(".")[0].split("@")[0]
                if code in ("de", "en"):
                    return code
            if key != "LANGUAGE":
                break
    return "en"


LANG = language(os.getenv("TRANSFER_LANGUAGE") or preference(), os.environ)


def tr(text):
    return EN.get(text, text) if LANG == "en" else text


EN = {
    'TLS-Verbindung oder Zertifikatsprüfung fehlgeschlagen.': 'TLS connection or certificate verification failed.',
    'Anmeldung fehlgeschlagen. Bitte Zugangsdaten prüfen.': 'Sign-in failed. Check your credentials.',
    'Schlüsselbund nicht verfügbar. Bitte entsperren.': 'Keyring unavailable. Please unlock it.',
    'FTPS-Anfrage abgelehnt. Anmeldung, Rechte und MLSD-Unterstützung prüfen.': 'FTPS request rejected. Check your login, permissions and MLSD support.',
    'Name bereits vorhanden.': 'This name is already in use.',
    'Zugriff verweigert.': 'Access denied.',
    'Vorgang fehlgeschlagen. Verbindung, Pfad und Berechtigungen prüfen.': 'Operation failed. Check your connection, path and permissions.',
    'Dieser Rechner': 'This computer',
    'Aktualisieren': 'Refresh',
    'Neuer Ordner': 'New folder',
    'Ordner erstellen': 'Create folder',
    'Eine Ebene höher': 'Up one level',
    'Größe': 'Size',
    'Geändert': 'Modified',
    'Keine Verbindung': 'Not connected',
    'Auf GitHub kannst du Dateien hoch- und herunterladen. Weitere Aktionen findest du auf github.com.': 'You can upload and download files here. For other GitHub actions, go to github.com.',
    'Datei erstellen': 'Create file',
    'Umbenennen': 'Rename',
    'Löschen': 'Delete',
    'Ordner öffnen': 'Open folder',
    'Leerer Ordner': 'Empty folder',
    '%d.%m.%Y, %H:%M': '%Y-%m-%d, %H:%M',
    'Server bearbeiten': 'Edit server',
    'Server entfernen': 'Remove server',
    'Hilfe (F1)': 'Help (F1)',
    'Über Transfer': 'About Transfer',
    'Getrennt': 'Disconnected',
    'Verbinden': 'Connect',
    '＋ Verbindung': '＋ Connection',
    'Hochladen': 'Upload',
    'Herunterladen': 'Download',
    'Erneut versuchen': 'Retry',
    'Warteschlange': 'Queue',
    'Bereit': 'Ready',
    'Abbrechen': 'Cancel',
    'Keine ausstehenden Dateien': 'No pending files',
    'Abbruch angefordert …': 'Cancelling …',
    'Server auswählen': 'Select a server',
    'Profil nicht gefunden.': 'Profile not found.',
    'Bitte zuerst die Verbindung trennen.': 'Disconnect first.',
    'Entfernen': 'Remove',
    'Neue Verbindung': 'New connection',
    'Verbindungsname': 'Connection name',
    'Protokoll': 'Protocol',
    'Serveradresse': 'Server address',
    'Freigabe': 'Share',
    'Benutzername': 'Username',
    'Passwort': 'Password',
    'Lokaler Ordner': 'Local folder',
    'Serverordner': 'Remote folder',
    'z. B. Fotos': 'e.g. Photos',
    'NAS-Adresse': 'NAS address',
    'Cloud-Adresse': 'Cloud address',
    'Startordner': 'Starting folder',
    'GitHub-Token': 'GitHub token',
    'App-Passwort': 'App password',
    'Leer für Standardbranch': 'Leave blank for the default branch',
    'z. B. nas.local': 'e.g. nas.local',
    'z. B. server.example.org': 'e.g. server.example.org',
    'Name oder DOMÄNE\\Name': 'Name or DOMAIN\\Name',
    'Besitzer/Projekt': 'owner/repository',
    '„/“ öffnet die Freigabe. SMB nur im vertrauenswürdigen Netz oder über VPN verwenden.': '“/” opens the root of the share. Use SMB only on a trusted network or over a VPN.',
    'GitHub.com · Für öffentliche Projekte ist Lesen ohne Token möglich. Ein bestätigter Upload erzeugt einen Commit.': 'GitHub.com · Public repositories can be read without a token. Each confirmed upload with changes creates one commit.',
    'HTTPS-Adresse der Nextcloud oder WebDAV-Adresse aus den Dateieinstellungen eintragen. Verwende ein App-Passwort.': 'Enter the Nextcloud HTTPS URL or the WebDAV URL from Files settings. Use an app password.',
    'Zugangsdaten werden im Schlüsselbund der Sitzung gespeichert.': 'Credentials are stored in your session keyring.',
    'Verbindungstest fehlgeschlagen': 'Connection test failed',
    'Speichern fehlgeschlagen': 'Could not save connection',
    'Eine andere Aktion läuft noch. Bitte gleich erneut versuchen.': 'Another operation is in progress. Try again shortly.',
    'Bitte nur den Hostnamen oder die IP-Adresse eingeben.': 'Enter only the hostname or IP address.',
    'Der Port muss zwischen 1 und 65535 liegen.': 'The port must be between 1 and 65535.',
    'Der lokale Ordner ist nicht verfügbar. Bitte den Pfad prüfen.': 'Local folder unavailable. Check the path.',
    'Bitte den Branch prüfen.': 'Check the branch name.',
    'Kopiere die Adresse der Projektseite in „Repository“, z. B. https://github.com/name/Transfer.': 'Paste the project URL into “Repository”, e.g. https://github.com/name/Transfer.',
    'Bitte die HTTPS-Adresse prüfen.': 'Check the HTTPS URL.',
    'Bitte den Startordner mit Schrägstrichen eingeben, z. B. /Bilder.': 'Use forward slashes in the starting folder path, e.g. /Pictures.',
    'Verbindung wird getestet …': 'Testing connection …',
    'Transfer prüft den Lesezugriff auf den Startordner.': 'Transfer is checking read access to the starting folder.',
    'Verbindung wird gespeichert …': 'Saving connection …',
    'Transfer prüft den Eintrag im Schlüsselbund.': 'Transfer is checking the keyring entry.',
    'Öffentlich lesbar. Ohne Token ist kein Upload möglich.': 'Public read access. Uploads require a token.',
    'Startordner lesbar. Jetzt speichern und anschließend „Verbinden“ wählen.': 'Starting folder is readable. Save the profile, then choose “Connect”.',
    'Verbindung erfolgreich': 'Connection successful',
    'Verbindung gespeichert · ': 'Connection saved · ',
    'Das Profil konnte im Schlüsselbund nicht bestätigt werden. Bitte erneut versuchen.': 'Could not verify the profile in the keyring. Try again.',
    'Hilfe zur Verbindung (F1)': 'Connection help (F1)',
    'Verbindung testen': 'Test connection',
    'Speichern': 'Save',
    'SSH-Schlüssel prüfen': 'Verify SSH key',
    'Schlüssel vertrauen': 'Trust key',
    'Schlüssel nicht bestätigt.': 'Key not confirmed.',
    'NAS nicht erreichbar oder Zugriff verweigert. Bitte Adresse, Freigabe, Startordner und Anmeldung prüfen.': 'NAS unreachable or access denied. Check the address, share, starting folder and login.',
    'Verbindung wird aufgebaut …': 'Connecting …',
    'Trennen': 'Disconnect',
    'Verbunden': 'Connected',
    'Bitte Dateien oder Ordner auswählen.': 'Select files or folders.',
    'Dateien werden geprüft …': 'Checking files …',
    'Ersetzen': 'Replace',
    'Neu': 'New',
    'Ein Commit für alle Dateien. Prüfe auch versteckte Dateien und mögliche Zugangsdaten.': 'One commit for all files. Check hidden files and make sure no credentials are included.',
    'Abgebrochen': 'Cancelled',
    'Upload bestätigen': 'Confirm upload',
    'Download bestätigen': 'Confirm download',
    'Commit erstellen': 'Create commit',
    'Transfer – SFTP, FTPS, NAS (SMB), GitHub und Nextcloud': 'Transfer – SFTP, FTPS, NAS (SMB), GitHub and Nextcloud',
    'Upload zur Bestätigung vorlegen': 'Request upload confirmation',
    'Grafische Sitzung erforderlich.': 'A graphical session is required.',
    'Dieser Verbindungsname ist bereits vergeben.': 'This connection name is already in use.',
    'Speichern im Schlüsselbund fehlgeschlagen.': 'Could not save the profile in the keyring.',
    'Bitte den Schlüsselbund entsperren.': 'Please unlock your keyring.',
    'Profil konnte nicht entfernt werden.': 'Could not remove the profile.',
    'Unzulässiger Dateiname.': 'Invalid file name.',
    'Bitte einen absoluten Pfad ohne „..“ angeben.': 'Enter an absolute path without “..”.',
    'SSH-Schlüssel hat sich geändert. Verbindung blockiert.': 'SSH host key changed. Connection blocked.',
    'Ungültiger Serverordner.': 'Invalid remote folder.',
    'Bitte nur die NAS-Adresse ohne Protokoll und Pfad eingeben.': 'Enter only the NAS address, without the protocol or path.',
    'Bitte nur den NAS-Namen oder die IP-Adresse eingeben.': 'Enter only the NAS hostname or IP address.',
    'Bitte den Freigabenamen ohne Pfad eingeben.': 'Enter the share name without a path.',
    'Für NAS-Verbindungen bitte python3-smbc (PySMBC) installieren.': 'Install python3-smbc (PySMBC) to connect to a NAS.',
    'Bitte einen Benutzernamen für die Freigabe angeben.': 'Enter a username for the share.',
    'Backslash und Doppelpunkt sind im NAS-Pfad nicht zulässig.': 'Backslashes and colons are not allowed in NAS paths.',
    'Der NAS-Zielname ist bereits belegt. Bitte die Schreibweise prüfen.': 'This name is already in use on the NAS. Check the spelling and capitalization.',
    'Das NAS hat nicht alle Daten angenommen.': 'The NAS did not accept all the data.',
    'Übertragung abgebrochen.': 'Transfer cancelled.',
    'Für GitHub-Uploads ist ein Token mit Schreibzugriff erforderlich.': 'GitHub uploads require a token with write access.',
    'GitHub unterstützt hier Dateien bis 100 MiB.': 'Transfer supports GitHub files up to 100 MiB.',
    'Doppelter Zielname.': 'Duplicate destination name.',
    'Ein Link oder Submodul belegt den Zielnamen.': 'A link or submodule already uses the destination name.',
    'Datei und Ordner haben denselben Namen.': 'A file and a folder have the same name.',
    'Symbolische Links sind als Quelle ausgeschlossen.': 'Symbolic links cannot be used as sources.',
    'Quelle nicht verfügbar.': 'Source unavailable.',
    'GitHub kann keine leeren Ordner oder .git-Verzeichnisse übernehmen.': 'GitHub uploads cannot include empty folders or .git directories.',
    'Keine Dateien oder neuen Ordner ausgewählt.': 'No files or new folders selected.',
    'Lokaler Zielordner wurde umgeleitet.': 'The local destination folder was redirected.',
    'Ziel geändert. Bitte erneut prüfen.': 'Destination changed. Review the transfer again.',
    'Quelle geändert.': 'Source changed.',
    'Datei geändert. Bitte erneut bestätigen.': 'File changed. Confirm again.',
    'Datei während des Lesens geändert.': 'File changed while being read.',
    'Unvollständige Übertragung.': 'Incomplete transfer.',
    'Ziel während der Übertragung geändert.': 'Destination changed during transfer.',
    'Anmeldung fehlgeschlagen. Prüfe Token oder App-Passwort.': 'Sign-in failed. Check your token or app password.',
    'Zugriff verweigert. Prüfe Berechtigungen und Anfragelimit.': 'Access denied. Check permissions and rate limits.',
    'Nicht gefunden. Prüfe Adresse, Pfad, Branch und Zugriffsrechte.': 'Not found. Check the address, path, branch and permissions.',
    'Konflikt. Prüfe den Zielordner oder den Stand des Repositorys.': 'Conflict. Check the destination folder or repository state.',
    'Das Ziel hat sich geändert. Bitte erneut prüfen.': 'Destination changed. Review it again.',
    'Änderung abgelehnt. Prüfe Branch, Schreibrechte und Dateinamen.': 'Change rejected. Check the branch, write permissions and file names.',
    'Zu viele Anfragen. Bitte später erneut versuchen.': 'Too many requests. Try again later.',
    'Nicht genügend Speicherplatz auf dem Server.': 'Insufficient space on the server.',
    'Weiterleitung abgelehnt. Bitte die endgültige HTTPS-Adresse verwenden.': 'Redirect rejected. Use the final HTTPS URL.',
    'Anfrage fehlgeschlagen.': 'Request failed.',
    'Die Serverantwort ist zu groß.': 'Server response too large.',
    'Bitte eine HTTPS-Adresse ohne Zugangsdaten und ohne Freigabelink eingeben.': 'Enter an HTTPS URL without embedded credentials or a public share link.',
    'Bitte die WebDAV-Adresse des Kontos eintragen. Unterordner gehören in den Startordner.': 'Enter your account’s WebDAV URL. Specify subfolders in the starting folder field.',
    'Unerwartetes WebDAV-Format.': 'Unexpected WebDAV format.',
    'Keine WebDAV-Antwort. Prüfe die Nextcloud-Adresse.': 'No WebDAV response. Check the Nextcloud URL.',
    'Keine WebDAV-Ordnerliste erhalten.': 'No WebDAV folder listing received.',
    'Die WebDAV-Adresse passt nicht zum angefragten Ordner.': 'The WebDAV URL does not match the requested folder.',
    'Der WebDAV-Ordner konnte nicht vollständig gelesen werden.': 'Could not read the entire WebDAV folder.',
    'Startordner nicht gefunden. Prüfe die WebDAV-Adresse.': 'Starting folder not found. Check the WebDAV URL.',
    'Bitte lösche Ordner direkt in Nextcloud. WebDAV könnte den gesamten Inhalt löschen.': 'Delete folders directly in Nextcloud. WebDAV could delete all their contents.',
    'Repository als Besitzer/Projekt oder als GitHub-Adresse eingeben.': 'Enter owner/repository or the GitHub repository URL.',
    'Ungültiger Branch-Name.': 'Invalid branch name.',
    'GitHub-Ordner nicht gefunden.': 'GitHub folder not found.',
    'GitHub hat die Ordnerliste gekürzt. Übertragung abgebrochen.': 'GitHub returned a truncated folder listing. Transfer cancelled.',
    'Der Branch hat sich geändert. Bitte den Auftrag erneut prüfen.': 'The branch changed. Review the transfer again.',
    'Quelle geändert. Bitte erneut bestätigen.': 'Source changed. Confirm again.',
    ' Datei(en)': ' file(s)',
    'Transfer – Hilfe': 'Transfer – Help',
    'Transfer · Hilfe': 'Transfer · Help',
    'Hilfe durchsuchen': 'Search help',
    'Hilfe durchsuchen (Strg+F)': 'Search help (Ctrl+F)',
    'Kein Treffer': 'No results',
    'Andere Suchbegriffe ausprobieren': 'Try different search terms',
    'Suche zum Beispiel nach „NAS“, „Port“ oder „Passwort“. Mit Esc löschst du den Suchtext.': 'Search for “NAS”, “port” or “password”. Press Esc to clear the search.',
    'Beispiel': 'Example',
    'Transfer benötigt Python 3.11 oder neuer.': 'Transfer requires Python 3.11 or later.',
    'Transfer benötigt GTK 4.8 oder neuer.': 'Transfer requires GTK 4.8 or later.',
    'NAS-Funktion nicht verfügbar. Für SMB bitte python3-smbc (PySMBC) installieren.': 'NAS support unavailable. Install python3-smbc (PySMBC) for SMB.',
    'Bilder': 'Pictures',
    'Skripte': 'Scripts',
    '/home/demo/Webseite': '/home/demo/Website',
    'Meine Webseite': 'My website',
    '↑   Bilder/berge.jpg': '↑   Pictures/mountains.jpg',
    '68 %     4,2 MB/s': '68 %     4.2 MB/s',
    'Familien-NAS': 'Family NAS',
    'SMB · Fotos': 'SMB · Photos',
    '/Reisen': '/Trips',
    '/home/demo/Bilder': '/home/demo/Pictures',
    'Webseite': 'Website',
    'Meine Cloud': 'My cloud',
    '/Fotos': '/Photos',
    'Fotos': 'Photos',
    'Übertragungen': 'Transfers',
    'Öffnen': 'Open',
    '„{old}“ endgültig löschen?\nNur leere Ordner können entfernt werden.': 'Permanently delete “{old}”?\nOnly empty folders can be removed.',
    '{count} Dateien  ·  {size}  ·  {replace} ersetzen': 'Files: {count}  ·  {size}  ·  Replacements: {replace}',
    '„{name}“ aus dem Schlüsselbund entfernen?': 'Remove “{name}” from the keyring?',
    'Bitte das Feld „{title}“ ausfüllen.': 'Fill in the “{title}” field.',
    'Bitte Zeilenumbrüche und Steuerzeichen aus „{title}“ entfernen.': 'Remove line breaks and control characters from “{title}”.',
    'Abgeschlossen · {count} Dateien · {size}': 'Completed · Files: {count} · {size}',
    'GTK 4.{minor}, libsecret und Paramiko {version} verfügbar.': 'GTK 4.{minor}, libsecret and Paramiko {version} available.',
    'Fehlende Laufzeitkomponente: {error}. Siehe README.md.': 'Missing runtime dependency: {error}. See README.md.',
    'Bitte mit dem Fingerabdruck des Anbieters vergleichen.': 'Compare this fingerprint with the one supplied by your provider.',

    "Sprache / Language": "Language / Sprache",
    "Die Auswahl gilt ab dem nächsten Start für Transfer und die Hilfe.": "The app and help will use this language the next time you open Transfer.",
    "Sprache gespeichert. Bitte Transfer neu öffnen.": "Language saved. Reopen Transfer to apply it.",
    "Sprache konnte nicht gespeichert werden.": "Could not save the language setting.",
}

if __name__ == "__main__":
    print(LANG)

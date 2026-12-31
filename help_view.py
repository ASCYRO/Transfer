"""Offline Transfer guide. Examples are independent of stored server profiles."""
from transfer_language import LANG, tr
from pathlib import Path
import unicodedata

from gi.repository import Gdk, Gtk, Pango

# Short title, symbolic icon, searchable sections.
TOPICS = {
    "start": ("Erste Schritte", "go-home", [
        ("Verbindung anlegen", "Klicke auf „＋ Verbindung“. Vergib einen Namen, den du später in der Auswahlliste wiedererkennst. Wähle das Protokoll, das dein Anbieter oder dein NAS unterstützt."),
        ("Zugang prüfen", "Klicke auf „Verbindung testen“. Über den Schaltflächen siehst du den Fortschritt und danach das Ergebnis. Grün bestätigt den Lesezugriff, Rot erklärt den Fehler. Der Test endet mit „Getrennt“. Klicke nach erfolgreichem Test auf „Speichern“ und dann auf „Verbinden“."),
        ("Dateien übertragen", "Wähle das Profil und klicke auf „Verbinden“. Links siehst du deinen Rechner, rechts den Server. Öffne zuerst den Zielordner und wähle dann auf der anderen Seite die Dateien aus."),
        ("Richtung wählen", "Mit → lädst du hoch, mit ← lädst du herunter. Prüfe vor dem Bestätigen den Zielpfad und alle Einträge mit „Ersetzen“."),
        ("Sprache ändern", "Öffne im Menü „Sprache / Language“. Wähle System, Deutsch oder English und speichere die Auswahl. Öffne Transfer erneut, um die Sprache für das Programm und die Hilfe zu übernehmen."),
    ]),
    "GitHub": ("GitHub", "folder-remote", [
        ("Repository auswählen", "Wähle „＋ Verbindung“ und „GitHub“. Trage Besitzer/Projekt oder die GitHub-Adresse ein. Zum Ausprobieren kannst du octocat/Hello-World ohne Token lesen. Ein neues Repository braucht zuerst einen Commit, etwa mit einer README."),
        ("Branch und Ordner", "Lass „Branch“ für den Standardbranch leer oder gib einen vorhandenen Branch wie feature/docs an. Der Startordner / öffnet das gesamte Repository."),
        ("Token anlegen", "Öffne auf GitHub unter Settings → Developer settings → Personal access tokens die Fine-grained tokens. Wähle nur das benötigte Repository. Für private Dateien genügt „Contents“ mit Lesezugriff, für Uploads brauchst du „Read and write“. Füge den Token unter „GitHub-Token“ ein."),
        ("Commit prüfen", "Wähle links die Dateien und klicke auf →. Kontrolliere Repository, Branch und Dateien vor „Commit erstellen“. Änderungen können öffentlich sichtbar werden und Workflows starten. Prüfe auch versteckte Dateien wie .env auf Geheimnisse."),
        ("Grenzen", "Ein Upload fasst Änderungen in einem Commit zusammen. Transfer synchronisiert keine Git-Historie. Leere Ordner, .git und symbolische Links entfallen. Pro Datei sind bis zu 100 MiB möglich. Umbenennen und Löschen sind auf GitHub hier deaktiviert."),
        ("Upload abgelehnt", "Bei geändertem Branch prüfe den Auftrag erneut. Prüfe bei fehlenden Rechten den Token und die Branch-Regeln. Workflow-Dateien können zusätzliche Rechte benötigen."),
    ]),
    "Nextcloud": ("Nextcloud · WebDAV", "folder-remote", [
        ("Cloud-Adresse", "Wähle „＋ Verbindung“ und „Nextcloud“. Gib die HTTPS-Adresse deiner Installation ein, etwa https://cloud.example.org/nextcloud. Verwende die endgültige Adresse ohne Weiterleitung und keinen öffentlichen Freigabelink."),
        ("WebDAV-Adresse übernehmen", "Alternativ kopiere in Nextcloud unter Dateien → Dateien-Einstellungen die WebDAV-Adresse, etwa https://cloud.example.org/remote.php/dav/files/demo/. Trage Unterordner separat als Startordner ein. / öffnet deine Dateien."),
        ("App-Passwort erstellen", "Öffne in Nextcloud die persönlichen Einstellungen und dann „Sicherheit“. Erstelle unter „Geräte & Sitzungen“ ein App-Passwort für Transfer. Gib deinen Anmeldenamen und das App-Passwort in Transfer ein. Du kannst es in Nextcloud einzeln widerrufen."),
        ("Dateien übertragen", "Teste die Verbindung, speichere das Profil und klicke auf „Verbinden“. Rechts erscheinen deine Dateien. Nutze → zum Hochladen und ← zum Herunterladen. Zum Schutz vor versehentlichem rekursivem Löschen entfernst du Ordner direkt in Nextcloud."),
    ]),
    "SMB": ("NAS mit SMB", "network-server", [
        ("Freigabe einrichten", "Wähle „＋ Verbindung“ und dann „NAS (SMB)“. Auf einer Synology oder einem anderen NAS muss der SMB-Dienst aktiv sein. Nutze ein vertrauenswürdiges Netzwerk oder ein VPN."),
        ("Beispiel für smb://nas.local/Fotos/Reisen", "NAS-Adresse  nas.local\nPort         445\nFreigabe     Fotos\nStartordner  /Reisen"),
        ("Startordner wählen", "Mit / öffnest du die gesamte Freigabe. Der Name „Fotos“ steht nur im Feld „Freigabe“. Für weitere Freigaben kannst du eigene Profile anlegen."),
        ("Anmelden", "Verwende ein NAS-Konto mit Zugriff auf die Freigabe. Bei Bedarf gib den Namen als DOMÄNE\\Benutzer ein. Teste die Verbindung, speichere das Profil und klicke auf „Verbinden“."),
    ]),
    "SFTP": ("SFTP", "changes-prevent", [
        ("Server eintragen", "Wähle „SFTP“ für die Dateiübertragung über SSH. Gib nur den Hostnamen oder die IP-Adresse ein. Der Standardport ist 22. Übernimm abweichende Werte von deinem Anbieter."),
        ("SSH-Schlüssel prüfen", "Beim ersten Verbinden zeigt Transfer den SHA-256-Fingerabdruck. Vergleiche ihn mit der Angabe deines Anbieters oder der Administration. Bestätige nur bei vollständiger Übereinstimmung."),
        ("Schlüssel geändert", "Transfer blockiert die Verbindung, wenn sich der gespeicherte Schlüssel geändert hat. Kläre die Ursache mit dem Betreiber. Lege erst nach unabhängiger Bestätigung ein neues Profil an."),
    ]),
    "FTPS": ("FTPS", "network-wired", [
        ("FTP mit explizitem TLS", "Wähle „FTPS“. Trage den im Zertifikat eingetragenen Servernamen ein. Der Standardport ist 21. Transfer verwendet passiven Modus und verschlüsselt auch die Datenverbindung."),
        ("Anforderungen", "Der Server muss explizites TLS und die Ordnerabfrage MLSD unterstützen. Unverschlüsseltes FTP und implizites FTPS auf Port 990 werden nicht unterstützt."),
        ("Zertifikat abgelehnt", "Prüfe Servernamen, Systemzeit und Gültigkeit des Zertifikats. Bei einem Fehler in der Zertifikatskette wende dich an den Betreiber."),
    ]),
    "files": ("Dateien & Ordner", "folder", [
        ("Ordner öffnen", "Öffne einen Ordner per Doppelklick. Klicke auf den Pfad über der Dateiliste, um einen absoluten Pfad wie /Dokumente direkt einzugeben."),
        ("Mehrere Dateien auswählen", "Halte Strg gedrückt, um einzelne Dateien auszuwählen. Mit der Umschalttaste markierst du einen Bereich. Ziehe die Auswahl in die andere Spalte oder nutze den Pfeil."),
        ("Ordner übertragen", "Transfer nimmt Unterordner und versteckte Dateien mit. Symbolische Links werden übersprungen. Prüfe die Liste vor der Freigabe."),
        ("Umbenennen und löschen", "Per Rechtsklick kannst du Dateien und Ordner erstellen, umbenennen oder löschen. Löschen ist endgültig und betrifft den angeklickten Eintrag. Ordner müssen dafür leer sein."),
    ]),
    "jobs": ("Übertragungen", "document-send", [
        ("Upload und Download prüfen", "Kontrolliere Profil, Zielordner, Dateianzahl und Größe. „Neu“ legt eine Datei oder einen Ordner an. „Ersetzen“ überschreibt die vorhandene Datei. Mit „Abbrechen“ verwirfst du den Auftrag vor dem Start."),
        ("Fortschritt ansehen", "Unter „Übertragungen“ siehst du die laufende Datei und den Fortschritt. Der kleine Pfeil rechts öffnet die Warteschlange."),
        ("Abbrechen und wiederholen", "Mit × stoppst du den laufenden Auftrag. Bereits abgeschlossene Dateien bleiben erhalten. „Erneut versuchen“ baut die Verbindung neu auf. Prüfe die vorgeschlagene Liste erneut."),
    ]),
    "profiles": ("Gespeicherte Server", "dialog-password", [
        ("Speichern prüfen", "Nach dem Speichern schließt sich der Dialog. Das Profil ist ausgewählt und unten steht „Verbindung gespeichert“. Bleibt der Dialog offen, prüfe die Meldung über den Schaltflächen."),
        ("Profil ändern", "Trenne die Verbindung und wähle das Profil in der Auswahlliste. Öffne im Menü „Server bearbeiten“. Prüfe die neuen Angaben mit „Verbindung testen“ und speichere sie."),
        ("Profil entfernen", "Wähle nach dem Trennen „Server entfernen“ im Menü. Damit löschst du das Profil aus dem Schlüsselbund. Die Dateien auf dem Server bleiben erhalten."),
        ("Passwort und Schlüsselbund", "Transfer speichert die Verbindungsdaten über Secret Service im Schlüsselbund deines Benutzerkontos. Der Profilname ist sichtbar. Wähle einen Namen ohne vertrauliche Angaben."),
    ]),
    "errors": ("Probleme lösen", "dialog-information", [
        ("Anmeldung fehlgeschlagen", "Prüfe Protokoll, Port, Benutzername und Passwort. Beim NAS gehören Adresse und Freigabe in getrennte Felder. Versuche als Startordner /, wenn du dort Leserechte hast."),
        ("Schlüsselbund nicht verfügbar", "Entsperre den Schlüsselbund deiner grafischen Sitzung. Prüfe, ob ein Secret Service wie GNOME Keyring läuft. Für NAS-Verbindungen muss außerdem PySMBC installiert sein."),
        ("Lesen klappt, Schreiben scheitert", "Der Verbindungstest prüft den Lesezugriff. Außer bei GitHub muss der Zielordner das Anlegen und Umbenennen temporärer Dateien erlauben. SFTP benötigt zum Ersetzen die Erweiterung posix-rename."),
        ("Ziel oder Quelle geändert", "Aktualisiere beide Ordner und prüfe die Dateiauswahl erneut. Nach einem Verbindungsabbruch können temporäre Dateien mit dem Präfix .transfer- zurückbleiben."),
    ]),
    "cli": ("Befehlszeile", "utilities-terminal", [
        ("Upload vorbereiten", "Öffne ein Terminal im Ordner deiner Datei. Ersetze den Profilnamen, die Quelldatei und den vorhandenen Zielordner durch deine eigenen Angaben."),
        ("Beispiel", 'transfer upload --profile "Meine Webseite" --source ./index.html --target /htdocs'),
        ("Im Fenster bestätigen", "Der Befehl öffnet Transfer in der grafischen Sitzung. Erst nach deiner Bestätigung beginnt der Upload. Für mehrere Dateien kannst du --source wiederholen. Bei einem NAS ist --target der Pfad innerhalb der Freigabe."),
        ("Rückmeldung", "Der Rückgabewert 0 bedeutet Erfolg, 1 einen Fehler und 2 einen Abbruch oder falsche Argumente. Mit transfer upload --help siehst du die Optionen."),
    ]),
}


if LANG == "en":
    from help_en import TOPICS


def normalize(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold())
                   if not unicodedata.combining(c))


def bind_help(parent, callback):
    controller = Gtk.EventControllerKey()
    controller.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)

    def pressed(_, key, code, mods):
        if key == Gdk.KEY_F1:
            callback()
            return True
        return False

    controller.connect("key-pressed", pressed)
    parent.add_controller(controller)


class Guide(Gtk.Window):
    def __init__(self, parent):
        super().__init__(title=tr("Transfer – Hilfe"), transient_for=parent,
                         modal=parent.get_modal(), destroy_with_parent=True,
                         default_width=875, default_height=625)
        self.add_css_class("transfer")
        bar = Gtk.HeaderBar()
        logo = Gtk.Image.new_from_file(str(Path(__file__).with_name("org.ascyro.Transfer.svg")))
        logo.set_pixel_size(36)
        bar.pack_start(logo)
        bar.pack_start(Gtk.Label(label=tr("Transfer · Hilfe"), css_classes=["heading"]))
        bar.set_title_widget(Gtk.Box())
        self.set_titlebar(bar)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.set_child(outer)
        body = Gtk.Box(spacing=22, margin_top=18, margin_start=18, margin_end=18, vexpand=True)
        outer.append(body)
        side = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, width_request=220)
        body.append(side)
        self.search = Gtk.SearchEntry(placeholder_text=tr("Hilfe durchsuchen"))
        self.search.set_tooltip_text(tr("Hilfe durchsuchen (Strg+F)"))
        side.append(self.search)
        nav = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        side.append(nav)
        self.topics = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
        nav.set_child(self.topics)
        self.rows = {}
        for key, (title, icon, sections) in TOPICS.items():
            row = Gtk.ListBoxRow()
            line = Gtk.Box(spacing=10)
            line.append(Gtk.Image.new_from_icon_name(icon + "-symbolic"))
            line.append(Gtk.Label(label=title, xalign=0))
            row.set_child(line)
            row.topic = key
            row.index_text = normalize(" ".join([title, *(text for pair in sections for text in pair)]))
            self.rows[key] = row
            self.topics.append(row)
        self.page = Gtk.ScrolledWindow(hexpand=True, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.page.add_css_class("panel")
        body.append(self.page)
        outer.append(Gtk.Box(height_request=52, css_classes=["footer"]))
        self.topics.connect("row-selected", self.display)
        self.search.connect("changed", self.filter_topics)
        self.search.connect("activate", lambda *_: self.topics.grab_focus())
        keys = Gtk.EventControllerKey()
        keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        keys.connect("key-pressed", self.shortcut)
        self.add_controller(keys)

    def shortcut(self, _, key, code, mods):
        if key == Gdk.KEY_Escape:
            if self.search.get_text():
                self.search.set_text("")
            else:
                self.close()
            return True
        if key == Gdk.KEY_f and mods & Gdk.ModifierType.CONTROL_MASK:
            self.search.grab_focus()
            self.search.select_region(0, -1)
            return True
        return False

    def filter_topics(self, *_):
        words = normalize(self.search.get_text()).split()
        matches = []
        for row in self.rows.values():
            visible = all(word in row.index_text for word in words)
            row.set_visible(visible)
            if visible:
                matches.append(row)
        if matches:
            best = next((row for row in matches
                         if all(word in normalize(TOPICS[row.topic][0]) for word in words)), matches[0])
            self.topics.select_row(best)
        else:
            self.topics.unselect_all()
            self.display(None, None)

    def display(self, _, row):
        article = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10,
                          margin_start=8, margin_end=12, margin_top=6, margin_bottom=10)
        if row:
            title, _, sections = TOPICS[row.topic]
        else:
            title = tr("Kein Treffer")
            sections = [(tr("Andere Suchbegriffe ausprobieren"), tr("Suche zum Beispiel nach „NAS“, „Port“ oder „Passwort“. Mit Esc löschst du den Suchtext."))]
        article.append(Gtk.Label(label=title, xalign=0, css_classes=["brand"]))
        for heading, text in sections:
            article.append(Gtk.Label(label=heading, xalign=0, wrap=True, margin_top=8,
                                     css_classes=["guide-heading"]))
            body = Gtk.Label(label=text, xalign=0, wrap=True, selectable=True,
                             wrap_mode=Pango.WrapMode.WORD_CHAR)
            if heading.startswith(tr("Beispiel")):
                body.add_css_class("guide-code")
            article.append(body)
        self.page.set_child(article)
        self.page.get_vadjustment().set_value(0)


def show(parent, topic="start"):
    guide = getattr(parent, "transfer_guide", None)
    if guide is None:
        guide = Guide(parent)
        parent.transfer_guide = guide
        guide.connect("close-request", lambda *_: setattr(parent, "transfer_guide", None))
    guide.search.set_text("")
    guide.topics.select_row(guide.rows[topic])
    guide.present()
    return guide

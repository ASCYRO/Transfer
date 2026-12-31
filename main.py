import argparse
import datetime
import json
import logging
import os
from pathlib import Path
import posixpath as path
import ssl
import sys
import threading
import time
import uuid

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import transfer_language as i18n
from transfer_language import tr
if __name__ == "__main__":
    os.environ["LANGUAGE"] = i18n.LANG

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gdk, Gio, GLib, Gtk, Pango

import backend as b
import help_view

APP = "org.ascyro.Transfer"
VERSION = "0.6.0"
logging.getLogger("paramiko").disabled = True
logging.getLogger("paramiko.transport").setLevel(logging.CRITICAL)


def box(vertical=False, gap=8, margin=0):
    w = Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,
                spacing=gap)
    w.set_margin_start(margin)
    w.set_margin_end(margin)
    w.set_margin_top(margin)
    w.set_margin_bottom(margin)
    return w


def label(text, style="", expand=False):
    w = Gtk.Label(label=text, xalign=0, hexpand=expand)
    if style:
        w.add_css_class(style)
    if expand:
        w.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
    return w


def button(text, cb, style="", icon="", tip=""):
    w = Gtk.Button(valign=Gtk.Align.CENTER)
    if icon:
        w.set_icon_name(icon + "-symbolic")
    else:
        w.set_label(text)
    for cls in style.split():
        w.add_css_class(cls)
    if tip:
        w.set_tooltip_text(tip)
    w.connect("clicked", lambda _: cb())
    return w


def size(n):
    return GLib.format_size(n)


def message(exc):
    if isinstance(exc, b.Problem):
        return str(exc)
    if isinstance(exc, ssl.SSLError):
        return tr("TLS-Verbindung oder Zertifikatsprüfung fehlgeschlagen.")
    if isinstance(exc, b.paramiko.AuthenticationException):
        return tr("Anmeldung fehlgeschlagen. Bitte Zugangsdaten prüfen.")
    if isinstance(exc, GLib.Error):
        return tr("Schlüsselbund nicht verfügbar. Bitte entsperren.")
    if isinstance(exc, b.ftplib.error_perm):
        return tr("FTPS-Anfrage abgelehnt. Anmeldung, Rechte und MLSD-Unterstützung prüfen.")
    if isinstance(exc, FileExistsError):
        return tr("Name bereits vorhanden.")
    if isinstance(exc, PermissionError):
        return tr("Zugriff verweigert.")
    return tr("Vorgang fehlgeschlagen. Verbindung, Pfad und Berechtigungen prüfen.")


def columns(name, length, date, heading=False):
    w = box(False, 10)
    if heading:
        w.add_css_class("colhead")
    w.append(name)
    for text, width in [(length, 10), (date, 17)]:
        v = label(text, "" if heading else "muted")
        v.set_width_chars(width)
        v.set_xalign(1)
        w.append(v)
    return w


class Pane(Gtk.Box):
    def __init__(self, app, local):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8, hexpand=True)
        self.app, self.local = app, local
        self.add_css_class("panel")
        self.cwd = str(Path.home()) if local else "/"
        bar = box()
        bar.append(Gtk.Image.new_from_icon_name("computer-symbolic" if local else "network-server-symbolic"))
        bar.append(label(tr("Dieser Rechner") if local else "Server", "heading", True))
        bar.append(button("", self.refresh, icon="view-refresh", tip=tr("Aktualisieren")))
        bar.append(button("", lambda: self.change(tr("Ordner erstellen")), icon="folder-new", tip=tr("Neuer Ordner")))
        self.append(bar)
        nav = box(False, 4)
        nav.add_css_class("crumb")
        nav.append(button("", lambda: self.go(path.dirname(self.cwd)), "flat", "go-up", tr("Eine Ebene höher")))
        self.location = button("/", self.choose, "flat")
        self.location.set_hexpand(True)
        self.location.set_child(label("/", "", True))
        nav.append(self.location)
        self.append(nav)
        self.append(columns(label("Name  ⌃", "", True), tr("Größe"), tr("Geändert"), True))
        self.rows = Gtk.ListBox(selection_mode=Gtk.SelectionMode.MULTIPLE)
        self.rows.connect("row-activated", self.activate)
        self.rows.set_activate_on_single_click(False)
        scroll = Gtk.ScrolledWindow(vexpand=True, min_content_height=146)
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_child(self.rows)
        self.append(scroll)
        gesture = Gtk.GestureClick(button=3)
        gesture.connect("pressed", self.context)
        self.rows.add_controller(gesture)
        drag = Gtk.DragSource(actions=Gdk.DragAction.COPY)
        drag.connect("prepare", self.drag)
        self.rows.add_controller(drag)
        drop = Gtk.DropTarget.new(str, Gdk.DragAction.COPY)
        drop.connect("drop", self.dropped)
        self.add_controller(drop)
        if not local:
            files = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
            files.connect("drop", self.external)
            self.add_controller(files)
            self.reset()

    def clear_rows(self):
        # ListBox.remove_all() is unavailable on GTK 4.8.
        if hasattr(self.rows, "remove_all"):
            self.rows.remove_all()
        else:
            while (row := self.rows.get_row_at_index(0)) is not None:
                self.rows.remove(row)

    def reset(self):
        self.clear_rows()
        self.rows.set_placeholder(label(tr("Keine Verbindung"), "muted"))
        self.set_sensitive(False)
        self.cwd = "/"
        self.location.get_child().set_text("/")

    def drag(self, source, x, y):
        row = self.rows.get_row_at_y(int(y))
        if row and not row.is_selected():
            self.rows.unselect_all()
            self.rows.select_row(row)
        if row:
            return Gdk.ContentProvider.new_for_value(self.app.token + str(self.local))

    def dropped(self, target, value, x, y):
        if value == self.app.token + str(not self.local):
            self.app.send(not self.local)
            return True
        return False

    def external(self, target, files, x, y):
        paths = [f.get_path() for f in files.get_files()]
        if all(paths):
            self.app.send(True, paths)
            return True
        return False

    def context(self, gesture, n, x, y):
        if not self.local and self.app.profile and self.app.profile["protocol"] == "GitHub":
            self.app.info(tr("Auf GitHub kannst du Dateien hoch- und herunterladen. Weitere Aktionen findest du auf github.com."))
            return
        row = self.rows.get_row_at_y(int(y))
        if row and not row.is_selected():
            self.rows.unselect_all()
            self.rows.select_row(row)
        menu = Gtk.Popover()
        menu.set_parent(self.rows)
        rect = Gdk.Rectangle()
        rect.x, rect.y = int(x), int(y)
        menu.set_pointing_to(rect)
        actions = box(True, 2)
        names = [tr("Datei erstellen"), tr("Ordner erstellen")]
        if row:
            names += [tr("Umbenennen"), tr("Löschen")]
        for name in names:
            def clicked(action=name):
                menu.popdown()
                self.change(action, row)
            actions.append(button(name, clicked, "flat"))
        menu.set_child(actions)
        menu.connect("closed", lambda w: w.unparent())
        menu.popup()

    def change(self, action, row=None):
        side = b.Local() if self.local else self.app.remote
        old = row.item.name if row else ""
        folder = self.cwd
        field = Gtk.Entry(text=old if action == tr("Umbenennen") else "", placeholder_text="Name")
        deleting = action == tr("Löschen")
        def apply():
            def work():
                if deleting:
                    side.remove(path.join(folder, old), row.item.folder)
                    return
                name = b.clean(new)
                dst = path.join(folder, name)
                if any(i.name == name for i in side.listing(folder)):
                    raise FileExistsError()
                if action == tr("Umbenennen"):
                    side.rename(path.join(folder, old), dst)
                elif action == tr("Ordner erstellen"):
                    side.mkdir(dst)
                else:
                    side.touch(dst)
            new = field.get_text()
            self.app.run_job(work, lambda _: self.refresh())
        content = Gtk.Label(label=tr('„{old}“ endgültig löschen?\nNur leere Ordner können entfernt werden.').format(old=old),
                            wrap=True) if deleting else field
        self.app.dialog(action, content, action, apply)

    def choose(self):
        entry = Gtk.Entry(text=self.cwd)
        self.app.dialog(tr("Ordner öffnen"), entry, tr("Öffnen"), lambda: self.go(entry.get_text()))

    def refresh(self):
        self.go(self.cwd)

    def activate(self, rows, row):
        if row.item.folder:
            self.go(path.join(self.cwd, row.item.name))

    def go(self, folder):
        side = b.Local() if self.local else self.app.remote
        if not side:
            return
        def work():
            if hasattr(side, "snapshot"):
                side.snapshot()
            return list(side.listing(b.absolute(folder)))
        self.app.run_job(work, lambda items: self.show_items(b.absolute(folder), items))

    def show_items(self, folder, items):
        self.set_sensitive(True)
        self.cwd = folder
        display = folder
        if self.local and folder.startswith("/home/"):
            display = folder[5:]
        self.location.get_child().set_text(display.replace("/", "   ›   ") if folder != "/" else "/")
        self.location.set_tooltip_text(folder)
        self.clear_rows()
        self.rows.set_placeholder(label(tr("Leerer Ordner"), "muted"))
        for item in sorted(items, key=lambda e: (not e.folder, e.name.casefold())):
            row = Gtk.ListBoxRow()
            row.item = item
            name = box(False, 12)
            if item.folder:
                image = Gtk.Image.new_from_file(str(ROOT / "folder.svg"))
            elif Path(item.name).suffix.lower() in (".html", ".htm", ".css", ".js", ".svg"):
                kind = {".css": "code", ".js": "code", ".svg": "picture"}.get(
                    Path(item.name).suffix.lower(), "web")
                image = Gtk.Image.new_from_file(str(ROOT / (kind + ".svg")))
            else:
                mime = Gio.content_type_guess(item.name, None)[0]
                image = Gtk.Image.new_from_gicon(Gio.content_type_get_icon(mime))
            image.set_pixel_size(22)
            name.append(image)
            name.append(label(item.name, "", True))
            date = datetime.datetime.fromtimestamp(item.modified).strftime(tr("%d.%m.%Y, %H:%M")) if item.modified else "–"
            row.set_child(columns(name, "–" if item.folder else size(item.size), date))
            row.set_tooltip_text(item.name)
            self.rows.append(row)

    def selected(self):
        return [path.join(self.cwd, row.item.name) for row in self.rows.get_selected_rows()]


class Transfer(Gtk.Application):
    def __init__(self, args):
        super().__init__(application_id=APP, flags=Gio.ApplicationFlags.NON_UNIQUE)
        self.args = args
        self.remote = self.profile = self.retry_job = None
        self.busy = False
        self.result = 1
        self.token = uuid.uuid4().hex

    def do_activate(self):
        css = Gtk.CssProvider()
        source = Gio.SettingsSchemaSource.get_default()
        schema = source.lookup("org.gnome.desktop.interface", True) if source else None
        self.theme_settings = (Gio.Settings.new_full(schema, None, None)
                               if schema and schema.has_key("color-scheme") else None)
        gtk = Gtk.Settings.get_default()

        def update_theme(*_):
            preference = self.theme_settings.get_string("color-scheme") if self.theme_settings else "default"
            dark = preference == "prefer-dark" or (preference == "default" and (
                gtk.props.gtk_application_prefer_dark_theme or
                "dark" in (os.getenv("GTK_THEME") or gtk.props.gtk_theme_name or "").lower()))
            css.load_from_path(str(ROOT / ("style-dark.css" if dark else "style.css")))

        if self.theme_settings:
            self.theme_settings.connect("changed::color-scheme", update_theme)
        gtk.connect("notify::gtk-theme-name", update_theme)
        gtk.connect("notify::gtk-application-prefer-dark-theme", update_theme)
        update_theme()
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, 800)
        self.win = Gtk.ApplicationWindow(application=self, title="Transfer", default_width=1160,
                                         default_height=786, icon_name=APP)
        self.win.add_css_class("transfer")
        self.win.connect("close-request", self.closing)
        header = Gtk.HeaderBar()
        header.set_title_widget(Gtk.Box())
        logo = Gtk.Image.new_from_file(str(ROOT / (APP + ".svg")))
        logo.set_pixel_size(43)
        header.pack_start(logo)
        header.pack_start(Gtk.Separator())
        header.pack_start(label("Transfer", "brand"))
        menu = Gtk.MenuButton(icon_name="open-menu-symbolic")
        pop = Gtk.Popover()
        options = box(True)
        for text, fn in [(tr("Server bearbeiten"), self.edit), (tr("Server entfernen"), self.delete),
                         (tr("Sprache / Language"), self.choose_language),
                         (tr("Hilfe (F1)"), lambda: help_view.show(self.win)),
                         (tr("Über Transfer"), self.about)]:
            options.append(button(text, lambda f=fn: (pop.popdown(), f()), "flat"))
        pop.set_child(options)
        menu.set_popover(pop)
        header.pack_end(menu)
        help_view.bind_help(self.win, lambda: help_view.show(self.win))
        header.pack_end(button("", lambda: help_view.show(self.win), "flat", "help-browser", tr("Hilfe (F1)")))
        self.menu = menu
        self.win.set_titlebar(header)
        outer = box(True, 0)
        self.win.set_child(outer)
        self.body = box(True, 14, 14)
        outer.append(self.body)
        bar = box(False, 13)
        bar.append(Gtk.Image.new_from_icon_name("network-server-symbolic"))
        self.selector = Gtk.DropDown.new_from_strings([])
        self.selector.set_size_request(238, -1)
        bar.append(self.selector)
        self.dot = label("●")
        bar.append(self.dot)
        self.state = label(tr("Getrennt"))
        bar.append(self.state)
        self.lock = Gtk.Image.new_from_icon_name("changes-prevent-symbolic")
        self.lock.set_visible(False)
        bar.append(self.lock)
        self.protocol = label("", "", True)
        bar.append(self.protocol)
        self.link = button(tr("Verbinden"), self.toggle)
        bar.append(self.link)
        bar.append(button(tr("＋ Verbindung"), lambda: self.editor({}), "primary"))
        self.body.append(bar)
        middle = box(False, 12)
        self.left, self.right = Pane(self, True), Pane(self, False)
        group = Gtk.SizeGroup(mode=Gtk.SizeGroupMode.HORIZONTAL)
        group.add_widget(self.left)
        group.add_widget(self.right)
        middle.append(self.left)
        self.arrows = box(True, 11)
        self.arrows.set_valign(Gtk.Align.CENTER)
        self.arrows.append(button("→", lambda: self.send(True), "primary arrow", tip=tr("Hochladen")))
        self.arrows.append(button("←", lambda: self.send(False), "arrow", tip=tr("Herunterladen")))
        self.arrows.set_sensitive(False)
        middle.append(self.arrows)
        middle.append(self.right)
        self.body.append(middle)
        panel = box(True, 6)
        panel.add_css_class("panel")
        panel.set_margin_start(14)
        panel.set_margin_end(14)
        outer.append(panel)
        title = box()
        title.append(Gtk.Image.new_from_icon_name("document-send-symbolic"))
        title.append(label(tr("Übertragungen"), "heading", True))
        self.retry = button(tr("Erneut versuchen"), self.repeat)
        self.retry.set_visible(False)
        title.append(self.retry)
        self.expand = button("", self.fold, "flat", "pan-down", tr("Warteschlange"))
        title.append(self.expand)
        panel.append(title)
        line = box(False, 16)
        self.status = label(tr("Bereit"), "", True)
        self.status.set_max_width_chars(55)
        self.progress = Gtk.ProgressBar(hexpand=True, valign=Gtk.Align.CENTER)
        self.speed = label("")
        self.cancel = button("×", self.abort, "flat", tip=tr("Abbrechen"))
        self.cancel.set_sensitive(False)
        for w in [self.status, self.progress, self.speed, self.cancel]:
            line.append(w)
        panel.append(line)
        self.queue = Gtk.ScrolledWindow(min_content_height=92)
        self.queue.set_visible(False)
        self.details = label(tr("Keine ausstehenden Dateien"))
        self.queue.set_child(self.details)
        panel.append(self.queue)
        foot = Gtk.Box(height_request=66)
        foot.add_css_class("footer")
        outer.append(foot)
        self.win.present()
        try:
            self.left.show_items(self.left.cwd, list(b.Local().listing(self.left.cwd)))
        except (OSError, b.Problem) as exc:
            self.info(message(exc))
        self.reload()

    def fold(self):
        self.queue.set_visible(not self.queue.get_visible())
        self.expand.set_icon_name("pan-up-symbolic" if self.queue.get_visible() else "pan-down-symbolic")

    def choose_language(self):
        content = box(True, 12)
        choices = Gtk.DropDown.new_from_strings(["System", "Deutsch", "English"])
        choices.set_selected(i18n.LANGUAGES.index(i18n.preference()))
        content.append(choices)
        content.append(Gtk.Label(label=tr("Die Auswahl gilt ab dem nächsten Start für Transfer und die Hilfe."),
                                 xalign=0, wrap=True, max_width_chars=48))

        def save():
            try:
                i18n.save_language(i18n.LANGUAGES[choices.get_selected()])
            except OSError:
                self.info(tr("Sprache konnte nicht gespeichert werden."))
            else:
                self.info(tr("Sprache gespeichert. Bitte Transfer neu öffnen."))

        return self.dialog(tr("Sprache / Language"), content, tr("Speichern"), save)

    def about(self):
        Gtk.AboutDialog(transient_for=self.win, modal=True, program_name="Transfer",
                        logo_icon_name=APP, version=VERSION, authors=["ASCYRO, Mario Gerloff"],
                        comments="ASCYRO, Mario Gerloff").present()

    def dialog(self, title, child, ok, accept, decline=None):
        window = Gtk.Window(title=title, transient_for=self.win, modal=True,
                            destroy_with_parent=True, default_width=470)
        window.add_css_class("transfer")
        window.add_css_class("transfer-dialog")
        wrap = box(True, 16, 20)
        window.set_child(wrap)
        wrap.append(child)
        actions = box()
        actions.set_halign(Gtk.Align.END)
        def end(fn):
            window.destroy()
            if fn:
                fn()
            return True
        actions.append(button(tr("Abbrechen"), lambda: end(decline)))
        actions.append(button(ok, lambda: end(accept), "primary"))
        wrap.append(actions)
        window.connect("close-request", lambda _: end(decline))
        window.present()
        return window

    def info(self, text):
        self.status.set_text(text)
        self.status.set_tooltip_text(text)

    def failed(self, exc):
        text = message(exc)
        self.info(text)
        if self.args:
            self.finish("error", text)

    def run_job(self, work, success, failure=None, cancel=False):
        if self.busy:
            return
        self.busy = True
        self.stop = threading.Event()
        self.body.set_sensitive(False)
        self.menu.set_sensitive(False)
        self.retry.set_sensitive(False)
        self.cancel.set_sensitive(cancel)
        def complete(value, error):
            self.busy = False
            self.body.set_sensitive(True)
            self.menu.set_sensitive(True)
            self.retry.set_sensitive(True)
            self.cancel.set_sensitive(False)
            if error:
                (failure or self.failed)(error)
            else:
                success(value)
        def worker():
            try:
                value = work()
            except Exception as exc:
                GLib.idle_add(complete, None, exc)
            else:
                GLib.idle_add(complete, value, None)
        threading.Thread(target=worker, daemon=True).start()

    def abort(self):
        self.stop.set()
        self.info(tr("Abbruch angefordert …"))

    def closing(self, *_):
        if self.busy:
            self.abort()
            return True
        self.finish("cancelled")
        return False

    def finish(self, status, reason=""):
        if self.remote:
            self.remote.close()
            self.remote = None
        if self.args:
            print(json.dumps({"status": status, "message": reason}), flush=True)
            self.result = {"ok": 0, "cancelled": 2}.get(status, 1)
        self.quit()

    def reload(self, chosen=None):
        def ready(data):
            self.names = data
            names = sorted(data)
            self.selector.set_model(Gtk.StringList.new(names or [tr("Server auswählen")]))
            if chosen in names:
                self.selector.set_selected(names.index(chosen))
            self.link.set_sensitive(bool(names))
            if self.args:
                if self.args.profile not in names:
                    self.failed(b.Problem(tr("Profil nicht gefunden.")))
                    return
                self.selector.set_selected(names.index(self.args.profile))
                self.toggle()
        self.names = {}
        self.run_job(b.profiles, ready)

    def current(self):
        selected = self.selector.get_selected_item()
        return self.names.get(selected.get_string()) if selected else None

    def edit(self):
        if self.remote:
            self.info(tr("Bitte zuerst die Verbindung trennen."))
        elif uid := self.current():
            self.run_job(lambda: b.load(uid), self.editor)

    def delete(self):
        if self.remote:
            self.info(tr("Bitte zuerst die Verbindung trennen."))
        elif uid := self.current():
            name = self.selector.get_selected_item().get_string()
            self.dialog(tr("Server entfernen"), label(tr('„{name}“ aus dem Schlüsselbund entfernen?').format(name=name)),
                        tr("Entfernen"), lambda: self.run_job(lambda: b.forget(uid), lambda _: self.reload()))

    def editor(self, original):
        window = Gtk.Window(title=tr("Server bearbeiten") if original.get("id") else tr("Neue Verbindung"),
                            transient_for=self.win, modal=True, destroy_with_parent=True,
                            default_width=510)
        window.add_css_class("transfer")
        window.add_css_class("transfer-dialog")
        wrap = box(True, 10, 18)
        window.set_child(wrap)
        fields = {}
        protocols = ("SFTP", "FTPS", "SMB", "GitHub", "Nextcloud")
        rows = {}
        titles = {}
        for key, title, default in [("name", tr("Verbindungsname"), ""), ("protocol", tr("Protokoll"), "SFTP"),
                                    ("host", tr("Serveradresse"), ""), ("port", "Port", "22"),
                                    ("share", tr("Freigabe"), ""), ("branch", "Branch", ""),
                                    ("user", tr("Benutzername"), ""), ("password", tr("Passwort"), ""),
                                    ("local", tr("Lokaler Ordner"), str(Path.home())), ("folder", tr("Serverordner"), "/")]:
            row = box()
            rows[key] = row
            caption = titles[key] = label(title)
            caption.set_width_chars(17)
            row.append(caption)
            if key == "protocol":
                field = Gtk.DropDown.new_from_strings(["SFTP", "FTPS", "NAS (SMB)", "GitHub", "Nextcloud (WebDAV)"])
                field.set_selected(protocols.index(original.get(key, "SFTP")))
            else:
                field = Gtk.PasswordEntry(show_peek_icon=True) if key == "password" else Gtk.Entry()
                field.set_text(str(original.get(key, default)))
            fields[key] = field
            field.set_hexpand(True)
            row.append(field)
            wrap.append(row)
        note = Gtk.Label(wrap=True, xalign=0, max_width_chars=54)
        fields["share"].set_placeholder_text(tr("z. B. Fotos"))
        def select_protocol(widget=None, *_):
            protocol = protocols[fields["protocol"].get_selected()]
            nas, git, dav = protocol == "SMB", protocol == "GitHub", protocol == "Nextcloud"
            if widget is not None:
                fields["port"].set_text({"SMB": "445", "FTPS": "21", "SFTP": "22"}.get(protocol, "443"))
                fields["password"].set_text("")
                fields["user"].set_text("")
                fields["host"].set_text("")
            rows["share"].set_visible(nas)
            rows["branch"].set_visible(git)
            rows["port"].set_visible(not (git or dav))
            rows["host"].set_visible(not git)
            titles["host"].set_text(tr("NAS-Adresse") if nas else tr("Cloud-Adresse") if dav else tr("Serveradresse"))
            titles["folder"].set_text(tr("Startordner") if nas or git or dav else tr("Serverordner"))
            titles["user"].set_text("Repository" if git else tr("Benutzername"))
            titles["password"].set_text(tr("GitHub-Token") if git else tr("App-Passwort") if dav else tr("Passwort"))
            fields["branch"].set_placeholder_text(tr("Leer für Standardbranch"))
            fields["host"].set_placeholder_text(tr("z. B. nas.local") if nas else
                                               "https://cloud.example.org" if dav else tr("z. B. server.example.org"))
            fields["user"].set_placeholder_text(tr("Name oder DOMÄNE\\Name") if nas else tr("Besitzer/Projekt") if git else "")
            note.set_text({
                "SMB": tr("„/“ öffnet die Freigabe. SMB nur im vertrauenswürdigen Netz oder über VPN verwenden."),
                "GitHub": tr("GitHub.com · Für öffentliche Projekte ist Lesen ohne Token möglich. Ein bestätigter Upload erzeugt einen Commit."),
                "Nextcloud": tr("HTTPS-Adresse der Nextcloud oder WebDAV-Adresse aus den Dateieinstellungen eintragen. Verwende ein App-Passwort."),
            }.get(protocol, tr("Zugangsdaten werden im Schlüsselbund der Sitzung gespeichert.")))
        fields["protocol"].connect("notify::selected", select_protocol)
        select_protocol()
        status = box(False, 10)
        status.add_css_class("test-status")
        spinner = Gtk.Spinner()
        symbol = Gtk.Image(pixel_size=24)
        status.append(spinner)
        status.append(symbol)
        lines = box(True, 3)
        heading = label("")
        heading.add_css_class("test-heading")
        detail = Gtk.Label(wrap=True, xalign=0, max_width_chars=46,
                           wrap_mode=Pango.WrapMode.WORD_CHAR)
        lines.append(heading)
        lines.append(detail)
        status.append(lines)

        def feedback(state, title="", text=""):
            for name in ("pending", "passed", "failed"):
                status.remove_css_class(name)
            note.set_visible(not state)
            status.set_visible(bool(state))
            spinner.set_spinning(state == "pending")
            spinner.set_visible(state == "pending")
            symbol.set_visible(state in ("passed", "failed"))
            symbol.set_from_icon_name("object-select-symbolic" if state == "passed" else "dialog-warning-symbolic")
            heading.set_text(title)
            detail.set_text(text)
            if state:
                status.add_css_class(state)

        feedback(None)
        for key, field in fields.items():
            signal = "notify::selected" if key == "protocol" else "changed"
            field.connect(signal, lambda *_: feedback(None))
        wrap.append(note)
        wrap.append(status)
        actions = box()
        wrap.append(actions)
        draft = dict(original)
        draft.setdefault("id", uuid.uuid4().hex)
        def submit(test):
            def error(exc):
                wrap.set_sensitive(True)
                feedback("failed", tr("Verbindungstest fehlgeschlagen") if test else tr("Speichern fehlgeschlagen"),
                         message(exc))
            if self.busy:
                error(b.Problem(tr("Eine andere Aktion läuft noch. Bitte gleich erneut versuchen.")))
                return
            p = {k: w.get_text() for k, w in fields.items() if k != "protocol"}
            p["protocol"] = protocols[fields["protocol"].get_selected()]
            if p["protocol"] != "SMB":
                p.pop("share")
            else:
                p["share"] = p["share"].strip()
            git = p["protocol"] == "GitHub"
            if git:
                p["host"] = "api.github.com"
                p["branch"] = p["branch"].strip()
            else:
                p.pop("branch")
            if git or p["protocol"] == "Nextcloud":
                p["port"] = "443"
                p["user"] = p["user"].strip()
            p["id"] = draft["id"]
            p["name"] = p["name"].strip()
            p["host"] = p["host"].strip()
            def invalid(key, reason):
                fields[key].grab_focus()
                error(b.Problem(reason))
            optional = {"password", "branch"} if git else set()
            for key, value in p.items():
                if key not in titles:
                    continue
                title = titles[key].get_text()
                if not value and key not in optional:
                    return invalid(key, tr('Bitte das Feld „{title}“ ausfüllen.').format(title=title))
                if any(ord(c) < 32 for c in value):
                    return invalid(key, tr('Bitte Zeilenumbrüche und Steuerzeichen aus „{title}“ entfernen.').format(title=title))
            if "/" in p["host"] and p["protocol"] != "Nextcloud":
                return invalid("host", tr("Bitte nur den Hostnamen oder die IP-Adresse eingeben."))
            try:
                p["port"] = int(p["port"])
                if not 1 <= p["port"] <= 65535:
                    raise ValueError()
            except ValueError:
                return invalid("port", tr("Der Port muss zwischen 1 und 65535 liegen."))
            for key in ("local", "folder"):
                try:
                    p[key] = b.absolute(p[key])
                except b.Problem as exc:
                    return invalid(key, f"{titles[key].get_text()} – {exc}")
            if not path.isdir(p["local"]):
                return invalid("local", tr("Der lokale Ordner ist nicht verfügbar. Bitte den Pfad prüfen."))
            if git or p["protocol"] == "Nextcloud":
                try:
                    b.connect(p).close()  # Validate locally. Network access only on Test or Connect.
                except (ValueError, b.Problem) as exc:
                    if git:
                        key = "branch" if "Branch" in str(exc) else "user"
                        return invalid(key, tr("Bitte den Branch prüfen.") if key == "branch" else
                                       tr("Kopiere die Adresse der Projektseite in „Repository“, z. B. https://github.com/name/Transfer."))
                    return invalid("host", str(exc) if isinstance(exc, b.Problem) else tr("Bitte die HTTPS-Adresse prüfen."))
            if p["protocol"] == "SMB":
                try:
                    b.smb_root(p["host"], p["share"])
                    if any(c in p["folder"] for c in ("\\", ":")):
                        raise b.Problem(tr("Bitte den Startordner mit Schrägstrichen eingeben, z. B. /Bilder."))
                except b.Problem as exc:
                    error(exc)
                    return
            if p["protocol"] == "SFTP" and all(p[k] == draft.get(k) for k in ("host", "port", "protocol")):
                p["key"] = draft.get("key")
            if test:
                feedback("pending", tr("Verbindung wird getestet …"), tr("Transfer prüft den Lesezugriff auf den Startordner."))
            else:
                feedback("pending", tr("Verbindung wird gespeichert …"), tr("Transfer prüft den Eintrag im Schlüsselbund."))
            wrap.set_sensitive(False)
            def done(_):
                if test:
                    result = (tr("Öffentlich lesbar. Ohne Token ist kein Upload möglich.")
                              if git and not p["password"] else
                              tr("Startordner lesbar. Jetzt speichern und anschließend „Verbinden“ wählen."))
                    feedback("passed", tr("Verbindung erfolgreich"), result)
                    wrap.set_sensitive(True)
                else:
                    window.destroy()
                    self.info(tr("Verbindung gespeichert · ") + p["name"])
                    self.reload(p["name"])
            if test:
                def tested(data):
                    remote, _ = data
                    remote.close()
                    draft.update(p)
                    done(None)
                self.open_server(p, tested, error, window)
            else:
                def save_checked():
                    b.save(p)
                    if b.load(p["id"]) != p:
                        raise b.Problem(tr("Das Profil konnte im Schlüsselbund nicht bestätigt werden. Bitte erneut versuchen."))
                self.run_job(save_checked, done, error)
        def guide():
            help_view.show(window, protocols[fields["protocol"].get_selected()])
        help_view.bind_help(window, guide)
        actions.append(button("", guide, "flat", "help-browser", tr("Hilfe zur Verbindung (F1)")))
        actions.append(button(tr("Verbindung testen"), lambda: submit(True)))
        actions.append(Gtk.Box(hexpand=True))
        actions.append(button(tr("Abbrechen"), window.destroy))
        actions.append(button(tr("Speichern"), lambda: submit(False), "primary"))
        window.connect("close-request", lambda _: self.busy)
        window.present()

    def open_server(self, p, ready, failure, parent=None):
        def work():
            remote = b.connect(p)
            try:
                return remote, list(remote.listing(p["folder"]))
            except Exception:
                remote.close()
                raise
        def error(exc):
            if isinstance(exc, b.UnknownKey):
                fingerprint = str(exc)
                def trust():
                    p["key"] = fingerprint
                    self.open_server(p, ready, failure, parent)
                msg = Gtk.Label(label=f'{p["host"]}:{p["port"]}\n\n{fingerprint}\n\n'
                                      + tr('Bitte mit dem Fingerabdruck des Anbieters vergleichen.'),
                                selectable=True, wrap=True)
                w = self.dialog(tr("SSH-Schlüssel prüfen"), msg, tr("Schlüssel vertrauen"), trust,
                                lambda: failure(b.Problem(tr("Schlüssel nicht bestätigt."))))
                if parent:
                    w.set_transient_for(parent)
            elif p["protocol"] == "SMB" and isinstance(exc, OSError):
                failure(b.Problem(tr("NAS nicht erreichbar oder Zugriff verweigert. Bitte Adresse, Freigabe, Startordner und Anmeldung prüfen.")))
            else:
                failure(exc)
        self.run_job(work, ready, error)

    def disconnect(self):
        if self.remote:
            self.remote.close()
        self.remote = self.profile = None
        self.right.reset()
        self.selector.set_sensitive(True)
        self.link.set_label(tr("Verbinden"))
        self.dot.remove_css_class("connected")
        self.state.set_text(tr("Getrennt"))
        self.protocol.set_text("")
        self.lock.set_visible(False)
        self.arrows.set_sensitive(False)
        self.retry.set_visible(False)
        self.retry_job = None

    def toggle(self):
        if self.remote:
            self.disconnect()
            self.info(tr("Getrennt"))
            return
        uid = self.current()
        if not uid:
            return
        self.info(tr("Verbindung wird aufgebaut …"))
        def loaded(p):
            pinned = p.get("key")
            def ready(data):
                remote, items = data
                def display(_):
                    self.remote, self.profile = remote, p
                    self.link.set_label(tr("Trennen"))
                    self.selector.set_sensitive(False)
                    self.dot.add_css_class("connected")
                    self.state.set_text(tr("Verbunden"))
                    self.lock.set_visible(p["protocol"] != "SMB")
                    self.protocol.set_text("SMB · " + p["share"] if p["protocol"] == "SMB"
                                           else remote.endpoint if p["protocol"] == "GitHub" else p["protocol"])
                    self.protocol.set_max_width_chars(20)
                    self.protocol.set_ellipsize(Pango.EllipsizeMode.END)
                    self.protocol.set_tooltip_text(self.protocol.get_text())
                    self.arrows.set_sensitive(True)
                    self.right.show_items(p["folder"], items)
                    self.info(tr("Bereit"))
                    if self.args:
                        self.send(True, self.args.source, self.args.target)
                    else:
                        self.left.go(p["local"])
                if p.get("key") != pinned:
                    def failed(exc):
                        remote.close()
                        self.failed(exc)
                    self.run_job(lambda: b.save(p), display, failed)
                else:
                    display(None)
            self.open_server(p, ready, self.failed)
        self.run_job(lambda: b.load(uid), loaded)

    def repeat(self):
        if self.retry_job:
            job = self.retry_job
            profile = self.profile
            def ready(data):
                self.remote.close()
                self.remote, _ = data
                self.send(*job)
            self.open_server(profile, ready, self.failed)

    def send(self, upload, sources=None, target=None):
        if self.busy or not self.remote:
            return
        origin, dest = (self.left, self.right) if upload else (self.right, self.left)
        sources = sources or origin.selected()
        target = dest.cwd if target is None else target
        if not sources:
            self.info(tr("Bitte Dateien oder Ordner auswählen."))
            return
        self.retry_job = upload, sources, target
        self.retry.set_visible(False)
        self.progress.set_fraction(0)
        self.speed.set_text("")
        self.info(tr("Dateien werden geprüft …"))
        self.details.set_text("\n".join(sources))
        def error(exc):
            self.retry.set_visible(True)
            self.speed.set_text("")
            self.failed(exc)
        def reviewed(actions):
            files = [a for a in actions if not a.item.folder]
            total = sum(a.item.size for a in files)
            replace = sum(a.previous is not None for a in actions)
            lines = [(tr("Ersetzen") if a.previous else tr("Neu")) + "    " + a.src + "  →  " + a.dst
                     for a in actions]
            self.details.set_text("\n".join(lines))
            content = box(True, 12)
            content.append(Gtk.Label(label=self.profile["name"], xalign=0, wrap=True,
                                     css_classes=["heading"]))
            share = "/" + self.profile["share"] if self.profile["protocol"] == "SMB" else ""
            endpoint = getattr(self.remote, "endpoint", None) or (
                f'{self.profile["protocol"]} · {self.profile["host"]}:{self.profile["port"]}{share}')
            content.append(Gtk.Label(label=f"{endpoint}   →   {target}", xalign=0, wrap=True,
                                     wrap_mode=Pango.WrapMode.WORD_CHAR, selectable=True))
            git_upload = upload and self.profile["protocol"] == "GitHub"
            if git_upload:
                content.append(Gtk.Label(label=tr("Ein Commit für alle Dateien. Prüfe auch versteckte Dateien und mögliche Zugangsdaten."),
                                         xalign=0, wrap=True, max_width_chars=62))
            content.append(label(tr('{count} Dateien  ·  {size}  ·  {replace} ersetzen').format(count=len(files), size=size(total), replace=replace)))
            scroll = Gtk.ScrolledWindow(min_content_height=170, min_content_width=560)
            listing = label("\n".join(lines))
            listing.set_selectable(True)
            scroll.set_child(listing)
            content.append(scroll)
            def declined():
                self.info(tr("Abgebrochen"))
                self.details.set_text(tr("Keine ausstehenden Dateien"))
                if self.args:
                    self.finish("cancelled")
            def approved():
                started = time.monotonic()
                last = 0
                def update(name, done):
                    nonlocal last
                    now = time.monotonic()
                    if now - last < .09 and done != total:
                        return
                    last = now
                    rate = done / max(now - started, .01)
                    def paint():
                        self.info(("↑  " if upload else "↓  ") + name)
                        self.progress.set_fraction(min(1, done / max(1, total)))
                        seconds = int((total - done) / max(rate, 1))
                        self.speed.set_text(f"{done / max(total, 1):.0%}    {size(int(rate))}/s  ·  {seconds} s" if rate else "")
                    GLib.idle_add(paint)
                def success(_):
                    self.progress.set_fraction(1)
                    self.info(tr('Abgeschlossen · {count} Dateien · {size}').format(count=len(files), size=size(total)))
                    self.speed.set_text("")
                    self.details.set_text(tr("Keine ausstehenden Dateien"))
                    if self.args:
                        self.finish("ok")
                    else:
                        dest.refresh()
                self.run_job(lambda: b.execute(self.remote, upload, actions, self.stop, update),
                             success, error, True)
            self.dialog(tr("Upload bestätigen") if upload else tr("Download bestätigen"), content,
                        tr("Commit erstellen") if git_upload else tr("Hochladen") if upload else tr("Herunterladen"),
                        approved, declined)
        self.run_job(lambda: b.review(self.remote, upload, sources, target, self.stop),
                     reviewed, error, True)


def main():
    parser = argparse.ArgumentParser(prog="transfer", description=tr("Transfer – SFTP, FTPS, NAS (SMB), GitHub und Nextcloud"))
    parser.add_argument("--version", action="version", version=f"Transfer {VERSION}")
    commands = parser.add_subparsers(dest="command")
    upload = commands.add_parser("upload", help=tr("Upload zur Bestätigung vorlegen"))
    upload.add_argument("--profile", required=True)
    upload.add_argument("--source", required=True, action="append", type=os.path.abspath)
    upload.add_argument("--target", required=True)
    args = parser.parse_args()
    if not Gdk.Display.get_default():
        print(json.dumps({"status": "error", "message": tr("Grafische Sitzung erforderlich.")}))
        return 1
    GLib.set_prgname(APP)
    app = Transfer(args if args.command else None)
    status = app.run([sys.argv[0]])
    return app.result if args.command else status


if __name__ == "__main__":
    sys.exit(main())

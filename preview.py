import os
from PIL import ImageGrab
from main import Transfer, GLib, Gtk, b

def capture():
    items = [b.Entry(n, True, 0, 1797062000) for n in ('Bilder','Downloads','Skripte')]
    items += [b.Entry(n, False, s*1000, 1797062000) for n,s in [('index.html',24),('kontakt.html',12),('style.css',8),('logo.svg',42)]]
    app.left.show_items('/home/demo/Webseite',items)
    app.left.rows.select_row(app.left.rows.get_row_at_index(3))
    app.right.show_items('/htdocs',items[:-1])
    app.selector.set_model(Gtk.StringList.new(['Meine Webseite']))
    app.link.set_label("Trennen")
    app.link.set_sensitive(True)
    app.dot.add_css_class('connected')
    app.state.set_text('Verbunden')
    app.lock.set_visible(True)
    app.protocol.set_text("SFTP")
    app.arrows.set_sensitive(True)
    app.info("↑   Bilder/berge.jpg")
    app.progress.set_fraction(.68)
    app.speed.set_text('68 %     4,2 MB/s')
    if os.getenv("TRANSFER_NAS"):
        app.selector.set_model(Gtk.StringList.new(["Familien-NAS"]))
        app.lock.set_visible(False)
        app.protocol.set_text("SMB · Fotos")
        app.right.show_items("/Reisen", items[:2])
        app.left.show_items("/home/demo/Bilder", [
            b.Entry("Harz", True, 0, 1797062000),
            b.Entry("Brocken.jpg", False, 2450000, 1797062000),
            b.Entry("Ilsetal.jpg", False, 3600000, 1797062000)])
        app.left.rows.select_row(app.left.rows.get_row_at_index(1))
        app.info("↑   Brocken.jpg")
    if os.getenv("TRANSFER_EDITOR"):
        app.link.set_label("Verbinden")
        app.state.set_text("Getrennt")
        app.dot.remove_css_class("connected")
        app.lock.set_visible(False)
        app.protocol.set_text("")
        app.speed.set_text("")
        app.progress.set_fraction(0)
        app.info("")
        app.right.show_items("/", [])
        if os.getenv("TRANSFER_TEST_RESULT"):
            from cloud import GitHub
            GitHub.listing = lambda self, folder: []
            app.editor(dict(name="GitHub – Transfer", protocol="GitHub", user="demo/Transfer", password="demo",
                            branch="main", port=443, local="/", folder="/"))
            window = next(w for w in Gtk.Window.get_toplevels() if w.get_title() in ("Server bearbeiten", "Neue Verbindung"))
            for w in window.get_child().get_last_child():
                if isinstance(w, Gtk.Button) and w.get_label() == "Verbindung testen":
                    w.emit("clicked")
        elif os.getenv("TRANSFER_GITHUB"):
            app.editor(dict(name="Webseite", protocol="GitHub", host="api.github.com", user="beispiel/webseite",
                            branch="main", port=443, local="/home/demo/Webseite", folder="/"))
        elif os.getenv("TRANSFER_NEXTCLOUD"):
            app.editor(dict(name="Meine Cloud", protocol="Nextcloud", host="https://cloud.example.org",
                            user="demo", port=443, local="/home/demo/Bilder", folder="/Fotos"))
        else:
            app.editor(dict(name="Familien-NAS", protocol="SMB", host="nas.local", share="Fotos",
                        port=445, user="demo", local="/home/demo/Bilder", folder="/Reisen"))
        GLib.timeout_add(200, center_editor)
    if os.getenv("TRANSFER_HELP"):
        from help_view import show
        guide = show(app.win, os.environ["TRANSFER_HELP"])
        guide.set_default_size(1160, 786)
        guide.search.set_text("Freigabe" if os.environ["TRANSFER_HELP"] == "SMB" else "")
    GLib.timeout_add(450, save)

def center_editor():
    # Standalone Xvfb has no window manager to position modal dialogs.
    import ctypes as c
    from gi.repository import GdkX11
    x = c.CDLL("libX11.so.6")
    x.XOpenDisplay.restype = c.c_void_p
    display = c.c_void_p(x.XOpenDisplay(None))
    if display:
        for w in app.get_windows() + list(Gtk.Window.get_toplevels()):
            if w is not app.win and w.get_visible() and w.get_transient_for() == app.win:
                surface = w.get_surface()
                x.XMoveWindow(display, surface.get_xid(), (1160-surface.get_width())//2,
                              (786-surface.get_height())//2)
        x.XCloseDisplay(display)


def save():
    ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).save(os.environ.get("TRANSFER_SCREENSHOT", "transfer-screen.png"))
    app.quit()

b.profiles = lambda: {}
app=Transfer(None)
app.connect_after('activate', lambda a: a.arrows.get_last_child().set_has_tooltip(False))
GLib.timeout_add(850,capture)
app.run([])

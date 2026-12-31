from transfer_language import tr
import os
from PIL import ImageGrab
from main import Transfer, GLib, Gtk, b

def capture():
    items = [b.Entry(n, True, 0, 1797062000) for n in (tr('Bilder'),'Downloads',tr('Skripte'))]
    items += [b.Entry(n, False, s*1000, 1797062000) for n,s in [('index.html',24),('contact.html',12),('style.css',8),('logo.svg',42)]]
    app.left.show_items(tr('/home/demo/Webseite'),items)
    app.left.rows.select_row(app.left.rows.get_row_at_index(3))
    app.right.show_items('/htdocs',items[:-1])
    app.selector.set_model(Gtk.StringList.new([tr('Meine Webseite')]))
    app.link.set_label(tr("Trennen"))
    app.link.set_sensitive(True)
    app.dot.add_css_class('connected')
    app.state.set_text(tr('Verbunden'))
    app.lock.set_visible(True)
    app.protocol.set_text("SFTP")
    app.arrows.set_sensitive(True)
    app.info(tr("↑   Bilder/berge.jpg"))
    app.progress.set_fraction(.68)
    app.speed.set_text(tr('68 %     4,2 MB/s'))
    if os.getenv("TRANSFER_NAS"):
        app.selector.set_model(Gtk.StringList.new([tr("Familien-NAS")]))
        app.lock.set_visible(False)
        app.protocol.set_text(tr("SMB · Fotos"))
        app.right.show_items(tr("/Reisen"), items[:2])
        app.left.show_items(tr("/home/demo/Bilder"), [
            b.Entry("Harz", True, 0, 1797062000),
            b.Entry("Brocken.jpg", False, 2450000, 1797062000),
            b.Entry("Ilsetal.jpg", False, 3600000, 1797062000)])
        app.left.rows.select_row(app.left.rows.get_row_at_index(1))
        app.info("↑   Brocken.jpg")
    if os.getenv("TRANSFER_EDITOR"):
        app.link.set_label(tr("Verbinden"))
        app.state.set_text(tr("Getrennt"))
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
            window = next(w for w in Gtk.Window.get_toplevels() if w.get_title() in (tr("Server bearbeiten"), tr("Neue Verbindung")))
            for w in window.get_child().get_last_child():
                if isinstance(w, Gtk.Button) and w.get_label() == tr("Verbindung testen"):
                    w.emit("clicked")
        elif os.getenv("TRANSFER_GITHUB"):
            app.editor(dict(name=tr("Webseite"), protocol="GitHub", host="api.github.com", user="demo/Transfer",
                            branch="main", port=443, local=tr("/home/demo/Webseite"), folder="/"))
        elif os.getenv("TRANSFER_NEXTCLOUD"):
            app.editor(dict(name=tr("Meine Cloud"), protocol="Nextcloud", host="https://cloud.example.org",
                            user="demo", port=443, local=tr("/home/demo/Bilder"), folder=tr("/Fotos")))
        else:
            app.editor(dict(name=tr("Familien-NAS"), protocol="SMB", host="nas.local", share=tr("Fotos"),
                        port=445, user="demo", local=tr("/home/demo/Bilder"), folder=tr("/Reisen")))
        GLib.timeout_add(200, center_editor)
    if os.getenv("TRANSFER_CHOOSER"):
        app.choose_language()
        GLib.timeout_add(200, center_editor)
    if os.getenv("TRANSFER_HELP"):
        from help_view import show
        guide = show(app.win, os.environ["TRANSFER_HELP"])
        guide.set_default_size(1160, 786)
        guide.search.set_text(tr("Freigabe") if os.environ["TRANSFER_HELP"] == "SMB" else "")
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

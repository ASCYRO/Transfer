"""Loopback-only fixtures. Run inside a disposable keyring and Xvfb."""
from transfer_language import LANG, tr
import os
import socket
import ssl
import subprocess
import tempfile
import threading
import unittest
import unittest.mock
from pathlib import Path
import paramiko as ssh
import backend as b


class Login(ssh.ServerInterface):
    def check_auth_password(self, user, password):
        return ssh.AUTH_SUCCESSFUL if (user, password) == ("tester", "dummy") else ssh.AUTH_FAILED

    def check_channel_request(self, kind, chanid):
        return ssh.OPEN_SUCCEEDED if kind == "session" else ssh.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED


class Files(ssh.SFTPServerInterface):
    def __init__(self, server, root):
        super().__init__(server)
        self.root = root

    def p(self, name):
        return safe(self.root, name)

    def lstat(self, name):
        return ssh.SFTPAttributes.from_stat(self.p(name).stat())

    def list_folder(self, name):
        return [ssh.SFTPAttributes.from_stat(f.stat(), f.name) for f in self.p(name).iterdir()]

    def open(self, name, flags, attr):
        h = ssh.SFTPHandle(flags)
        if flags & os.O_WRONLY:
            h.writefile = self.p(name).open("xb")
        else:
            h.readfile = self.p(name).open("rb")
        return h

    def mkdir(self, name, attr):
        self.p(name).mkdir()
        return ssh.SFTP_OK

    def rename(self, old, new):
        self.p(old).rename(self.p(new))
        return ssh.SFTP_OK

    posix_rename = rename

    def remove(self, name):
        self.p(name).unlink()
        return ssh.SFTP_OK

    def rmdir(self, name):
        self.p(name).rmdir()
        return ssh.SFTP_OK


def safe(root, name):
    p = (root / name.lstrip("/")).resolve()
    assert p.is_relative_to(root)
    return p


def listener():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    s.listen()
    return s


def serve(sock, handler):
    while True:
        try:
            conn, _ = sock.accept()
        except OSError:
            return
        threading.Thread(target=handler, args=(conn,), daemon=True).start()


def ftp(conn, root, context):
    def reply(line):
        conn.sendall((line + "\r\n").encode())
    reply("220 ready")
    assert conn.recv(100) == b"AUTH TLS\r\n"
    reply("234 ready")
    try:
        conn = context.wrap_socket(conn, server_side=True)
    except ssl.SSLError:
        return
    logged = secure = False
    with conn, conn.makefile("rb") as stream:
        for line in stream:
            cmd, _, arg = line.decode().rstrip("\r\n").partition(" ")
            if cmd == "USER":
                user = arg
                reply("331 password")
            elif cmd == "PASS":
                logged = (user, arg) == ("tester", "dummy")
                reply("230 ok" if logged else "530 failed")
            elif cmd == "PROT":
                secure = arg == "P"
                reply("200 ok")
            elif cmd in ("PBSZ", "TYPE"):
                reply("200 ok")
            else:
                assert logged and secure
                p = safe(root, arg)
                if cmd == "PASV":
                    data = listener()
                    a, c = divmod(data.getsockname()[1], 256)
                    reply(f"227 (127,0,0,1,{a},{c})")
                elif cmd in ("MLSD", "RETR", "STOR"):
                    reply("150 go")
                    with data, context.wrap_socket(data.accept()[0], server_side=True) as channel:
                        if cmd == "MLSD":
                            for f in p.iterdir():
                                kind = "dir" if f.is_dir() else "file"
                                channel.sendall(f"type={kind};size={f.stat().st_size}; {f.name}\r\n".encode())
                        elif cmd == "RETR":
                            channel.sendall(p.read_bytes())
                        else:
                            with p.open("wb") as out:
                                while buf := channel.recv(8192):
                                    out.write(buf)
                        channel.unwrap().close()
                    reply("226 done")
                elif cmd == "MKD":
                    p.mkdir()
                    reply(f'257 "{arg}"')
                elif cmd == "RNFR":
                    old = p
                    reply("350 ok")
                elif cmd == "RNTO":
                    old.rename(p)
                    reply("250 ok")
                elif cmd in ("DELE", "RMD"):
                    p.rmdir() if p.is_dir() else p.unlink()
                    reply("250 done")
                else:
                    reply("500 unknown")


class Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.remote = self.root / "server"
        self.remote.mkdir()
        self.sock = listener()
        self.addCleanup(self.sock.close)
        self.p = dict(name="Test", id=b.uuid.uuid4().hex, host="127.0.0.1",
                      port=self.sock.getsockname()[1], user="tester", password="dummy",
                      folder="/", local=str(self.root), protocol="SFTP")
        self.stop = threading.Event()

    def start_ssh(self):
        key = ssh.RSAKey.generate(2048)
        def handle(conn):
            t = ssh.Transport(conn)
            t.add_server_key(key)
            t.set_subsystem_handler("sftp", ssh.SFTPServer, Files, self.remote)
            try:
                t.start_server(server=Login())
            except (EOFError, ConnectionResetError, ssh.SSHException):
                t.close()
        threading.Thread(target=serve, args=(self.sock, handle), daemon=True).start()
        with self.assertRaises(b.UnknownKey) as err:
            b.connect(self.p)
        self.p["key"] = str(err.exception)

    def test_nas_paths(self):
        self.assertEqual(b.smb_root("nas.local", "Demo Fotos"), "smb://nas.local/Demo%20Fotos")
        for host, share in [("smb://nas", "home"), ("user@nas", "home"), ("nas", ".."),
                            ("nas", "foo/bar"), ("nas", "foo\\bar"), ("nas:445", "home")]:
            with self.assertRaises(b.Problem):
                b.smb_root(host, share)
        client = b.SMB.__new__(b.SMB)
        client.root = b.smb_root("nas.local", "Bilder")
        self.assertEqual(client.url("/ä #%.jpg"), "smb://nas.local/Bilder/%C3%A4%20%23%25.jpg")
        for name in ("/../private", "/a\\..\\b", "/a:stream"):
            with self.assertRaises(b.Problem):
                client.url(name)

    def test_sftp(self):
        self.start_ssh()
        with self.assertRaises(b.Problem):
            b.connect(dict(self.p, key="changed"))
        with self.assertRaises(ssh.AuthenticationException):
            b.connect(dict(self.p, password="wrong"))
        self.roundtrip()

    def test_ftps(self):
        self.p["protocol"] = "FTPS"
        crt, key = self.root / "cert", self.root / "key"
        subprocess.run(["openssl", "req", "-x509", "-nodes", "-newkey", "rsa:2048",
                        "-subj", "/CN=localhost", "-addext", "subjectAltName=IP:127.0.0.1",
                        "-keyout", key, "-out", crt], check=True, stderr=subprocess.DEVNULL)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(crt, key)
        threading.Thread(target=serve, args=(self.sock, lambda s: ftp(s, self.remote, ctx)),
                         daemon=True).start()
        with self.assertRaises(ssl.SSLCertVerificationError):
            b.connect(self.p)
        with unittest.mock.patch.dict(os.environ, SSL_CERT_FILE=str(crt)):
            self.roundtrip()

    def roundtrip(self):
        s = b.connect(self.p)
        self.addCleanup(s.close)
        folder = self.root / "Daten"
        folder.mkdir()
        src = folder / "ä.txt"
        src.write_bytes(os.urandom(200000))
        dst = self.root / "download"
        dst.mkdir()
        def run(up, sources, target):
            plan = b.review(s, up, sources, target, self.stop)
            b.execute(s, up, plan, self.stop, lambda *_: None)
        run(True, [str(folder)], "/")
        run(False, ["/Daten"], str(dst))
        self.assertEqual((dst / "Daten/ä.txt").read_bytes(), src.read_bytes())
        src.write_bytes(b"new")
        run(True, [str(src)], "/Daten")
        plan = b.review(s, True, [str(src)], "/Daten", self.stop)
        self.assertTrue(plan[0].previous)
        src.write_bytes(b"bad")
        with self.assertRaises(b.Problem):
            b.execute(s, True, plan, self.stop, lambda *_: None)
        self.assertEqual((self.remote / "Daten/ä.txt").read_bytes(), b"new")
        self.stop.set()
        with self.assertRaises(b.Problem):
            run(True, [str(src)], "/")
        s.rename("/Daten/ä.txt", "/Daten/neu")
        s.remove("/Daten/neu", False)
        s.remove("/Daten", True)
        self.assertEqual(list(s.listing("/")), [])

    @unittest.skipUnless(os.getenv("TRANSFER_TEST_KEYRING") == "isolated", "test session required")
    def test_help(self):
        from main import Transfer, Gdk, GLib, Gtk, help_view
        app = Transfer(None)
        errors = []

        def key(window, symbol):
            for controller in window.observe_controllers():
                if isinstance(controller, Gtk.EventControllerKey):
                    if controller.emit("key-pressed", symbol, 0, Gdk.ModifierType(0)):
                        return
            self.fail("Shortcut was not handled")

        def verify():
            if app.busy:
                return True
            try:
                key(app.win, Gdk.KEY_F1)
                guide = app.win.transfer_guide
                self.assertEqual(guide.topics.get_selected_row().topic, "start")
                for topic in help_view.TOPICS:
                    guide.topics.select_row(guide.rows[topic])
                    self.assertEqual(guide.topics.get_selected_row().topic, topic)
                for query, topic in [("NAS", "SMB"), ("fingerabdruck", "SFTP"),
                                     ("GitHub", "GitHub"), ("WebDAV", "Nextcloud"), ("Zertifikat", "FTPS"), ("befehlszeile", "cli")]:
                    if LANG == "en":
                        query = {"fingerabdruck": "fingerprint", "Zertifikat": "certificate",
                                 "befehlszeile": "command line"}.get(query, query)
                    guide.search.set_text(query)
                    self.assertEqual(guide.topics.get_selected_row().topic, topic)
                guide.search.set_text("xyz-not-found")
                self.assertIsNone(guide.topics.get_selected_row())
                key(guide, Gdk.KEY_Escape)
                self.assertEqual(guide.search.get_text(), "")
                key(guide, Gdk.KEY_Escape)
                self.assertIsNone(app.win.transfer_guide)
                app.editor(dict(protocol="SMB", share="Fotos", name="Test"))
                editor = next(w for w in Gtk.Window.get_toplevels() if w.get_transient_for() == app.win and w.get_title() in (tr("Server bearbeiten"), tr("Neue Verbindung")))
                key(editor, Gdk.KEY_F1)
                self.assertEqual(editor.transfer_guide.topics.get_selected_row().topic, "SMB")
                editor.transfer_guide.close()
                editor.destroy()
            except Exception as exc:
                errors.append(exc)
            app.quit()
            return False

        GLib.timeout_add(120, verify)
        app.run([])
        if errors:
            raise errors[0]

    @unittest.skipUnless(os.getenv("TRANSFER_TEST_KEYRING") == "isolated", "test session required")
    def test_connection_feedback(self):
        from main import Transfer, Gtk, GLib
        from cloud import GitHub
        app = Transfer(None)
        stages, errors = [], []

        def verify():
            if app.busy:
                return True
            try:
                if not stages:
                    app.editor(dict(protocol="GitHub", name="Test", user="thub", port=443))
                window = next(w for w in Gtk.Window.get_toplevels() if w.get_transient_for() == app.win and w.get_title() in (tr("Server bearbeiten"), tr("Neue Verbindung")))
                wrap = window.get_child()
                status = next(w for w in wrap if w.has_css_class("test-status"))
                repo = next(row.get_last_child() for row in wrap if isinstance(row, Gtk.Box)
                            and isinstance(row.get_first_child(), Gtk.Label)
                            and row.get_first_child().get_text() == "Repository")
                test = next(w for w in wrap.get_last_child() if isinstance(w, Gtk.Button)
                            and w.get_label() == tr("Verbindung testen"))
                if not stages:
                    test.emit("clicked")
                    self.assertTrue(status.get_visible() and status.has_css_class("failed"))
                    repo.set_text("demo/Transfer")
                    self.assertFalse(status.get_visible())
                else:
                    self.assertTrue(wrap.get_sensitive())
                    self.assertTrue(status.get_visible() and status.has_css_class(stages[-1]))
                    if len(stages) == 2:
                        repo.set_text("demo/anderes")
                        self.assertFalse(status.get_visible())
                        window.destroy()
                        app.quit()
                        return False
                test.emit("clicked")
                self.assertTrue(status.get_visible() and status.has_css_class("pending"))
                stages.append("passed" if not stages else "failed")
                return True
            except Exception as exc:
                errors.append(exc)
                app.quit()
                return False

        with unittest.mock.patch.object(GitHub, "listing", side_effect=[[], b.Problem("HTTP 401")]):
            GLib.timeout_add(100, verify)
            GLib.timeout_add_seconds(8, app.quit)
            app.run([])
        if errors:
            raise errors[0]
        self.assertEqual(stages, ["passed", "failed"])

    @unittest.skipUnless(os.getenv("TRANSFER_TEST_KEYRING") == "isolated", "test session required")
    def test_nas_editor(self):
        self.p.update(protocol="SMB", share="Meine Fotos", port=1445, user="WORKGROUP\\demo")
        self.test_editor()

    @unittest.skipUnless(os.getenv("TRANSFER_TEST_KEYRING") == "isolated", "test session required")
    def test_github_editor(self):
        self.p.update(protocol="GitHub", host="api.github.com", port=443, user="demo/website", branch="feature/docs", password="")
        self.test_editor()

    @unittest.skipUnless(os.getenv("TRANSFER_TEST_KEYRING") == "isolated", "test session required")
    def test_new_github_profile(self):
        from main import Transfer, Gtk, GLib
        app = Transfer(None)
        stages = []
        profile = dict(protocol="GitHub", name="GitHub – Transfer", user="thub",
                       password="dummy", local=str(self.root), folder="/", branch="")
        def check():
            if app.busy:
                return True
            if not stages:
                app.editor(profile)
                window = next(w for w in Gtk.Window.get_toplevels() if w.get_transient_for() == app.win)
                wrap = window.get_child()
                save = wrap.get_last_child().get_last_child()
                status = next(w for w in wrap if w.has_css_class("test-status"))
                save.emit("clicked")
                if status.get_visible() and status.has_css_class("failed"):
                    stages.append("invalid")
                repo = next(row.get_last_child() for row in wrap if isinstance(row, Gtk.Box)
                            and isinstance(row.get_first_child(), Gtk.Label)
                            and row.get_first_child().get_text() == "Repository")
                repo.set_text("https://github.com/demo/Transfer")
                save.emit("clicked")
                if status.has_css_class("pending"):
                    stages.append("pending")
                return True
            if app.current():
                self.addCleanup(b.forget, app.current())
                if b.load(app.current())["user"] == "https://github.com/demo/Transfer" and tr("Verbindung gespeichert · ") in app.status.get_text():
                    stages.append("verified")
            app.quit()
            return False
        GLib.timeout_add(130, check)
        timer = GLib.timeout_add_seconds(8, app.quit)
        app.run([])
        GLib.source_remove(timer)
        self.assertEqual(stages, ["invalid", "pending", "verified"])

    @unittest.skipUnless(os.getenv("TRANSFER_TEST_KEYRING") == "isolated", "test session required")
    def test_nextcloud_editor(self):
        self.p.update(protocol="Nextcloud", host="https://cloud.example.org", port=443)
        self.test_editor()

    @unittest.skipUnless(os.getenv("TRANSFER_TEST_KEYRING") == "isolated", "test session required")
    def test_editor(self):
        from main import Transfer, GLib, Gtk
        app = Transfer(None)
        passed = []
        def check():
            if app.busy:
                return True
            if not passed:
                app.editor(self.p)
                dialog = next(w for w in Gtk.Window.get_toplevels() if w.get_transient_for() == app.win and w.get_title() in (tr("Server bearbeiten"), tr("Neue Verbindung")))
                dialog.get_child().get_last_child().get_last_child().emit("clicked")
                passed.append("saved")
                return True
            if app.current() == self.p["id"]:
                passed.append("loaded")
            app.quit()
            return False
        GLib.timeout_add(150, check)
        timer = GLib.timeout_add_seconds(8, app.quit)
        app.run([])
        GLib.source_remove(timer)
        self.addCleanup(b.forget, self.p["id"])
        self.assertEqual(passed, ["saved", "loaded"])
        saved = b.load(self.p["id"])
        for k, v in self.p.items():
            self.assertEqual(saved[k], v)
        b.save(dict(self.p, name="Geändert"))
        self.assertEqual(b.profiles().get("Geändert"), self.p["id"])

    @unittest.skipUnless(os.getenv("TRANSFER_TEST_KEYRING") == "isolated", "test session required")
    def test_gui(self):
        from main import Transfer, GLib, Gtk, argparse
        self.start_ssh()
        b.save(self.p)
        self.addCleanup(b.forget, self.p["id"])
        self.assertEqual(b.profiles()["Test"], self.p["id"])
        self.assertEqual(b.load(self.p["id"]), self.p)
        src = self.root / "hello"
        src.write_text("test")
        for approve in (False, True):
            app = Transfer(argparse.Namespace(source=[str(src)], profile="Test", target="/"))
            seen = []
            def click():
                for w in app.get_windows() + list(Gtk.Window.get_toplevels()):
                    if w.get_title() == tr("Upload bestätigen"):
                        seen.append(not (self.remote / "hello").exists())
                        btn = w.get_child().get_last_child().get_last_child()
                        (btn if approve else btn.get_prev_sibling()).emit("clicked")
                        return False
                return True
            GLib.timeout_add(100, click)
            timer = GLib.timeout_add_seconds(12, app.quit)
            app.run([])
            GLib.source_remove(timer)
            self.assertEqual(seen, [True])
            self.assertEqual(app.result, 0 if approve else 2)
            self.assertEqual((self.remote / "hello").exists(), approve)


class LanguageTests(unittest.TestCase):
    def test_language_selection(self):
        import transfer_language as lang
        self.assertEqual(lang.language("system", {"LANG": "de_DE.UTF-8"}), "de")
        self.assertEqual(lang.language("system", {"LANGUAGE": "en_GB:de", "LANG": "de_DE.UTF-8"}), "en")
        self.assertEqual(lang.language("de", {"LANG": "en_US"}), "de")
        self.assertEqual(lang.language("system", {"LANG": "fr_FR"}), "en")
        with tempfile.TemporaryDirectory() as tmp, unittest.mock.patch.dict(os.environ, XDG_CONFIG_HOME=tmp):
            self.assertEqual(lang.preference(), "system")
            for code in ("en", "de", "system"):
                lang.save_language(code)
                self.assertEqual(lang.preference(), code)
            lang.preference_path().write_text("invalid")
            self.assertEqual(lang.preference(), "system")

    def test_language_dialog(self):
        from main import Transfer, Gtk, GLib
        import transfer_language as lang
        app = Transfer(None)
        results = []
        def check_dialog():
            if app.busy:
                return True
            try:
                window = app.choose_language()
                content = window.get_child()
                selector = content.get_first_child().get_first_child()
                selector.set_selected(2)
                content.get_last_child().get_last_child().emit("clicked")
                results.append(lang.preference())
                window = app.choose_language()
                results.append(window.get_child().get_first_child().get_first_child().get_selected())
                window.destroy()
            finally:
                app.quit()
            return False
        with tempfile.TemporaryDirectory() as tmp, unittest.mock.patch.dict(os.environ, XDG_CONFIG_HOME=tmp), unittest.mock.patch.object(b, "profiles", return_value={}):
            GLib.timeout_add(100, check_dialog)
            app.run([])
        self.assertEqual(results, ["en", 2])


if __name__ == "__main__":
    unittest.main()

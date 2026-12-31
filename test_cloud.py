import os
import ssl
import subprocess
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

import backend as b


class DAV(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, data=b""):
        self.send_response(status)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_PROPFIND(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        if self.headers.get("Depth") != "1" or not self.headers.get("Authorization", "").startswith("Basic "):
            return self.reply(401)
        if self.path != "/cloud/remote.php/dav/files/demo/":
            return self.reply(302)
        xml = '<multistatus xmlns="DAV:">'
        for name, content in [(self.path, b""), *self.server.files.items()]:
            kind = "<collection/>" if name.endswith("/") else ""
            xml += (f"<response><href>{name}</href><propstat><prop><resourcetype>{kind}</resourcetype>"
                    f"<getcontentlength>{len(content)}</getcontentlength></prop>"
                    "<status>HTTP/1.1 200 OK</status></propstat></response>")
        self.reply(207, (xml + "</multistatus>").encode())

    def do_GET(self):
        self.reply(200, self.server.files[self.path])

    def do_PUT(self):
        if self.headers.get("If-None-Match") != "*" or self.path in self.server.files:
            return self.reply(412)
        self.server.files[self.path] = self.rfile.read(int(self.headers["Content-Length"]))
        self.reply(201)

    def do_MOVE(self):
        target = urlsplit(self.headers["Destination"]).path
        if self.headers["Overwrite"] != ("T" if target in self.server.files else "F"):
            return self.reply(412)
        self.server.files[target] = self.server.files.pop(self.path)
        self.reply(201)


class CloudTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.stop = threading.Event()

    def transfer(self, remote, files, upload=True):
        actions = b.review(remote, upload, files, "/" if upload else str(self.root), self.stop)
        b.execute(remote, upload, actions, self.stop, lambda *_: None)

    def test_nextcloud(self):
        cert, key = self.root / "cert", self.root / "key"
        subprocess.run(["openssl", "req", "-x509", "-nodes", "-newkey", "rsa:2048",
                        "-subj", "/CN=localhost", "-addext", "subjectAltName=IP:127.0.0.1",
                        "-keyout", key, "-out", cert], check=True, stderr=subprocess.DEVNULL)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(cert, key)
        server = HTTPServer(("127.0.0.1", 0), DAV)
        server.files = {}
        server.socket = ctx.wrap_socket(server.socket, server_side=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        p = dict(protocol="Nextcloud", host=f"https://127.0.0.1:{server.server_port}/cloud", user="demo", password="test")
        remote = b.connect(p)
        with self.assertRaises(ssl.SSLCertVerificationError):
            remote.listing("/")
        with self.assertRaises(b.Problem):
            b.connect(dict(p, host="http://example.org"))
        with patch.dict(os.environ, SSL_CERT_FILE=str(cert)):
            with self.assertRaisesRegex(b.Problem, "302"):
                remote.listing("/redirect")
            src = self.root / "Grüße 1.txt"
            for data in (b"first", b"second"):
                src.write_bytes(data)
                self.transfer(remote, [str(src)])
                self.assertEqual(list(server.files.values()), [data])
            src.unlink()
            self.transfer(b.connect(dict(p, host=remote.endpoint + "/")), ["/" + src.name], False)
            self.assertEqual(src.read_bytes(), b"second")
            with self.assertRaises(b.Problem):
                remote.remove("/Fotos", True)

    def test_github(self):
        remote = b.connect(dict(protocol="GitHub", user="https://github.com/demo/projekt", password="test"))
        writes = []
        refs = {"": {"default_branch": "main"}, "/git/ref/heads/main": {"object": {"sha": "start"}},
                "/git/commits/start": {"tree": {"sha": "base"}}, "/git/trees/base": {"tree": []}}

        def api(route, payload=None, method=None):
            if payload is None:
                return refs[route]
            writes.append((route, payload, method))
            return {"sha": "new"}

        remote.api = api
        folder = self.root / "site"
        (folder / ".git").mkdir(parents=True)
        for name in ("a", "b", ".git/config"):
            (folder / name).write_text("data")
        actions = b.review(remote, True, [str(folder)], "/", self.stop)
        self.assertEqual(writes, [])
        self.assertEqual(remote.endpoint, "GitHub · demo/projekt · main")
        head = refs["/git/ref/heads/main"]["object"]
        head["sha"] = "other"
        with self.assertRaises(b.Problem):
            b.execute(remote, True, actions, self.stop, lambda *_: None)
        head["sha"] = "start"
        self.assertEqual(writes, [])
        b.execute(remote, True, actions, self.stop, lambda *_: None)
        self.assertEqual([w[0] for w in writes], ["/git/blobs"] * 2 + ["/git/trees", "/git/commits", "/git/refs/heads/main"])
        self.assertEqual({v["path"] for v in writes[2][1]["tree"]}, {"site/a", "site/b"})
        self.assertEqual(writes[3][1]["parents"], ["start"])
        self.assertEqual(writes[-1][1:], ({"sha": "new", "force": False}, "PATCH"))

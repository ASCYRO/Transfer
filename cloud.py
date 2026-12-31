"""HTTPS-only WebDAV and Git data transports for Transfer."""
from transfer_language import tr
import base64
import hashlib
import http.client
import json
import os
import posixpath as path
import re
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from urllib.parse import quote, unquote, urlsplit

from backend import Entry, Problem, absolute, check, clean


class HTTPS:
    def request(self, method, route, *, data=None, headers=None, download=None):
        # No proxy from the environment, redirects or credential-bearing URLs.
        conn = http.client.HTTPSConnection(self.authority, timeout=35)
        try:
            conn.request(method, route, data, {"User-Agent": "Transfer/0.6",
                                             **self.headers, **(headers or {})})
            response = conn.getresponse()
            status = response.status
            if not 200 <= status < 300 or (status == 207 and method != "PROPFIND"):
                reason = {
                    401: tr("Anmeldung fehlgeschlagen. Prüfe Token oder App-Passwort."),
                    403: tr("Zugriff verweigert. Prüfe Berechtigungen und Anfragelimit."),
                    404: tr("Nicht gefunden. Prüfe Adresse, Pfad, Branch und Zugriffsrechte."),
                    409: tr("Konflikt. Prüfe den Zielordner oder den Stand des Repositorys."),
                    412: tr("Das Ziel hat sich geändert. Bitte erneut prüfen."),
                    422: tr("Änderung abgelehnt. Prüfe Branch, Schreibrechte und Dateinamen."),
                    429: tr("Zu viele Anfragen. Bitte später erneut versuchen."),
                    507: tr("Nicht genügend Speicherplatz auf dem Server."),
                }.get(status, tr("Weiterleitung abgelehnt. Bitte die endgültige HTTPS-Adresse verwenden.")
                      if 300 <= status < 400 else tr("Anfrage fehlgeschlagen."))
                raise Problem(f"HTTP {status} · {reason}")
            if download:
                dest, progress = download
                while chunk := response.read(131072):
                    dest.write(chunk)
                    progress(chunk)
                return
            body = response.read(32 * 1024 * 1024 + 1)
            if len(body) > 32 * 1024 * 1024:
                raise Problem(tr("Die Serverantwort ist zu groß."))
            return body
        finally:
            conn.close()

    def close(self):
        self.headers.clear()


DAV_QUERY = (b'<d:propfind xmlns:d="DAV:"><d:prop><d:resourcetype/><d:getcontentlength/>'
             b'<d:getlastmodified/><d:getetag/></d:prop></d:propfind>')


class Nextcloud(HTTPS):
    def __init__(self, p):
        address = p["host"].strip()
        url = urlsplit(address if "://" in address else "https://" + address)
        if (url.scheme != "https" or not url.hostname or url.username is not None or
                url.query or url.fragment or "\\" in address or ":" in p["user"]):
            raise Problem(tr("Bitte eine HTTPS-Adresse ohne Zugangsdaten und ohne Freigabelink eingeben."))
        host = url.hostname.encode("idna").decode()
        if ":" in host:
            host = "[" + host + "]"
        self.authority = host + (f":{url.port}" if url.port else "")
        root = absolute(unquote(url.path or "/")).rstrip("/")
        if "/remote.php/" not in root:
            root += "/remote.php/dav/files/" + clean(p["user"])
        elif not (root.endswith("/remote.php/webdav") or
                  re.fullmatch(r".*/remote\.php/dav/files/[^/]+", root)):
            raise Problem(tr("Bitte die WebDAV-Adresse des Kontos eintragen. Unterordner gehören in den Startordner."))
        self.root = quote(root, safe="/")
        self.endpoint = "https://" + self.authority + self.root
        auth = base64.b64encode((p["user"] + ":" + p["password"]).encode()).decode()
        self.headers = {"Authorization": "Basic " + auth}

    def route(self, name):
        return self.root + quote(absolute(name), safe="/")

    def listing(self, folder):
        route = self.route(folder).rstrip("/") + "/"
        raw = self.request("PROPFIND", route, data=DAV_QUERY,
                           headers={"Depth": "1", "Content-Type": "application/xml; charset=utf-8"})
        if b"<!" in raw or b"\0" in raw:
            raise Problem(tr("Unerwartetes WebDAV-Format."))
        try:
            root = ET.fromstring(raw.decode("utf-8-sig"))
        except (UnicodeError, ET.ParseError):
            raise Problem(tr("Keine WebDAV-Antwort. Prüfe die Nextcloud-Adresse.")) from None
        if root.tag != "{DAV:}multistatus":
            raise Problem(tr("Keine WebDAV-Ordnerliste erhalten."))
        base = unquote(route).rstrip("/")
        result = []
        found = False
        for row in root.findall("{DAV:}response"):
            href = urlsplit(row.findtext("{DAV:}href", ""))
            name = unquote(href.path, errors="strict").rstrip("/")
            if name != base and path.dirname(name) != base:
                raise Problem(tr("Die WebDAV-Adresse passt nicht zum angefragten Ordner."))
            props = next((s.find("{DAV:}prop") for s in row.findall("{DAV:}propstat")
                          if " 200 " in s.findtext("{DAV:}status", "") + " "), None)
            if props is None:
                raise Problem(tr("Der WebDAV-Ordner konnte nicht vollständig gelesen werden."))
            directory = props.find("{DAV:}resourcetype/{DAV:}collection") is not None
            if name == base:
                found = directory
                continue
            stamp = props.findtext("{DAV:}getlastmodified")
            result.append(Entry(clean(path.basename(name)), directory,
                                int(props.findtext("{DAV:}getcontentlength") or 0),
                                parsedate_to_datetime(stamp).timestamp() if stamp else 0,
                                props.findtext("{DAV:}getetag") or ""))
        if not found:
            raise Problem(tr("Startordner nicht gefunden. Prüfe die WebDAV-Adresse."))
        return result

    def mkdir(self, p):
        self.request("MKCOL", self.route(p))

    def remove(self, p, folder):
        if folder:
            raise Problem(tr("Bitte lösche Ordner direkt in Nextcloud. WebDAV könnte den gesamten Inhalt löschen."))
        self.request("DELETE", self.route(p))

    def touch(self, p):
        self.request("PUT", self.route(p), data=b"", headers={"If-None-Match": "*"})

    def rename(self, old, new):
        self.commit(old, new, False)

    def commit(self, tmp, dst, replace):
        self.request("MOVE", self.route(tmp), headers={
            "Destination": "https://" + self.authority + self.route(dst),
            "Overwrite": "T" if replace else "F"})

    def get(self, p, dest, progress):
        self.request("GET", self.route(p), download=(dest, progress))

    def put(self, source, tmp, progress):
        def contents():
            while chunk := source.read(131072):
                progress(chunk)
                yield chunk
        self.request("PUT", self.route(tmp), data=contents(),
                     headers={"Content-Length": str(os.fstat(source.fileno()).st_size),
                              "Content-Type": "application/octet-stream", "If-None-Match": "*"})


class GitHub(HTTPS):
    """Pin reads to one commit. Publish all approved files with one ref update."""
    authority = "api.github.com"
    limit = 100 * 1024 * 1024

    def __init__(self, p):
        repo = p["user"].strip().removeprefix("https://github.com/").rstrip("/").removesuffix(".git")
        if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repo) or repo.split("/")[1] in (".", ".."):
            raise Problem(tr("Repository als Besitzer/Projekt oder als GitHub-Adresse eingeben."))
        self.repo = repo
        self.root = "/repos/" + repo
        self.branch = p.get("branch", "").strip()
        if self.branch and (any(v in self.branch for v in ("..", "//", "@{", "\\")) or
                            self.branch.startswith("/") or self.branch.endswith("/") or
                            any(v.startswith(".") for v in self.branch.split("/"))):
            raise Problem(tr("Ungültiger Branch-Name."))
        self.headers = {"Accept": "application/vnd.github+json"}
        if p["password"]:
            self.headers["Authorization"] = "Bearer " + p["password"]
        self.head = None

    @property
    def endpoint(self):
        return f"GitHub · {self.repo} · {self.branch}"

    def api(self, route, payload=None, method=None):
        data = json.dumps(payload).encode() if payload is not None else None
        return json.loads(self.request(method or ("POST" if data else "GET"), self.root + route,
                                       data=data, headers={"Content-Type": "application/json"}))

    def current(self):
        if not self.branch:
            self.branch = self.api("")["default_branch"]
        return self.api("/git/ref/heads/" + quote(self.branch, safe="/"))["object"]["sha"]

    def snapshot(self):
        head = self.current()
        tree = self.api("/git/commits/" + head)["tree"]["sha"]
        self.head, self.tree, self.cache = head, tree, {}

    def children(self, folder):
        folder = absolute(folder)
        if folder not in self.cache:
            sha = self.tree
            if folder != "/":
                parent, name = path.split(folder)
                item = self.children(parent).get(name)
                if not item or item["type"] != "tree":
                    raise Problem(tr("GitHub-Ordner nicht gefunden."))
                sha = item["sha"]
            data = self.api("/git/trees/" + sha)
            if data.get("truncated"):
                raise Problem(tr("GitHub hat die Ordnerliste gekürzt. Übertragung abgebrochen."))
            self.cache[folder] = {clean(v["path"]): v for v in data["tree"]}
        return self.cache[folder]

    def listing(self, folder):
        if not self.head:
            self.snapshot()
        return [Entry(name, item["type"] == "tree", item.get("size", 0), 0, item["sha"])
                for name, item in self.children(folder).items()
                if item["mode"] in ("040000", "100644", "100755") and name.casefold() != ".git"]

    def get(self, p, dest, progress):
        item = self.children(path.dirname(p))[path.basename(p)]
        self.request("GET", self.root + "/git/blobs/" + item["sha"],
                     headers={"Accept": "application/vnd.github.raw+json"}, download=(dest, progress))

    def upload(self, actions, stop, update):
        if self.current() != self.head:
            raise Problem(tr("Der Branch hat sich geändert. Bitte den Auftrag erneut prüfen."))
        changes = []
        done = 0
        for action in actions:
            check(stop)
            if os.path.realpath(action.src) != action.src:
                raise Problem(tr("Quelle geändert. Bitte erneut bestätigen."))
            with open(action.src, "rb") as stream:
                data = stream.read(self.limit + 1)
            if len(data) != action.item.size or hashlib.sha256(data).digest() != action.digest:
                raise Problem(tr("Datei geändert. Bitte erneut bestätigen."))
            check(stop)
            blob = self.api("/git/blobs", {"content": base64.b64encode(data).decode(), "encoding": "base64"})
            old = self.cache.get(path.dirname(action.dst), {}).get(action.item.name)
            changes.append({"path": action.dst.lstrip("/"), "type": "blob",
                            "mode": old["mode"] if old else "100644", "sha": blob["sha"]})
            done += len(data)
            update(action.item.name, done)
        check(stop)
        tree = self.api("/git/trees", {"base_tree": self.tree, "tree": changes})["sha"]
        if tree == self.tree:
            return
        check(stop)
        commit = self.api("/git/commits", {"message": "Transfer: " + str(len(changes)) + tr(" Datei(en)"),
                                            "tree": tree, "parents": [self.head]})
        check(stop)
        if self.current() != self.head:
            raise Problem(tr("Der Branch hat sich geändert. Bitte den Auftrag erneut prüfen."))
        self.api("/git/refs/heads/" + quote(self.branch, safe="/"),
                 {"sha": commit["sha"], "force": False}, "PATCH")
        self.head = None

"""Profile storage, network adapters and reviewed transfer plans."""
from transfer_language import tr
import base64
import datetime
import ftplib
import hashlib
import hmac
import inspect
import json
import os
import posixpath as path
import ssl
import stat
import uuid
from dataclasses import dataclass

import gi
import paramiko

gi.require_version("Secret", "1")
from gi.repository import Secret

SCHEMA = Secret.Schema.new("org.ascyro.Transfer.Profile", Secret.SchemaFlags.NONE,
                           {"id": Secret.SchemaAttributeType.STRING})


class Problem(Exception):
    pass


class UnknownKey(Problem):
    pass


def profiles():
    service = Secret.Service.get_sync(Secret.ServiceFlags.OPEN_SESSION, None)
    items = service.search_sync(SCHEMA, {}, Secret.SearchFlags.ALL, None)
    return {i.get_label(): i.get_attributes()["id"] for i in items}


def save(profile):
    uid = profile["id"]
    if profiles().get(profile["name"], uid) != uid:
        raise Problem(tr("Dieser Verbindungsname ist bereits vergeben."))
    if not Secret.password_store_sync(SCHEMA, {"id": uid}, Secret.COLLECTION_DEFAULT,
                                      profile["name"], json.dumps(profile), None):
        raise Problem(tr("Speichern im Schlüsselbund fehlgeschlagen."))


def load(uid):
    raw = Secret.password_lookup_sync(SCHEMA, {"id": uid}, None)
    if not raw:
        raise Problem(tr("Bitte den Schlüsselbund entsperren."))
    return json.loads(raw)


def forget(uid):
    if not Secret.password_clear_sync(SCHEMA, {"id": uid}, None):
        raise Problem(tr("Profil konnte nicht entfernt werden."))


def clean(name):
    if not name or name in (".", "..") or "/" in name or any(ord(c) < 32 for c in name):
        raise Problem(tr("Unzulässiger Dateiname."))
    return name


def absolute(p):
    if not p.startswith("/") or ".." in p.split("/") or any(ord(c) < 32 for c in p):
        raise Problem(tr("Bitte einen absoluten Pfad ohne „..“ angeben."))
    return "/" + path.normpath(p).lstrip("/")


@dataclass(frozen=True)
class Entry:
    name: str
    folder: bool
    size: int = 0
    modified: float = 0
    revision: str = ""


def entry(name, info):
    if stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode):
        return Entry(clean(name), stat.S_ISDIR(info.st_mode), info.st_size, info.st_mtime or 0)


class Local:
    def listing(self, folder):
        with os.scandir(folder) as files:
            for f in files:
                try:
                    e = entry(f.name, f.stat(follow_symlinks=False))
                    if e:
                        yield e
                except FileNotFoundError:
                    continue

    mkdir = staticmethod(os.mkdir)
    rename = staticmethod(os.rename)

    def remove(self, p, folder):
        (os.rmdir if folder else os.unlink)(p)

    def touch(self, p):
        open(p, "xb").close()


class Pinned(paramiko.MissingHostKeyPolicy):
    def __init__(self, expected):
        self.expected = expected

    def missing_host_key(self, client, hostname, key):
        digest = hashlib.sha256(key.asbytes()).digest()
        fingerprint = "SHA256:" + base64.b64encode(digest).decode().rstrip("=")
        if not self.expected:
            raise UnknownKey(fingerprint)
        if not hmac.compare_digest(self.expected, fingerprint):
            raise Problem(tr("SSH-Schlüssel hat sich geändert. Verbindung blockiert."))


class SFTP:
    def __init__(self, p):
        self.client = paramiko.SSHClient()
        self.client.set_missing_host_key_policy(Pinned(p.get("key")))
        try:
            # Paramiko 2.12 does not accept the optional channel_timeout argument.
            options = {"channel_timeout": 15} if "channel_timeout" in inspect.signature(self.client.connect).parameters else {}
            self.client.connect(p["host"], p["port"], p["user"], p["password"],
                                allow_agent=False, look_for_keys=False, timeout=12,
                                banner_timeout=12, auth_timeout=15, **options)
            self.s = self.client.open_sftp()
            self.s.get_channel().settimeout(25)
        except Exception:
            self.close()
            raise

    def close(self):
        self.client.close()

    def listing(self, folder):
        if not stat.S_ISDIR(self.s.lstat(folder).st_mode):
            raise Problem(tr("Ungültiger Serverordner."))
        for info in self.s.listdir_attr(folder):
            e = entry(info.filename, info)
            if e:
                yield e

    def mkdir(self, p):
        self.s.mkdir(p)

    def remove(self, p, folder):
        (self.s.rmdir if folder else self.s.remove)(p)

    def rename(self, old, new):
        self.s.rename(old, new)

    def touch(self, p):
        self.s.open(p, "wx").close()

    def put(self, source, tmp, progress):
        with self.s.open(tmp, "wx") as dest:
            while data := source.read(131072):
                dest.write(data)
                progress(data)

    def get(self, p, dest, progress):
        with self.s.open(p, "rb") as source:
            while data := source.read(131072):
                dest.write(data)
                progress(data)

    def commit(self, tmp, dst, replace):
        (self.s.posix_rename if replace else self.s.rename)(tmp, dst)


class SecureFTP(ftplib.FTP_TLS):
    def ntransfercmd(self, cmd, rest=None):
        # Reuse the control session for servers enforcing TLS session binding.
        conn, size = ftplib.FTP.ntransfercmd(self, cmd, rest)
        with conn:
            return self.context.wrap_socket(conn, server_hostname=self.host,
                                            session=self.sock.session), size


class FTPS:
    def __init__(self, p):
        self.f = SecureFTP(context=ssl.create_default_context(), timeout=20)
        try:
            self.f.connect(p["host"], p["port"])
            self.f.auth()
            self.f.login(p["user"], p["password"])
            self.f.prot_p()
        except Exception:
            self.close()
            raise

    def close(self):
        self.f.close()

    def listing(self, folder):
        for name, facts in self.f.mlsd(folder):
            kind = facts.get("type", "").lower()
            if kind not in ("dir", "file"):
                continue
            stamp = facts.get("modify", "")[:14]
            when = datetime.datetime.strptime(stamp, "%Y%m%d%H%M%S").replace(
                tzinfo=datetime.timezone.utc).timestamp() if stamp else 0
            yield Entry(clean(name), kind == "dir", int(facts.get("size", 0)), when)

    def mkdir(self, p):
        self.f.mkd(p)

    def remove(self, p, folder):
        (self.f.rmd if folder else self.f.delete)(p)

    def rename(self, old, new):
        self.f.rename(old, new)

    def touch(self, p):
        import io
        self.put(io.BytesIO(), p, lambda _: None)

    def put(self, source, tmp, progress):
        self.f.storbinary("STOR " + tmp, source, 131072, progress)

    def get(self, p, dest, progress):
        def write(data):
            dest.write(data)
            progress(data)
        self.f.retrbinary("RETR " + p, write, 131072)

    def commit(self, tmp, dst, replace):
        self.rename(tmp, dst)


def smb_root(host, share):
    from urllib.parse import quote
    import ipaddress
    import re
    if ":" in host:
        try:
            host = f"[{ipaddress.IPv6Address(host.removeprefix('[').removesuffix(']'))}]"
        except ValueError:
            raise Problem(tr("Bitte nur die NAS-Adresse ohne Protokoll und Pfad eingeben.")) from None
    elif not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*", host):
        raise Problem(tr("Bitte nur den NAS-Namen oder die IP-Adresse eingeben."))
    if not share or share != share.strip() or "\\" in share or ":" in share:
        raise Problem(tr("Bitte den Freigabenamen ohne Pfad eingeben."))
    return "smb://" + host + "/" + quote(clean(share), safe="")


class SMB:
    """One libsmbclient context per profile. Paths are relative to the share root."""

    def __init__(self, p):
        try:
            import smbc
        except ImportError:
            raise Problem(tr("Für NAS-Verbindungen bitte python3-smbc (PySMBC) installieren.")) from None
        self.root = smb_root(p["host"], p["share"])
        domain, _, user = p["user"].rpartition("\\")
        if not user:
            raise Problem(tr("Bitte einen Benutzernamen für die Freigabe angeben."))

        def auth(server, share, workgroup, *_):
            if server.strip("[]").casefold() != p["host"].strip("[]").casefold():
                return "", "", ""
            return domain or workgroup, user, p["password"]

        self.ctx = smbc.Context(auth_fn=auth)
        self.ctx.optionNoAutoAnonymousLogin = True
        self.ctx.optionUseKerberos = False
        self.ctx.port = p["port"]
        self.ctx.timeout = 20000
        self.smbc = smbc

    def close(self):
        self.ctx = None

    def url(self, filename):
        from urllib.parse import quote
        if "\\" in filename or ":" in filename:
            raise Problem(tr("Backslash und Doppelpunkt sind im NAS-Pfad nicht zulässig."))
        return self.root + quote(absolute(filename), safe="/")

    def listing(self, folder):
        entries = self.ctx.opendir(self.url(folder)).getdents()
        for item in entries:
            if item.name in (".", "..") or item.smbc_type not in (self.smbc.FILE, self.smbc.DIR):
                continue
            name = clean(item.name)
            info = self.ctx.stat(self.url(path.join(folder, name)))
            yield Entry(name, item.smbc_type == self.smbc.DIR, info[stat.ST_SIZE], info[stat.ST_MTIME])

    def mkdir(self, p):
        self.ctx.mkdir(self.url(p))

    def remove(self, p, folder):
        (self.ctx.rmdir if folder else self.ctx.unlink)(self.url(p))

    def rename(self, old, new):
        self.commit(old, new, False)

    def commit(self, tmp, dst, replace):
        url = self.url(dst)
        if not replace:
            try:
                self.ctx.stat(url)
            except self.smbc.NoEntryError:
                pass
            else:
                raise Problem(tr("Der NAS-Zielname ist bereits belegt. Bitte die Schreibweise prüfen."))
        self.ctx.rename(self.url(tmp), url)

    def touch(self, p):
        self.ctx.open(self.url(p), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600).close()

    def put(self, source, tmp, progress):
        f = self.ctx.open(self.url(tmp), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        try:
            while data := source.read(131072):
                if f.write(data) != len(data):
                    raise Problem(tr("Das NAS hat nicht alle Daten angenommen."))
                progress(data)
        finally:
            f.close()

    def get(self, p, dest, progress):
        f = self.ctx.open(self.url(p), os.O_RDONLY)
        try:
            while data := f.read(131072):
                dest.write(data)
                progress(data)
        finally:
            f.close()


def connect(p):
    if p["protocol"] in ("GitHub", "Nextcloud"):
        from cloud import GitHub, Nextcloud
        return (GitHub if p["protocol"] == "GitHub" else Nextcloud)(p)
    return {"SFTP": SFTP, "FTPS": FTPS, "SMB": SMB}[p["protocol"]](p)


def check(stop):
    if stop.is_set():
        raise Problem(tr("Übertragung abgebrochen."))


def digest_file(stream, stop):
    sha = hashlib.sha256()
    while data := stream.read(262144):
        check(stop)
        sha.update(data)
    stream.seek(0)
    return sha.digest()


@dataclass(frozen=True)
class Action:
    src: str
    dst: str
    item: Entry
    previous: Entry | None
    digest: bytes


def review(remote, upload, sources, target, stop):
    """Expand directories and capture content hashes before requesting approval."""
    from cloud import GitHub
    git = isinstance(remote, GitHub)
    if git:
        if upload and "Authorization" not in remote.headers:
            raise Problem(tr("Für GitHub-Uploads ist ein Token mit Schreibzugriff erforderlich."))
        remote.snapshot()
    local = Local()
    origin, dest = (local, remote) if upload else (remote, local)
    cache = {}
    actions = []
    seen = set()

    def listing(side, folder):
        key = (side, folder)
        if key not in cache:
            cache[key] = {e.name: e for e in side.listing(folder)}
        return cache[key]

    def visit(src, folder, item):
        check(stop)
        dst = path.join(folder, clean(item.name))
        if git and upload:
            if ".git" in (segment.casefold() for segment in dst.split("/")):
                return
            if not item.folder and item.size > remote.limit:
                raise Problem(tr("GitHub unterstützt hier Dateien bis 100 MiB."))
        if dst in seen:
            raise Problem(tr("Doppelter Zielname."))
        seen.add(dst)
        previous = listing(dest, folder).get(item.name)
        if git and upload and not previous and item.name in remote.cache.get(folder, {}):
            raise Problem(tr("Ein Link oder Submodul belegt den Zielnamen."))
        if previous and previous.folder != item.folder:
            raise Problem(tr("Datei und Ordner haben denselben Namen."))
        digest = b""
        if upload and not item.folder:
            with open(src, "rb") as f:
                digest = digest_file(f, stop)
        if not item.folder or not previous:
            actions.append(Action(src, dst, item, previous, digest))
        if item.folder:
            if not previous:
                cache[dest, dst] = {}
            for child in listing(origin, src).values():
                visit(path.join(src, child.name), dst, child)

    for src in sources:
        src = absolute(src)
        if upload and os.path.realpath(src) != src:
            raise Problem(tr("Symbolische Links sind als Quelle ausgeschlossen."))
        if upload:
            item = entry(path.basename(src), os.lstat(src))
        else:
            item = listing(origin, path.dirname(src)).get(path.basename(src))
        if not item:
            raise Problem(tr("Quelle nicht verfügbar."))
        visit(src, absolute(target), item)
    if git and upload:
        actions = [action for action in actions if not action.item.folder]
        if not actions:
            raise Problem(tr("GitHub kann keine leeren Ordner oder .git-Verzeichnisse übernehmen."))
    if not actions:
        raise Problem(tr("Keine Dateien oder neuen Ordner ausgewählt."))
    return actions


def execute(remote, upload, actions, stop, update):
    from cloud import GitHub
    if upload and isinstance(remote, GitHub):
        return remote.upload(actions, stop, update)
    local = Local()
    dest = remote if upload else local
    done = 0
    for action in actions:
        check(stop)
        src, dst, item = action.src, action.dst, action.item
        folder = path.dirname(dst)
        if not upload and (os.path.realpath(folder) != folder or os.path.islink(dst)):
            raise Problem(tr("Lokaler Zielordner wurde umgeleitet."))
        old = next((e for e in dest.listing(folder) if e.name == item.name), None)
        if old != action.previous:
            raise Problem(tr("Ziel geändert. Bitte erneut prüfen."))
        if item.folder:
            dest.mkdir(dst)
            continue
        tmp = path.join(folder, ".transfer-" + uuid.uuid4().hex)
        start = done
        sha = hashlib.sha256()

        def progress(data):
            nonlocal done
            check(stop)
            done += len(data)
            sha.update(data)
            update(item.name, done)

        created = False
        try:
            update(item.name, done)
            if upload:
                if os.path.realpath(src) != src:
                    raise Problem(tr("Quelle geändert."))
                with open(src, "rb") as stream:
                    if digest_file(stream, stop) != action.digest:
                        raise Problem(tr("Datei geändert. Bitte erneut bestätigen."))
                    created = True
                    remote.put(stream, tmp, progress)
                if sha.digest() != action.digest:
                    raise Problem(tr("Datei während des Lesens geändert."))
            else:
                with open(tmp, "xb") as stream:
                    created = True
                    remote.get(src, stream, progress)
            check(stop)
            if done - start != item.size:
                raise Problem(tr("Unvollständige Übertragung."))
            current = next((e for e in dest.listing(folder) if e.name == item.name), None)
            if current != old:
                raise Problem(tr("Ziel während der Übertragung geändert."))
            check(stop)
            if upload:
                remote.commit(tmp, dst, bool(old))
            elif old:
                os.replace(tmp, dst)
            else:
                os.link(tmp, dst)
                os.unlink(tmp)
        except Exception:
            try:
                if created:
                    dest.remove(tmp, False)
            except Exception:
                pass
            raise

"""One explicit project per server. No source or database inside a client-selected path."""

import hashlib
import json
import os
import sqlite3
import stat
from contextlib import contextmanager
from pathlib import Path, PurePosixPath

SKIP = frozenset(
    "library temp logs obj bin builds build dist node_modules packages-cache "
    "__pycache__ userSettings memorycaptures recordings venv".lower().split()
)
MAX_TEXT = 8 * 1024 * 1024


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(value):
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def fingerprint(value):
    return digest(encode(value).encode())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def excluded(name):
    return name.startswith(".") or name.lower() in SKIP


def linked(path):
    return path.is_symlink() or getattr(path, "is_junction", lambda: False)()


def hidden_or_link(info):
    blocked = stat.FILE_ATTRIBUTE_HIDDEN | stat.FILE_ATTRIBUTE_REPARSE_POINT
    return bool(getattr(info, "st_file_attributes", 0) & blocked)


def directory_identity(root):
    info = root.stat(follow_symlinks=False)
    require(stat.S_ISDIR(info.st_mode) and not linked(root), "Checkout was replaced")
    return (info.st_dev, info.st_ino, getattr(info, "st_birthtime_ns", None))


def normalize(value):
    require(isinstance(value, str) and 0 < len(value) <= 1024, "Expected relative project path")
    path = value.replace("\\", "/")
    parts = path.split("/")
    require(
        all(
            p
            and not excluded(p)
            and not p.endswith((" ", "."))
            and ":" not in p
            and "\x00" not in p
            for p in parts
        ),
        "Excluded or invalid path",
    )
    return PurePosixPath(path).as_posix()


class Workspace:
    def __init__(self, root, cache=None, includes=(), edits=False):
        source = Path(root)
        require(source.is_absolute(), "Specify an absolute project checkout")
        self.root = source.resolve(strict=True)
        require(
            self.root.is_dir() and self.root.parent != self.root and self.root != Path.home(),
            "Select a project, not a drive or home",
        )
        self.identity = directory_identity(self.root)
        self.includes = []
        for raw in includes:
            p = self.root
            for part in normalize(raw).split("/"):
                p = p / part
                require(not linked(p) and not hidden_or_link(p.lstat()), "Excluded scope")
            resolved = p.resolve(strict=True)
            require(resolved.is_relative_to(self.root), "Invalid scope")
            self.includes.append(resolved.relative_to(self.root).as_posix())
        self.includes = sorted(set(self.includes))
        self.edits = edits
        if not cache:
            cache = (
                Path(
                    os.environ.get("LOCALAPPDATA")
                    or os.environ.get("XDG_STATE_HOME")
                    or Path.home() / ".local/state"
                )
                / "gamedev-pipeline"
            )
        cache = Path(cache).resolve()
        require(not cache.is_relative_to(self.root), "Use private storage outside the checkout")
        self.key = fingerprint([os.path.normcase(str(self.root)), self.identity, self.includes])
        self.store = cache / self.key
        self.store.mkdir(parents=True, exist_ok=True, mode=0o700)
        require(
            not linked(self.store) and self.store.resolve().parent == cache,
            "Invalid state location",
        )
        self.last_scan = 0.0
        self.last_version = None
        self.gaps = []
        self._schema()

    def check_root(self):
        require(
            directory_identity(self.root) == self.identity,
            "Checkout identity changed. Restart the server",
        )

    def allows(self, rel):
        return not self.includes or any(
            rel == scope or rel.startswith(scope + "/") for scope in self.includes
        )

    def path(self, rel, *, evidence=False):
        self.check_root()
        rel = normalize(rel)
        require(self.allows(rel), "Outside configured scope")
        p = self.root
        for part in rel.split("/"):
            p = p / part
            require(
                not linked(p) and not hidden_or_link(p.lstat()), "Hidden or linked path refused"
            )
        require(
            p.is_file() and p.stat().st_nlink == 1 and p.resolve().is_relative_to(self.root),
            "Missing, linked or non-file input",
        )
        require(
            not any(
                (d / ".git").exists()
                for d in p.parents
                if d != self.root and d.is_relative_to(self.root)
            ),
            "Nested checkout refused",
        )
        if not evidence:
            from .languages import TEXT

            require(p.suffix.lower() in TEXT, "Not a supported text source")
        return p

    def read(self, rel):
        p = self.path(rel)
        require(p.stat().st_size <= MAX_TEXT, "Source too large for text inspection")
        data = p.read_bytes()
        require(b"\x00" not in data, "Binary content")
        data.decode("utf-8-sig")
        return data

    def hash_file(self, rel):
        p = self.path(rel, evidence=True)
        before = p.stat()
        h = hashlib.sha256()
        with p.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                h.update(chunk)
        after = self.path(rel, evidence=True).stat()
        require(
            (before.st_mtime_ns, before.st_size, before.st_ino)
            == (after.st_mtime_ns, after.st_size, after.st_ino),
            "Input changed during read",
        )
        return h.hexdigest()

    def walk(self):
        # Reuse FindFirstFile metadata on Windows. The OS omits hardlink counts
        # on DirEntry, so refresh checks them even for unchanged files.
        pending = [(self.root, "")]
        while pending:
            parent, prefix = pending.pop()
            with os.scandir(parent) as entries:
                for e in entries:
                    if excluded(e.name):
                        continue
                    rel = prefix + e.name
                    if not (
                        self.allows(rel) or any(x.startswith(rel + "/") for x in self.includes)
                    ):
                        continue
                    attributes = e.stat(follow_symlinks=False)
                    if e.is_symlink() or hidden_or_link(attributes):
                        self.gaps.append(rel)
                        continue
                    if e.is_dir(follow_symlinks=False):
                        if (Path(e.path) / ".git").exists():
                            self.gaps.append(rel)
                        else:
                            pending.append((Path(e.path), rel + "/"))
                    elif e.is_file(follow_symlinks=False) and self.allows(rel):
                        if not attributes.st_nlink:
                            attributes = os.stat(e.path, follow_symlinks=False)
                        if attributes.st_nlink != 1:
                            self.gaps.append(rel)
                            continue
                        yield rel, Path(e.path), attributes

    @contextmanager
    def connect(self, write=False):
        self.check_root()
        require(
            not linked(self.store) and self.store.resolve() == self.store, "State location changed"
        )
        db = sqlite3.connect(self.store / "pipeline.sqlite3", timeout=30, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
            self.check_root()
            db.commit()
        finally:
            db.close()

    def _schema(self):
        with self.connect(True) as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            require(version in (0, 1), "Unsupported store schema")
            if version:
                return
            for stmt in SCHEMA.split(";"):
                if stmt.strip():
                    db.execute(stmt)
            db.execute("PRAGMA user_version=1")


SCHEMA = """
CREATE TABLE files(path TEXT PRIMARY KEY,stamp TEXT,sha TEXT,kind TEXT,module TEXT,
    info TEXT,lines INTEGER,warning TEXT);
CREATE TABLE symbols(path TEXT REFERENCES files ON DELETE CASCADE,owner TEXT,name TEXT,
    kind TEXT,line INT,last INT,start INT,stop INT,signature TEXT);
CREATE INDEX names ON symbols(name COLLATE NOCASE);
CREATE INDEX by_path ON symbols(path);
CREATE TABLE edges(src TEXT,dst TEXT,kind TEXT,detail TEXT,line INT);
CREATE INDEX outgoing ON edges(src);
CREATE INDEX incoming ON edges(dst);
CREATE TABLE snapshot(id INTEGER PRIMARY KEY,version TEXT,gaps TEXT,checked REAL);
CREATE TABLE runs(id TEXT PRIMARY KEY,body TEXT);
CREATE TABLE requests(run TEXT,id TEXT,hash TEXT,result TEXT,PRIMARY KEY(run,id));
CREATE TABLE events(run TEXT,seq INT,task TEXT,body TEXT,acked INTEGER,PRIMARY KEY(run,seq))
"""

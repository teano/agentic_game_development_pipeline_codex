"""Project scope, evidence and durable ledger state for one checkout."""

import errno
import hashlib
import json
import os
import sqlite3
import stat
import tempfile
from contextlib import closing, contextmanager
from pathlib import Path, PurePosixPath

from . import storage

SKIP = frozenset(
    "library temp logs obj bin builds build dist node_modules packages-cache "
    "__pycache__ userSettings memorycaptures recordings venv".lower().split()
)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(value):
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def fingerprint(value):
    return digest(encode(value).encode())


class Rejected(ValueError):
    """An explicit validation failure, distinct from unexpected implementation errors."""


def require(ok, message):
    if not ok:
        raise Rejected(message)


def busy(error):
    return getattr(error, "sqlite_errorcode", 0) & 255 == sqlite3.SQLITE_BUSY


def _begin(db, write, timeout):
    # Split the lock budget across three attempts. Only retry before handing the
    # transaction to the caller. Never re-enter a transition or repeat COMMIT.
    for attempt in range(3):
        try:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            break
        except sqlite3.OperationalError as err:
            if attempt == 2 or not busy(err) or db.in_transaction:
                raise
    db.execute(f"PRAGMA busy_timeout={int(timeout * 1000)}")


def excluded(name):
    return name.startswith(".") or name.lower() in SKIP


def linked(path):
    return path.is_symlink() or getattr(path, "is_junction", lambda: False)()


def hidden_or_link(info):
    blocked = stat.FILE_ATTRIBUTE_HIDDEN | stat.FILE_ATTRIBUTE_REPARSE_POINT
    return bool(getattr(info, "st_file_attributes", 0) & blocked)


def directory_identity(root):
    info = root.stat(follow_symlinks=False)
    require(
        stat.S_ISDIR(info.st_mode)
        and not (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT),
        "Checkout was replaced",
    )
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
            and (
                os.name != "nt"
                or not any(c in p for c in '<>"/|?*')
                and all(ord(c) >= 32 for c in p)
            )
            and "\x00" not in p
            for p in parts
        ),
        "Excluded or invalid path",
    )
    return PurePosixPath(path).as_posix()


class Workspace:
    input_errors = (ValueError, OSError)
    lock_timeout = 30

    def __init__(
        self,
        root,
        cache=None,
        includes=(),
        *,
        migrate=False,
        legacy_dir=None,
        create=True,
        opening=None,
    ):
        require(migrate or legacy_dir is None, "A legacy directory requires an explicit import")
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
        self.local_store = cache is None
        if self.local_store:
            cache = self.root / storage.DIRECTORY
        else:
            cache = Path(cache)
            require(cache.is_absolute(), "Specify an absolute external cache")
            cache = cache.resolve()
            require(not cache.is_relative_to(self.root), "Use external --cache or omit it")
        self.key = fingerprint([os.path.normcase(str(self.root)), self.identity, self.includes])
        self.store = cache / self.key
        if not (create or migrate) and not (self.store / storage.DATABASE).is_file():
            # A rejected first open must leave import-legacy available. Existing
            # runs still handle lost replies before checking the plan on disk.
            require(opening is not None, "No ledger in this checkout and scope")
            from .workflow import validate_open

            validate_open(self, opening)
        if self.local_store:
            self.project_storage = storage.ProjectStorage(self.root)
        self.store.mkdir(parents=True, exist_ok=True, mode=0o700)
        require(
            not linked(self.store) and self.store.resolve().parent == cache,
            "Invalid state location",
        )
        self.store_identity = directory_identity(self.store)
        storage.check_database(self.store)
        if self.local_store:
            self.project_storage.check(self.store)
        if migrate:
            storage.import_legacy(self.store, SCHEMA, self.root, legacy_dir)
        elif not (self.store / storage.DATABASE).exists():
            require(create or opening is not None, "Missing database")
            self._create()

    def check_root(self):
        require(
            directory_identity(self.root) == self.identity,
            "Checkout identity changed",
        )

    def allows(self, rel):
        return not self.includes or any(
            rel == scope or rel.startswith(scope + "/") for scope in self.includes
        )

    def _checked_file(self, rel, *, exact):
        """One no-follow stat per component. Recheck after each content read."""
        self.check_root()
        rel = normalize(rel)
        require(self.allows(rel), "Outside configured scope")
        p = self.root
        parts = rel.split("/")
        for i, part in enumerate(parts):
            p = p / part
            try:
                info = p.lstat()
            except OSError as err:
                if err.errno == errno.ENAMETOOLONG or getattr(err, "winerror", None) in (123, 206):
                    raise Rejected("Invalid or overlong path component") from err
                raise
            # lstat rejects symlinks by type and Windows junctions by attribute.
            require(
                not hidden_or_link(info) and not stat.S_ISLNK(info.st_mode),
                "Hidden or linked path refused",
            )
            if i < len(parts) - 1:
                require(stat.S_ISDIR(info.st_mode), "Invalid ancestor")
                require(not (p / ".git").exists(), "Nested checkout refused")
        require(
            stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "Missing, linked or non-file input"
        )
        canonical = p.resolve(strict=True)
        require(canonical.is_relative_to(self.root), "Outside checkout")
        if exact:
            require(canonical.relative_to(self.root).as_posix() == rel, "Input path changed")
        return canonical, info

    def path(self, rel):
        return self._checked_file(rel, exact=False)[0]

    def read_digest(self, rel, *, receipt=False, limit=None):
        p, before = self._checked_file(rel, exact=True)
        h = hashlib.sha256()
        with p.open("rb") as stream:
            if receipt or limit is not None:
                # Check the object actually opened before returning any bytes.
                info = os.fstat(stream.fileno())
                require(os.path.samestat(info, before) and info.st_nlink == 1, "Input replaced")
                if receipt:
                    limit = 1048576
                message = "Machine receipt too large" if receipt else "Snapshot exceeds 32 MiB"
                require(info.st_size <= limit, message)
                raw = stream.read(info.st_size + 1)
                require(len(raw) == info.st_size, "Input changed during read")
                h.update(raw)
            else:
                raw = None
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    h.update(chunk)
        _, after = self._checked_file(rel, exact=True)
        require(
            (before.st_mtime_ns, before.st_size, before.st_ino, before.st_dev)
            == (after.st_mtime_ns, after.st_size, after.st_ino, after.st_dev),
            "Input changed during read",
        )
        return h.hexdigest(), raw

    def hash_file(self, rel):
        return self.read_digest(rel)[0]

    @contextmanager
    def connect(self, write=False, *, transition=False, before_commit=None):
        from .history import seal, verify

        self.check_root()
        require(
            directory_identity(self.store) == self.store_identity
            and self.store.resolve() == self.store,
            "State location changed",
        )
        if self.local_store:
            self.project_storage.check(self.store)
        storage.check_database(self.store)
        uri = (self.store / storage.DATABASE).as_uri() + "?mode=rw"
        db = sqlite3.connect(uri, uri=True, timeout=self.lock_timeout / 3, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            if not write:
                db.execute("PRAGMA query_only=ON")
            _begin(db, write, self.lock_timeout)
            version = verify(db)
            yield db
            if transition and db.total_changes:
                seal(db, version)
            elif write and db.total_changes:
                # A raw connection must not bless accidental changes to ledger rows.
                verify(db)
            self.check_root()
            if before_commit is not None:
                before_commit()
            db.commit()
        finally:
            db.close()

    def _create(self):
        """Publish a complete empty database. Never reinitialize an existing file."""
        from .history import seal

        if any(os.path.lexists(self.store / (storage.DATABASE + s)) for s in storage.SIDECARS):
            require(
                (self.store / storage.DATABASE).is_file(), "Missing database with SQLite sidecars"
            )
            return  # A concurrent initializer published first.
        with tempfile.NamedTemporaryFile(dir=self.store, delete=False) as tmp:
            path = Path(tmp.name)
        try:
            with closing(sqlite3.connect(path)) as db, db:
                db.executescript(SCHEMA)
                seal(db, 1)
            try:
                storage.publish(path, self.store / storage.DATABASE)
            except FileExistsError:
                pass  # Concurrent first open. Verify the winner inside connect().
        finally:
            path.unlink(missing_ok=True)


SCHEMA = """
CREATE TABLE runs(id TEXT PRIMARY KEY,body TEXT);
CREATE TABLE requests(run TEXT,id TEXT,hash TEXT,result TEXT,PRIMARY KEY(run,id));
CREATE TABLE events(run TEXT,seq INT,task TEXT,body TEXT,acked INTEGER,PRIMARY KEY(run,seq))
"""

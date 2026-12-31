"""Private project storage and offline import of the previous external profile."""

import os
import re
import sqlite3
import stat
import subprocess
import tempfile
from contextlib import closing
from pathlib import Path

DIRECTORY = ".gamedev-pipeline"
DATABASE = "ledger.sqlite3"
LEGACY_DATABASE = "pipeline.sqlite3"
SIDECARS = ("-journal", "-wal", "-shm")


def legacy_directory():
    return (
        Path(
            os.environ.get("LOCALAPPDATA")
            or os.environ.get("XDG_STATE_HOME")
            or Path.home() / ".local/state"
        )
        / "gamedev-pipeline"
    )


def check_entry(path, *, folder=False, optional=False):
    # Windows may expose a regular SQLite sidecar with zero links while it
    # disappears. Retry that observation only, never a link or a database file.
    for _ in range(3):
        try:
            info = path.lstat()
        except FileNotFoundError:
            if optional:
                return False
            raise
        if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            break
        if folder:
            if stat.S_ISDIR(info.st_mode):
                return True
            break
        if not stat.S_ISREG(info.st_mode):
            break
        if info.st_nlink == 1:
            return True
        if info.st_nlink != 0 or not optional or path.name not in {DATABASE + s for s in SIDECARS}:
            break
    raise ValueError(f"Refusing linked or invalid state path: {path.name}")


def check_database(folder):
    check_entry(folder, folder=True)
    for suffix in ("", *SIDECARS):
        check_entry(folder / (DATABASE + suffix), optional=True)


def publish(path, target):
    # Windows rename fails if the destination exists. Unix rename would replace it.
    if os.name == "nt":
        os.rename(path, target)
    else:
        os.link(path, target)
        os.unlink(path)


def check_unclaimed(folder):
    # Never silently hide pre-existing user files behind our ignore rule.
    for entry in folder.iterdir():
        if entry.name == ".gitignore" or re.fullmatch(r"\.ignore-[a-z0-9_]{8}", entry.name):
            continue
        if not re.fullmatch("[a-f0-9]{64}", entry.name):
            raise ValueError(f"Refusing to hide existing files in {DIRECTORY}")
        check_entry(entry, folder=True)
        for child in entry.iterdir():
            if child.name not in {DATABASE + s for s in ("", "-journal", "-wal", "-shm")}:
                raise ValueError(f"Unexpected data in {DIRECTORY}")


def check_ignore(folder):
    ignore = folder / ".gitignore"
    if not check_entry(ignore, optional=True):
        check_unclaimed(folder)
        # Publish only a complete rule, even when two processes initialize together.
        with tempfile.NamedTemporaryFile(dir=folder, prefix=".ignore-", delete=False) as tmp:
            tmp.write(b"*\n")
        try:
            publish(tmp.name, ignore)
        except FileExistsError:
            pass
        finally:
            Path(tmp.name).unlink(missing_ok=True)
    check_entry(ignore)
    if ignore.stat().st_size > 32 or ignore.read_bytes() not in (b"*", b"*\n", b"*\r\n"):
        raise ValueError("Unexpected .gamedev-pipeline/.gitignore, expected a single * rule")


def _git(root, *args):
    result = subprocess.run(
        ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", str(root), *args],
        stdin=subprocess.DEVNULL,  # Git must never inherit the server or CLI input pipe.
        capture_output=True,
        check=False,
        timeout=10,
    )
    if result.returncode:
        raise ValueError(
            "Cannot verify untracked .gamedev-pipeline directory. Use external --cache"
        )
    return result.stdout


def _stamp(path):
    try:
        info = path.stat()
    except FileNotFoundError:
        return None
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


class ProjectStorage:
    """Check tracked state again when Git replaces or updates its index."""

    def __init__(self, root):
        self.root = root
        self.folder = root / DIRECTORY
        self.marker = next(
            (p / ".git" for p in (root, *root.parents) if (p / ".git").exists()), root / ".git"
        )
        self.git_identity = _stamp(self.marker) if self.marker.is_file() else self.marker.is_dir()
        self.index = None
        self.checked = False
        if self.git_identity:
            if self.marker.is_dir() and not os.getenv("GIT_INDEX_FILE"):
                self.index = self.marker / "index"
            else:
                index = _git(root, "rev-parse", "--path-format=absolute", "--git-path", "index")
                self.index = Path(os.fsdecode(index.rstrip(b"\r\n")))
        self.check_git()
        self.folder.mkdir(exist_ok=True, mode=0o700)
        check_entry(self.folder, folder=True)
        check_ignore(self.folder)

    def check_git(self):
        marker = _stamp(self.marker) if self.marker.is_file() else self.marker.is_dir()
        if marker != self.git_identity:
            raise ValueError("Checkout Git metadata changed")
        if self.index is None:
            return
        stamp = _stamp(self.index)
        if self.checked and self.index_stamp == stamp:
            return
        relative = self.folder.relative_to(self.marker.parent).as_posix()
        if _git(self.marker.parent, "ls-files", "-z", "--", ":(top,literal,icase)" + relative):
            raise ValueError("Expected untracked .gamedev-pipeline directory. Use external --cache")
        if _stamp(self.index) != stamp:
            raise ValueError("Git index changed during verification. Retry after checkout")
        self.index_stamp = stamp
        self.checked = True

    def check(self, store):
        self.check_git()
        check_entry(self.folder, folder=True)
        check_ignore(self.folder)
        if os.path.lexists(store / ".gitignore"):
            raise ValueError("Nested state ignore refused")


def legacy_source(root, key, legacy_dir):
    old = legacy_directory() if legacy_dir is None else Path(legacy_dir)
    if not old.is_absolute() or ".." in old.parts:
        raise ValueError("Specify an absolute legacy storage directory without traversal")
    # Inspect before resolving, so a link in an intermediate component cannot
    # silently redirect a read. Always select the current checkout and scope.
    for folder in (*reversed(old.parents), old):
        check_entry(folder, folder=True)
    old = old.resolve(strict=True)
    if old.is_relative_to(root) and old != root / ".gamedev-mcp":
        raise ValueError("Use the previous external cache or the project's .gamedev-mcp")
    source = old / key
    check_entry(source, folder=True)
    source = source / LEGACY_DATABASE
    check_entry(source)
    if any(os.path.lexists(source.with_name(source.name + suffix)) for suffix in SIDECARS):
        raise ValueError("Close the legacy database cleanly before importing")
    return source


def import_legacy(store, schema, root, legacy_dir=None):
    """One explicit, offline upgrade. Never merge histories or replace existing state."""
    from .history import (
        VERSION,
        checksum,
        create_deliveries,
        fence,
        replay_history,
        schema_version,
        seal,
        tables,
        verify_checksum,
    )

    source = legacy_source(root, store.name, legacy_dir)
    target = store / DATABASE
    if any(os.path.lexists(store / (DATABASE + suffix)) for suffix in ("", *SIDECARS)):
        raise ValueError("Project database already exists. Import before first use")
    with tempfile.NamedTemporaryFile(dir=store, delete=False) as tmp:
        path = Path(tmp.name)
    try:
        # Immutable mode prevents SQLite from creating or changing any legacy sidecar.
        uri = source.as_uri() + "?mode=ro&immutable=1"
        with closing(sqlite3.connect(uri, uri=True)) as src, closing(sqlite3.connect(path)) as dst:
            # Copy the durable records from one read snapshot into a fresh, trusted
            # schema. Never import cached indexes, outdated tickets or SQL definitions.
            src.execute("BEGIN")
            version = schema_version(src)
            dst.executescript(schema)
            with dst:
                if version >= 4:
                    create_deliveries(dst)
                for table, columns, _ in tables(version):
                    definition = src.execute(
                        "SELECT type,rootpage FROM sqlite_master WHERE name=?", (table,)
                    ).fetchone()
                    if not definition or definition[0] != "table" or definition[1] <= 0:
                        raise ValueError(f"Expected a legacy table: {table}")
                    if src.execute(f"PRAGMA quick_check({table})").fetchall() != [("ok",)]:
                        raise ValueError(f"Failed legacy database check: {table}")
                    rows = src.execute(f"SELECT {columns} FROM {table}")
                    values = ",".join("?" for _ in rows.description)
                    dst.executemany(f"INSERT INTO {table} VALUES ({values})", rows)
                replay_history(dst, scope=store.name, version=version)
                if version >= 2:
                    verify_checksum(src, checksum(dst, version))
                if version == VERSION:
                    fence(dst)
                seal(dst, 1)
        publish(path, target)
    finally:
        path.unlink(missing_ok=True)

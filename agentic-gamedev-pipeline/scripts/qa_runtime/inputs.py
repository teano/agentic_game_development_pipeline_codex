"""Read only explicitly approved local data for one assignment."""

import json
import os
import stat
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from ledger import assignment
from ledger.history import manifest as validate_files, sha
from ledger.workflow import unique_fields
from ledger.workspace import Workspace, digest, directory_identity, hidden_or_link, normalize, require

MIB = 1024 * 1024


def _check_name(name):
    # JSON escapes can produce lone surrogates. Jobs and diagnostics use UTF-8.
    try:
        name.encode("utf-8")
    except UnicodeEncodeError as err:
        raise ValueError("Invalid Unicode in external input name") from err


def _read(path, expected, limit):
    info = path.lstat()
    require(
        stat.S_ISREG(info.st_mode) and not hidden_or_link(info) and info.st_nlink == 1,
        "External input must be an unlinked regular file",
    )
    canonical = path.resolve(strict=True)
    require(canonical == path and canonical.name == path.name, "External input path changed")
    with path.open("rb") as stream:
        require(os.path.samestat(info, os.fstat(stream.fileno())), "External input replaced")
        raw = stream.read(limit + 1)
    require(len(raw) <= limit and digest(raw) == expected, "Wrong or oversized external input")
    return raw


class Revoked(ValueError):
    """Abort the whole dispatch. A withdrawn grant is not a suite failure."""


class InputError(ValueError):
    """Block only the affected suite."""


@dataclass(frozen=True)
class Manifest:
    path: Path
    identity: tuple
    expected: str
    suites: dict

    def verify(self):
        try:
            require(directory_identity(self.path.parent) == self.identity, "External directory changed")
            _read(self.path, self.expected, MIB)
        except (ValueError, OSError) as err:
            raise Revoked(f"External authorization changed: {err}") from err


@dataclass(frozen=True)
class Attempt:
    ws: Workspace
    work: dict
    ticket: str
    manifest: Manifest | None

    @contextmanager
    def hold(self, action):
        try:
            with assignment.hold_current(self.ws, self.work, self.ticket, action):
                if self.manifest:
                    self.manifest.verify()
                yield
        except InputError:
            raise
        except (ValueError, OSError) as err:
            raise Revoked(str(err)) from err


def authorize(ws, work, adapter_sha, manifest, expected):
    """The approved manifest and its named inputs share one explicit directory."""
    if manifest is None and expected is None:
        return None
    require(manifest is not None and expected is not None, "Supply both external arguments")
    sha(expected)
    path = Path(manifest)
    _check_name(str(path))
    root = path.parent
    require(
        path.is_absolute()
        and not path.drive.startswith("\\\\")
        and normalize(path.name) == path.name
        and root != root.parent
        and not root.is_relative_to(ws.root)
        and not root.is_relative_to(ws.store)
        and root.resolve(strict=True) == root,
        "Specify a dedicated external directory outside the checkout and ledger",
    )
    identity = directory_identity(root)
    try:
        with assignment.hold_current(ws, work, None, "stage"):
            data = json.loads(_read(path, expected, MIB), object_pairs_hook=unique_fields)
    except RecursionError as err:
        raise ValueError("Invalid external manifest") from err
    require(
        isinstance(data, dict)
        and set(data) == {"assignment", "adapter_sha256", "suites"}
        and data["assignment"] == work["assignment"]
        and data["adapter_sha256"] == adapter_sha
        and isinstance(data["suites"], dict)
        and data["suites"].keys() == work["suites"].keys(),
        "Wrong external authorization for this assignment, adapter or suite set",
    )
    names = {name.casefold(): None for name in (*work["files"], path.name)}
    for files in data["suites"].values():
        for name, value in validate_files(files).items():
            _check_name(name)
            require(
                "/" not in name
                and names.setdefault(name.casefold(), (name, value)) == (name, value),
                "Conflicting or invalid external file name",
            )
    require(any(data["suites"].values()), "Empty external authorization")
    return Manifest(path, identity, expected, data["suites"])


def stage(attempt, check, directory):
    """Capture only this suite's inputs. The worker verifies the staged bytes again."""
    files = attempt.manifest.suites[check]
    budget = 32 * MIB
    for name, expected in files.items():
        with attempt.hold("stage"):
            try:
                raw = _read(attempt.manifest.path.parent / name, expected, budget)
            except (ValueError, OSError) as err:
                raise InputError(f"Unverified external input {name}: {err}") from err
        budget -= len(raw)
        (directory / expected).write_bytes(raw)
    return files

"""Apply ready, independent task decisions in one verified transaction."""

import os
from contextlib import ExitStack, contextmanager
from copy import deepcopy

from . import workflow
from .current import Audit
from .manifest import inventory
from .workspace import Rejected, fingerprint, require

if os.name == "nt":
    import ctypes
    from ctypes import wintypes

    _kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    _open = _kernel.CreateFileW
    _open.argtypes = (
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.LPVOID,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE,
    )
    _open.restype = wintypes.HANDLE
    _close = _kernel.CloseHandle
    _close.argtypes = (wintypes.HANDLE,)
    _close.restype = wintypes.BOOL


@contextmanager
def _hold(path):
    if os.name == "nt":
        # GENERIC_READ, FILE_SHARE_READ only, OPEN_EXISTING. Deny writes and replacement.
        handle = _open(str(path), 0x80000000, 1, None, 3, 0x80, None)
        if handle == wintypes.HANDLE(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            yield
        finally:
            if not _close(handle):
                raise ctypes.WinError(ctypes.get_last_error())
    else:
        # POSIX writers must cooperate. Rehash as well, including for atomic renames.
        import fcntl

        with path.open("rb") as stream:
            fcntl.flock(stream, fcntl.LOCK_SH | fcntl.LOCK_NB)
            yield


class HeldInputs:
    """Hold only inputs actually consulted by this transition, including prerequisites."""

    input_errors = (
        Rejected,
        FileNotFoundError,
        NotADirectoryError,
        PermissionError,
        BlockingIOError,
    )

    def __init__(self, ws, stack):
        self.ws = ws
        self.stack = stack
        self.files = {}
        self.areas = []

    def __getattr__(self, key):
        return getattr(self.ws, key)

    def hash_file(self, rel):
        return self.read_digest(rel)[0]

    def read_digest(self, rel, *, receipt=False, **options):
        if rel not in self.files:
            self.stack.enter_context(_hold(self.ws.path(rel)))
        sha, raw = self.ws.read_digest(rel, receipt=receipt, **options)
        require(self.files.setdefault(rel, sha) == sha, f"Input changed during batch: {rel}")
        return sha, raw

    def watch_inventory(self, areas, files):
        self.areas.append((areas, files))

    def verify(self):
        for path, sha in self.files.items():
            require(self.ws.hash_file(path) == sha, f"Input changed before commit: {path}")
        for areas, files in self.areas:
            changed = files.symmetric_difference(inventory(self.ws, areas))
            if changed:
                raise Rejected(f"Area changed before commit: {min(changed)}")


def _ancestors(graph, name):
    require(name in graph, "Unknown task")
    result = set()
    for task in reversed(graph):
        if task == name or task in result:
            result.update(graph[task])
    return result


def _command(ws, entry):
    require(isinstance(entry, dict), "Expected a task command")
    require({"task", "rev", "generation"} <= entry.keys(), "Specify task, rev and generation")
    workflow.token(entry["task"])
    workflow.token(entry.get("role"))
    workflow.token(entry.get("action"))
    require(entry["action"] != "open", "Open a run separately")
    require(entry["action"] != "accept" or "basis" in entry, "Missing decision basis")
    return workflow.request_body(ws, entry)


def batch_update(ws, items):
    """Report each decision in caller order. Publish no replies until commit succeeds."""
    return {"items": _batch(ws, items, split=False)}


def dispatch_batch(ws, items):
    """Commit a compatible prefix. The dispatcher retains the remaining commands."""
    return _batch(ws, items, split=True)


def _batch(ws, items, split):
    require(isinstance(items, list) and 1 <= len(items) <= 12, "Expected 1 to 12 task commands")
    # A caller retaining the request must not be able to change nested reports or
    # decision hashes between fingerprinting and writing the event.
    commands = []
    for entry in items:
        row = {k: entry.get(k) if isinstance(entry, dict) else None for k in ("run", "request_id")}
        try:
            body = _command(ws, entry)
            commands.append((row, deepcopy(body)))
        except Rejected as err:
            row["error"] = str(err)
            commands.append((row, None))
        except RecursionError:
            row["error"] = "Task command is too deeply nested"
            commands.append((row, None))
    rows = []
    seen = {}
    graphs = {}
    pending = []
    checks = []

    def before_commit():
        for inputs in checks:
            inputs.verify()

    with ExitStack() as holds, ws.connect(True, transition=True, before_commit=before_commit) as db:
        for row, body in commands:
            rows.append(row)
            if body is None:
                continue
            db.execute("SAVEPOINT command")
            try:
                run, name = body["run"], body["task"]
                key = fingerprint(body)
                prior = workflow.lookup(db, run, body["request_id"], key)
                # Task dependencies are immutable after open. Reuse only the graph.
                # Every transition still reloads live state inside its savepoint.
                if run not in graphs:
                    state = workflow.load(db, run)
                    graphs[run] = {k: state["tasks"][k]["after"] for k in state["order"]}
                related = _ancestors(graphs[run], name)
                previous = seen.setdefault(run, {})
                if (
                    name in previous
                    or not previous.keys().isdisjoint(related)
                    or any(name in ancestors for ancestors in previous.values())
                ):
                    if split:
                        db.execute("RELEASE command")
                        rows.pop()
                        break
                    raise Rejected("Batch requires distinct independent tasks")
                if prior:
                    pending.append((row, run, name, prior))
                else:
                    with ExitStack() as locks:
                        inputs = HeldInputs(ws, locks)
                        row["result"] = workflow.write(inputs, db, key, **body)
                        holds.enter_context(locks.pop_all())
                        checks.append(inputs)
                previous[name] = related
            except HeldInputs.input_errors as err:
                db.execute("ROLLBACK TO command")
                row["error"] = str(err)
            db.execute("RELEASE command")

        # A replay describes the resulting run even when another item changed it later.
        audits = {}
        for row, run, name, prior in pending:
            if run not in audits:
                state = workflow.load(db, run)
                audits[run] = state, Audit(ws, state, workflow.summary, run=run)
            state, audit = audits[run]
            row["result"] = workflow.replay(state, name, prior, audit)
    return rows

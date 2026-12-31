"""Finite FIFO stream of explicit ledger decisions, with pipe backpressure."""

import json
import os
import sqlite3
import stat
from copy import copy

from . import authority, delivery
from .batch import dispatch_batch
from .workspace import busy, encode, fingerprint, require

MAX_LINE = delivery.MAX_LINE
LOCK_TIMEOUT = 3
SCOPE = "_GAMEDEV_WRITER_SCOPE"


def _unique(pairs):
    fields = dict(pairs)
    require(len(fields) == len(pairs), "Duplicate argument in JSON")
    return fields


def _decode(raw):
    require(raw is not None, "Dispatch line exceeds 1 MiB")
    entry = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    require(isinstance(entry, dict), "Expected a JSON object")
    require(len(encode(entry).encode()) <= MAX_LINE, "Dispatch line exceeds 1 MiB")
    return entry


def _drain(ws, pending, line, output):
    if not pending:
        return
    saved = None
    while pending:
        # The writer checks actual graph edges in the transaction. A related
        # command starts the next transaction, ahead of any later arrivals.
        try:
            if saved is None:
                saved = delivery._save(ws, pending, explicit=False)
            rows = dispatch_batch(ws, pending)
        except sqlite3.OperationalError as err:
            if not busy(err):
                raise
            # The connection has closed. Keep any committed prefix and the
            # exact saved references. Do not retry commands on a new snapshot.
            rows = [
                dict(
                    run=c.get("run"),
                    request_id=c.get("request_id"),
                    error="SQLITE_BUSY. Reconcile original command",
                    status="unknown",
                )
                for c in pending
            ]
        require(0 < len(rows) <= len(pending), "Invalid dispatch result count")
        for entry, row in zip(pending, rows):
            require(
                all(entry.get(k) == row[k] for k in ("run", "request_id"))
                and ("result" in row) != ("error" in row),
                "Mismatched dispatch result",
            )
        if saved is not None:
            delivery.attach(saved, rows)
            del saved[: len(rows)]
        for row in rows:
            print(encode(dict(row, line=line)), file=output, flush=True)
            line += 1
        del pending[: len(rows)]


def dispatch(ws, source, output):
    """Read binary UTF-8 NDJSON. Emit ordered replies only after successful commit."""
    ws = copy(ws)
    if isinstance(ws, authority.Guarded):
        ws.ws = copy(ws.ws)
        ws.ws.lock_timeout = LOCK_TIMEOUT
    else:
        ws.lock_timeout = LOCK_TIMEOUT
    if SCOPE in os.environ:
        # A redirector can outlive the process receiving the timeout signal.
        # Only the supervised child may start a transaction.
        require(
            os.environ[SCOPE] == fingerprint([os.getppid(), ws.key, ws.store_identity]),
            "Writer scope changed or unexpected launcher",
        )
    try:
        # A regular file is already complete. Its read boundaries need not
        # split a group. Pipes must drain on every read, even for one command.
        ready = stat.S_ISREG(os.fstat(source.fileno()).st_mode)
    except (AttributeError, OSError):
        ready = False
    tail = b""
    line = 0
    pending = []
    # One pipe read, without waiting to fill the buffer. No reader thread,
    # read-ahead queue, timer, or lock held while waiting for the next command.
    while block := source.read1(65536):
        parts = block.split(b"\n")
        for part in parts[:-1]:
            line += 1
            raw = tail + part if tail is not None and len(tail) + len(part) <= MAX_LINE else None
            tail = b""
            try:
                pending.append(_decode(raw))
            except (ValueError, RecursionError) as err:
                _drain(ws, pending, line - len(pending), output)
                print(encode(dict(line=line, error=str(err))), file=output, flush=True)
            if len(pending) == 12:
                _drain(ws, pending, line - len(pending) + 1, output)
        if not ready:
            _drain(ws, pending, line - len(pending) + 1, output)
        if tail is not None:
            tail += parts[-1]
            if len(tail) > MAX_LINE:
                tail = None  # Discard until LF. Never interpret a suffix as another command.
    if pending:
        _drain(ws, pending, line - len(pending) + 1, output)
    if tail != b"":
        print(encode(dict(line=line + 1, error="Missing final LF")), file=output, flush=True)
    return 0

"""Finite FIFO stream of explicit ledger decisions, with pipe backpressure."""

import json

from . import delivery
from .batch import dispatch_batch
from .workspace import encode, require

MAX_LINE = delivery.MAX_LINE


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
    saved = delivery._save(ws, pending, explicit=False)
    while pending:
        # The writer checks actual graph edges in the transaction. A related
        # command starts the next transaction, ahead of any later arrivals.
        rows = dispatch_batch(ws, pending)
        require(0 < len(rows) <= len(pending), "Invalid dispatch result count")
        for entry, row in zip(pending, rows):
            require(
                all(entry.get(k) == row[k] for k in ("run", "request_id"))
                and ("result" in row) != ("error" in row),
                "Mismatched dispatch result",
            )
        delivery.attach(saved, rows)
        del saved[:len(rows)]
        for row in rows:
            print(encode(dict(row, line=line)), file=output, flush=True)
            line += 1
        del pending[:len(rows)]


def dispatch(ws, source, output):
    """Read binary UTF-8 NDJSON. Emit ordered replies only after successful commit."""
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
        _drain(ws, pending, line - len(pending) + 1, output)
        if tail is not None:
            tail += parts[-1]
            if len(tail) > MAX_LINE:
                tail = None  # Discard until LF. Never interpret a suffix as another command.
    if tail != b"":
        print(encode(dict(line=line + 1, error="Missing final LF")), file=output, flush=True)
    return 0

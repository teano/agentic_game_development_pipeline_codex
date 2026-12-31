"""One finite dispatch process for commands already available to the transport."""

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from copy import copy
from pathlib import Path

from . import authority, batch, dispatch, workflow
from .current import needed
from .workspace import Workspace, encode, fingerprint, require


def _args(ws):
    from qa_runtime.launcher import worker_executable

    executable = worker_executable()
    if os.name == "nt":
        require(
            Path(executable) == Path(sys.base_prefix) / "python.exe",
            "write_ready requires a direct console interpreter or standard python.exe venv",
        )
    script = Path(__file__).resolve().parents[1] / "work_ledger.py"
    args = [executable, "-I", "-B", str(script), "--root", str(ws.root)]
    if not ws.local_store:
        args.extend(["--cache", str(ws.store.parent)])
    args.extend("--include=" + path for path in ws.includes)
    return [*args, "dispatch", "--params", "-"]


def _run(ws, source, timeout):
    # A finite stdin file also avoids blocking on Windows pipe writes before
    # communicate() can enforce its timeout. run() kills and waits on timeout.
    result = subprocess.run(
        _args(ws),
        stdin=source,
        capture_output=True,
        timeout=timeout,
        env={**os.environ, dispatch.SCOPE: fingerprint([os.getpid(), ws.key, ws.store_identity])},
    )
    if result.returncode:
        raise ValueError(result.stderr.decode("utf-8", "replace").strip() or "Writer stopped")
    return [
        json.loads(raw, object_pairs_hook=dispatch._unique) for raw in result.stdout.splitlines()
    ]


def _reconcile(ws, rows, commands):
    # One verified read snapshot across all runs. A historical receipt alone
    # never authorizes continuation or attests to an external effect.
    ws = copy(ws)
    ws.lock_timeout = dispatch.LOCK_TIMEOUT
    outcomes = {}
    states = {}
    try:
        with ws.connect() as db:
            for i, row in enumerate(rows):
                if row.get("status") != "unknown":
                    continue
                try:
                    body = batch._command(ws, commands[i])
                    run, name = body["run"], body["task"]
                    if run not in states:
                        states[run] = workflow.load(db, run)
                    state = states[run]
                    if not all(
                        authority.access(ws, run, task, state["tasks"].get(task))
                        for task in needed(state, [name])
                    ):
                        row["reconcile_error"] = "Data access denied"
                        continue
                except (ValueError, RecursionError):
                    continue
                prior = db.execute(
                    "SELECT hash,result FROM requests WHERE run=? AND id=?",
                    (body["run"], body["request_id"]),
                ).fetchone()
                if prior is None:
                    outcomes[i] = dict(status="missing")
                elif prior["hash"] != fingerprint(body):
                    outcomes[i] = dict(status="conflict")
                else:
                    outcomes[i] = dict(status="found", receipt=json.loads(prior["result"]))
    except (OSError, ValueError, sqlite3.Error, RecursionError, subprocess.TimeoutExpired) as err:
        for row in rows:
            if row.get("status") == "unknown":
                row["reconcile_error"] = str(err)
        return
    for i, outcome in outcomes.items():
        rows[i].update(outcome)


def write_ready(ws, items, timeout=120):
    """Keep immutable originals until all replies match or their IDs are reconciled."""
    require(
        type(ws) is Workspace,
        "write_ready requires a plain Workspace. Use dispatch in the trusted host for adapters",
    )
    require(isinstance(items, list) and 1 <= len(items) <= 48, "Expected 1 to 48 commands")
    require(type(timeout) is int and 1 <= timeout <= 600, "Expected 1 to 600 seconds")
    commands = []
    identities = []
    rejected = {}
    with tempfile.TemporaryFile() as source:
        for line, item in enumerate(items, 1):
            try:
                raw = encode(item).encode()
                require(len(raw) <= dispatch.MAX_LINE, "Dispatch line exceeds 1 MiB")
                cmd = dispatch._decode(raw)
            except (ValueError, RecursionError, TypeError) as err:
                row = dict(line=line, error=str(err))
                for field in ("run", "request_id"):
                    value = item.get(field) if isinstance(item, dict) else None
                    row[field] = value if isinstance(value, str) and len(value) <= 96 else None
                rejected[line] = row
                continue
            commands.append(cmd)
            identities.append(dict(line=line, run=cmd.get("run"), request_id=cmd.get("request_id")))
            source.write(raw + b"\n")
        source.seek(0)
        try:
            rows = _run(ws, source, timeout) if commands else []
            for n, (ref, row) in enumerate(zip(identities, rows, strict=True), 1):
                require(
                    isinstance(row, dict)
                    and row.get("line") == n
                    and all(k in row and row[k] == ref[k] for k in ("run", "request_id"))
                    and ("result" in row) != ("error" in row),
                    "Mismatched writer reply",
                )
                row["line"] = ref["line"]
        except (ValueError, RecursionError, subprocess.TimeoutExpired) as err:
            message = "Writer timed out" if isinstance(err, subprocess.TimeoutExpired) else str(err)
            rows = [dict(ref, error=message, status="unknown") for ref in identities]
    if any(row.get("status") == "unknown" for row in rows):
        _reconcile(ws, rows, commands)
    for line, row in rejected.items():
        rows.insert(line - 1, row)
    return {"items": rows}

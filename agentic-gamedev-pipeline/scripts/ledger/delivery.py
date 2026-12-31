"""Persist exact commands before handoff. Recovery never invokes outside effects."""

import secrets
from contextlib import ExitStack
from copy import deepcopy

from . import authority, batch, history, workflow
from .current import Audit, needed
from .inspection import reconcile_requests
from .workspace import Rejected, encode, fingerprint, require


MAX_LINE = 1024 * 1024


def _bounded(items):
    require(isinstance(items, list) and 1 <= len(items) <= 12, "Expected 1 to 12 items")


def _identity(cmd):
    return dict(
        run=workflow.token(cmd.get("run")), request_id=workflow.token(cmd.get("request_id"))
    )


def replay_delivery(run, request_id, sha, body):
    """Check persisted source without consulting today's checkout or evidence."""
    packet = history.record(body)
    require(
        set(packet) - {"permit"} == {"scope", "command", "binding", "explicit", "brief", "issue"},
        "Invalid delivery",
    )
    if "permit" in packet:
        history.sha(packet["permit"])
    require(type(packet["explicit"]) is bool, "Invalid source mode")
    if packet["brief"] is not None:
        history.sha(packet["brief"])
        require(packet["explicit"], "Missing decision source")
    history.sha(packet["issue"])
    history.sha(packet["scope"])
    history.sha(packet["binding"])
    command = packet["command"]
    batch._command(None, command)
    require(len(encode(command).encode()) <= MAX_LINE, "Delivery exceeds 1 MiB")
    require(
        (run, request_id) == (command["run"], command["request_id"])
        and body == encode(packet)
        and sha == fingerprint(packet),
        "Damaged delivery",
    )
    return packet


def _binding(ws, state, cmd):
    """Pin current assignment and file contents omitted from the original command."""
    task = state["tasks"].get(cmd["task"])
    require(task, "Unknown task")
    require(
        (task["rev"], task["generation"]) == (cmd["rev"], cmd["generation"]), "Obsolete delivery"
    )
    inputs = []
    if cmd["action"] == "submit":
        authority.check_paths(ws, cmd["run"], state, workflow.listed(cmd.get("files")))
        inputs.append(workflow.hashes(ws, cmd.get("files")))
    if cmd["action"] == "review":
        for report in workflow.listed(cmd.get("reports")):
            require(isinstance(report, dict), "Invalid report")
            if report.get("files"):
                authority.check_paths(ws, cmd["run"], state, workflow.listed(report["files"]))
                inputs.append(workflow.hashes(ws, report["files"]))
    branch = {name: state["tasks"][name] for name in needed(state, [cmd["task"]])}
    return fingerprint([state["approval"], state["plan"], branch, inputs])


def _versions(ws, db, run, key):
    if history.has_deliveries(db):
        query = "SELECT hash,body FROM deliveries WHERE run=? AND id=?"
        for sha, raw in db.execute(query, (run, key)):
            packet = replay_delivery(run, key, sha, raw)
            require(packet["scope"] == ws.key, "Different delivery checkout or scope")
            yield sha, packet


def verify_issued(ws, db, state, run, request_id, key):
    """Guard all writers, including single commands after explicit preparation."""
    for _, packet in _versions(ws, db, run, request_id):
        cmd = packet["command"]
        same = fingerprint(workflow.request_body(ws, cmd)) == key
        require(same or not packet["explicit"], "Conflicting saved request ID")
        if same:
            pin = authority.enforce(
                ws, run, cmd["task"], state["tasks"].get(cmd["task"]), cmd["action"], key
            )
            require(pin == packet.get("permit"), "Obsolete delivery authority")
        if same and packet["brief"] is not None:
            require(
                getattr(ws, "decision_basis", None) == packet["brief"],
                "Recheck the original decision brief via record_decisions",
            )
        if same and packet["binding"] != fingerprint(None):
            require(_binding(ws, state, cmd) == packet["binding"], "Changed delivery inputs")


def _check_pending(db, cmd, binding, brief):
    """The same write transaction serializes preparation by different processes."""
    if not history.has_deliveries(db):
        return
    pending = db.execute(
        "SELECT d.id,d.hash,d.body FROM deliveries d "
        "LEFT JOIN requests r ON d.run=r.run AND d.id=r.id "
        "WHERE d.run=? AND r.id IS NULL",
        (cmd["run"],),
    )
    for key, sha, raw in pending:
        packet = replay_delivery(cmd["run"], key, sha, raw)
        old = packet["command"]
        if (
            packet["explicit"]
            and old["task"] == cmd["task"]
            and old["action"] == cmd["action"]
            and packet["binding"] == binding
            and old.get("basis") == cmd.get("basis")
            and packet["brief"] == brief
        ):
            raise Rejected(f"Delivery already prepared. Reconcile request {key}")


def _store(ws, db, cmd, state, explicit, recorded, brief, pin):
    run, key = cmd["run"], cmd["request_id"]
    for sha, packet in _versions(ws, db, run, key):
        require(
            not explicit or packet["explicit"],
            "Original saved by transport. Use reconcile_delivery",
        )
        if encode(packet["command"]) == encode(cmd):
            require(pin == packet.get("permit"), "Obsolete delivery authority")
            if explicit:
                require(brief == packet["brief"], "Different decision brief")
            if explicit and not recorded:
                require(_binding(ws, state, cmd) == packet["binding"], "Changed delivery inputs")
            return sha
        require(not packet["explicit"], "Conflicting saved request ID")
    try:
        binding = _binding(ws, state, cmd)
    except (ValueError, OSError):
        if explicit:
            raise
        # A FIFO may contain a command for a future revision. Preserve it for
        # reconciliation, but never infer permission to resume it.
        binding = fingerprint(None)
    if explicit and not recorded:
        _check_pending(db, cmd, binding, brief)
    packet = dict(
        scope=ws.key,
        command=cmd,
        binding=binding,
        explicit=explicit,
        brief=brief,
        issue=secrets.token_hex(32),
    )
    if pin is not None:
        packet["permit"] = pin
    sha = fingerprint(packet)
    history.upgrade(db)
    db.execute("INSERT INTO deliveries VALUES (?,?,?,?)", (run, key, sha, encode(packet)))
    return sha


def _save(ws, items, *, explicit, brief=None):
    _bounded(items)
    rows = []
    states = {}
    with ExitStack() as locks:
        if explicit:
            ws = batch.HeldInputs(ws, locks.enter_context(ExitStack()))
            ws.decision_basis = brief
        db = locks.enter_context(
            ws.connect(True, transition=True, before_commit=ws.verify if explicit else None)
        )
        for i, original in enumerate(items):
            try:
                cmd = deepcopy(original)
                body = batch._command(ws, cmd)
                run, key = body["run"], body["request_id"]
                require(len(encode(cmd).encode()) <= MAX_LINE, "Delivery exceeds 1 MiB")
                prior = workflow.lookup(db, run, key, fingerprint(body))
                if run not in states:
                    states[run] = workflow.load(db, run)
                name = cmd["task"]
                if explicit:
                    ws.preparing = (run, name)
                pin = authority.enforce(
                    ws, run, name, states[run]["tasks"].get(name), cmd["action"], fingerprint(body)
                )
                if explicit and not prior:
                    # Check all transition rules without publishing an event,
                    # an acknowledgement, a receipt or a new assignment.
                    db.execute("SAVEPOINT validate_delivery")
                    workflow.write(ws, db, fingerprint(body), **body)
                    db.execute("ROLLBACK TO validate_delivery")
                    db.execute("RELEASE validate_delivery")
                sha = _store(ws, db, cmd, states[run], explicit, prior is not None, brief, pin)
                rows.append(dict(run=run, request_id=key, delivery=sha))
                if not explicit:
                    items[i] = cmd
            except (Rejected, RecursionError) as err:
                if explicit:
                    raise
                # Preserve the FIFO position, but give the writer no executable command.
                data = original if isinstance(original, dict) else {}
                items[i] = dict(run=data.get("run"), request_id=data.get("request_id"))
                rows.append(dict(items[i], error=str(err)))
    return rows


def prepare_delivery(ws, items):
    """Public command preparation. Only record_decisions can bind an owner brief."""
    return _prepare(ws, items)


def _prepare(ws, items, *, brief=None):
    """Save a group atomically, before giving commands to any sender."""
    _bounded(items)
    require(all(isinstance(cmd, dict) for cmd in items), "Expected task commands")
    if brief is not None:
        history.sha(brief)
        require(all(cmd.get("action") == "accept" for cmd in items), "Unexpected decision brief")
    ids = [_identity(cmd) for cmd in items]
    require(len({(r["run"], r["request_id"]) for r in ids}) == len(items), "Repeated request ID")
    return {"items": _save(ws, items, explicit=True, brief=brief)}


def saved_batch(ws, items):
    """CLI fallback for callers that did not prepare before transmission."""
    _bounded(items)
    commands = items.copy()
    saved = _save(ws, commands, explicit=False)
    result = batch.batch_update(ws, commands)
    attach(saved, result["items"])
    return result


def attach(saved, rows):
    for ref, row in zip(saved, rows):
        require("error" not in ref or "result" not in row, "Unstored command was executed")
        row.update(ref)


def _read(ws, items, *, resume):
    _bounded(items)
    sources = []
    with ws.connect() as db:
        require(history.schema_version(db) >= 4, "No saved deliveries")
        for ref in items:
            require(isinstance(ref, dict), "Expected a delivery reference")
            source = _identity(ref)
            if resume:
                require(
                    set(ref) == {"run", "request_id", "delivery", "approval"},
                    "Specify exact delivery and current approval",
                )
            else:
                require(set(ref) <= {"run", "request_id", "delivery"}, "Invalid delivery reference")
            run, key = source["run"], source["request_id"]
            query, args = "SELECT hash,body FROM deliveries WHERE run=? AND id=?", [run, key]
            if "delivery" in ref:
                history.sha(ref["delivery"])
                query += " AND hash=?"
                args.append(ref["delivery"])
            records = db.execute(query, args).fetchmany(2)
            require(records, "Unknown delivery")
            require(len(records) == 1, "Ambiguous request ID. Specify delivery")
            sha, raw = records[0]
            packet = replay_delivery(run, key, sha, raw)
            require(packet["scope"] == ws.key, "Different delivery checkout or scope")
            sources.append(dict(source, delivery=sha, **packet))
    return sources


def _reconcile(ws, sources):
    rows = [{} for _ in sources]
    for run in dict.fromkeys(s["run"] for s in sources):
        positions = [i for i, s in enumerate(sources) if s["run"] == run]
        result = reconcile_requests(ws, [sources[i]["command"] for i in positions])
        for i, row in zip(positions, result["items"], strict=True):
            rows[i] = dict(sources[i], **row)
    return rows


def _public(ws, rows):
    """Keep the request locator, never return protected command bodies without access."""
    guarded = [
        row for row in rows if "permit" in row or not row.get("current", {}).get("access", True)
    ]
    if guarded:
        with ws.connect() as db:
            states = {}
            for row in guarded:
                run, name = row["run"], row["command"]["task"]
                if run not in states:
                    states[run] = workflow.load(db, run)
                task = states[run]["tasks"].get(name)
                if (
                    not task
                    or not row.get("current", {}).get("access", True)
                    or ("authority" not in task or not authority.access(ws, run, name, task))
                ):
                    for field in ("command", "receipt", "current"):
                        row.pop(field, None)
                    row.update(access=False, event_current=False)
    return {"items": rows}


def reconcile_delivery(ws, items):
    """Read only. A matching historical receipt can still describe a stale event."""
    return _public(ws, _reconcile(ws, _read(ws, items, resume=False)))


def _authorize(inputs, source, approval):
    require(isinstance(approval, str), "Expected an approval path")
    _, raw = inputs.read_digest(approval, receipt=True)
    grant = history.record(raw.decode("utf-8"))
    require(
        set(grant) == {"delivery", "authorized", "effect"}
        and grant["delivery"] == source["delivery"]
        and grant["authorized"] is True
        and grant["effect"] in ("confirmed", "none"),
        "Missing authority or unknown external outcome",
    )


def resume_delivery(ws, items):
    """Record only missing, explicitly authorized decisions. Check each outcome again."""
    sources = _read(ws, items, resume=True)
    before = _reconcile(ws, sources)
    errors = {}
    checked = []

    def verify():
        for inputs in checked:
            inputs.verify()

    with ExitStack() as locks, ws.connect(True, transition=True, before_commit=verify) as db:
        for i, (row, ref) in enumerate(zip(before, items)):
            if row["status"] != "missing":
                continue
            db.execute("SAVEPOINT delivery")
            try:
                cmd = row["command"]
                body = batch._command(ws, cmd)
                key = fingerprint(body)
                if not workflow.lookup(db, row["run"], row["request_id"], key):
                    require(
                        any(
                            sha == row["delivery"]
                            for sha, _ in _versions(ws, db, row["run"], row["request_id"])
                        ),
                        "Delivery no longer present in this ledger",
                    )
                    with ExitStack() as stack:
                        inputs = batch.HeldInputs(ws, stack)
                        state = workflow.load(db, row["run"])
                        name = cmd["task"]
                        pin = authority.enforce(
                            inputs, row["run"], name, state["tasks"].get(name), cmd["action"], key
                        )
                        require(pin == row.get("permit"), "Obsolete delivery authority")
                        authority.check_paths(ws, row["run"], state, [ref["approval"]])
                        _authorize(inputs, row, ref["approval"])
                        require(
                            _binding(inputs, state, cmd) == row["binding"],
                            "Changed delivery inputs",
                        )
                        audit = Audit(inputs, state, workflow.summary, [name], run=row["run"])
                        require(
                            name not in audit.affected and not audit.blocked[name], "Stale delivery"
                        )
                        workflow.write(inputs, db, key, **body)
                        locks.enter_context(stack.pop_all())
                        checked.append(inputs)
            except (ValueError, OSError) as err:
                db.execute("ROLLBACK TO delivery")
                errors[i] = str(err)
            db.execute("RELEASE delivery")
    rows = _reconcile(ws, sources)
    for i, message in errors.items():
        rows[i]["error"] = message
    return _public(ws, rows)

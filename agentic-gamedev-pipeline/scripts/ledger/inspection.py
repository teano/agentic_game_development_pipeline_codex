"""Read current work and exact historical receipts without submitting a transition."""

import json

from . import workflow
from .current import Audit, needed, valid
from .manifest import inventory, shared_conflict
from .workspace import fingerprint, require


def _latest(db, run, wanted, after=0):
    # Stop once each requested task has a revision. Filtering ack first would
    # resurrect older, unacknowledged deliveries.
    latest = {}
    if not wanted:
        return latest
    for task, seq, acked in db.execute(
        "SELECT task,seq,acked FROM events WHERE run=? AND seq>? ORDER BY seq DESC", (run, after)
    ):
        if task in wanted:
            latest.setdefault(task, (seq, bool(acked)))
            if len(latest) == len(wanted):
                break
    return latest


def _scope(run, state, audit, full, branch=None):
    info = dict(
        run=run,
        scope="run" if full else "ancestors",
        approval=state["approval"],
        plan=state["plan"],
        plan_current=audit.plan_current,
        unscoped=audit.unscoped,
    )
    if full:
        info.update(audit.status())
    else:
        info["legacy_acceptances"] = [
            name for name in audit.legacy_acceptances if branch is None or name in branch
        ]
    return info


def _event(db, run, seq):
    body, acked = db.execute(
        "SELECT body,acked FROM events WHERE run=? AND seq=?", (run, seq)
    ).fetchone()
    return json.loads(body), bool(acked)


def _card(ws, state, name, audit, latest):
    row = workflow.card(state, name, audit, detail=True)
    task = state["tasks"][name]
    event, ack = latest.get(name, (None, None))
    if not row.get("access", True):
        return dict(row, event=event, acknowledged=ack if row["recipient"] else None)
    exceptions = {}
    for offset, (check, status) in enumerate(audit.checks[name].items()):
        # The locator also covers checks beyond the card preview and large machine reports.
        if status != "PASS":
            proof = task["proof"].get(check, {})
            exceptions[check] = dict(status=status, offset=offset)
            if proof:
                exceptions[check].update(observation=proof["observation"], files=proof["files"])
    row.update(
        after=task["after"],
        event=event,
        acknowledged=ack if row["recipient"] else None,
        exceptions=exceptions,
        locator=dict(operation="evidence_summary", task=name, detail=True),
    )
    if "contracts" in task:
        from . import sources

        row["structured"] = sources.inspect(ws, audit.run, name, task)
    if "basis" in task and task["phase"] == "ACCEPTED":
        row["basis"] = task["basis"]
    # Retry only failed inputs to locate damage. Never promote a failed audit on retry.
    if task["candidate"] and not audit.inputs[name]:
        row["changed_inputs"] = [
            path for path, sha in task["files"].items() if not valid(ws, {path: sha})
        ]
        if "baseline" in task:
            # Inventory returns every path in order or fails explicitly (including over 500).
            try:
                paths = inventory(ws, task["areas"])
                if hasattr(ws, "watch_inventory"):
                    ws.watch_inventory(task["areas"], set(paths))
                added = [path for path in paths if path not in task["files"]]
                row["added_inputs"] = added
                if added:
                    row["inventory_error"] = f"Incomplete candidate: {added[0]}"
            except ValueError as err:
                row["inventory_error"] = str(err)
            except OSError:
                row["inventory_error"] = "Cannot read declared areas"
    if row["stale"] and row["phase"] in ("QA", "HOLD"):
        if conflict := shared_conflict(state, task["files"]):
            row["shared_conflict"] = conflict
    return row


def _task_names(tasks):
    names = [workflow.token(name) for name in workflow.listed(tasks)]
    require(len(set(names)) == len(names), "Repeated task")
    return names


def _task_view(run, state, audit, names, full, card):
    # Other branches may share this audit. Include only this query's prerequisites.
    selected = set(names)
    branch = needed(state, names)
    return dict(
        **_scope(run, state, audit, full, branch),
        seq=state["seq"],
        items=[card(name) for name in names],
        ancestors=[card(name) for name in audit.inputs if name in branch and name not in selected],
    )


def inspect_tasks(ws, run, tasks=None):
    """Check selected branches once. Only an omitted task list requests global status."""
    if tasks is not None:
        tasks = _task_names(tasks)
    with ws.connect() as db:
        state = workflow.load(db, run)
        if hasattr(ws, "watch_sources"):
            ws.watch_sources(state)
        names = state["order"] if tasks is None else tasks
        require(set(names) <= state["tasks"].keys(), "Unknown task")
        audit = Audit(ws, state, workflow.summary, tasks, run=run)
        latest = _latest(db, run, {name for name in audit.inputs if state["tasks"][name]["rev"]})
        return _task_view(
            run, state, audit, names, tasks is None, lambda n: _card(ws, state, n, audit, latest)
        )


def _validate_inbox(role, after=0, limit=10):
    require(
        role in ("dev", "qa", "owner")
        and type(after) is int
        and after >= 0
        and type(limit) is int
        and 1 <= limit <= 40,
        "Invalid inbox query",
    )


def _pending(state, latest, role, after):
    return [
        name
        for name in reversed(latest)
        if latest[name][0] > after
        and not latest[name][1]
        and workflow.ROUTES[state["tasks"][name]["phase"]] == role
    ]


def _inbox_view(db, run, state, audit, pending, card, role, after=0, limit=10):
    rows = []
    for name in pending[:limit]:
        row = card(name).copy()
        if not row.get("access", True):
            rows.append(dict(row, seq=row["event"], current=False))
            continue
        event, _ = _event(db, run, row["event"])
        row.update(
            actor=event["actor"],
            action=event["action"],
            seq=row["event"],
            inputs_current=row["current"],
            current=not (row["affected"] or row["blocked_by"]),
        )
        rows.append(row)
    return dict(
        **_scope(run, state, audit, False, needed(state, pending[:limit])),
        role=role,
        current_seq=state["seq"],
        items=rows,
        next_after=rows[-1]["seq"] if rows else after,
        has_more=len(pending) > limit,
    )


def role_inbox(ws, run, role, after=0, limit=10):
    """Page through outstanding deliveries, including ones paused by changed files."""
    _validate_inbox(role, after, limit)
    with ws.connect() as db:
        state = workflow.load(db, run)
        require(after <= state["seq"], "Cursor past the end of this run")
        wanted = {
            name
            for name, task in state["tasks"].items()
            if task["rev"] and workflow.ROUTES[task["phase"]] == role
        }
        latest = _latest(db, run, wanted, after)
        pending = _pending(state, latest, role, after)
        audit = Audit(ws, state, workflow.summary, pending[:limit], run=run)
        return _inbox_view(
            db,
            run,
            state,
            audit,
            pending,
            lambda n: _card(ws, state, n, audit, latest),
            role,
            after,
            limit,
        )


def reconcile_requests(ws, items, full=False):
    """Resolve exact command identities in a single read snapshot and a single live audit."""
    require(type(full) is bool, "Expected boolean full")
    commands = []
    for params in workflow.listed(items):
        require(isinstance(params, dict), "Expected command arguments")
        commands.append(workflow.request_body(ws, params))
    run = commands[0]["run"]
    require(all(p["run"] == run for p in commands), "Expected one run")
    require(len({p["request_id"] for p in commands}) == len(commands), "Repeated request ID")
    with ws.connect() as db:
        state = workflow.load(db, run)
        rows, found = [], []
        for command in commands:
            key = command["request_id"]
            prior = db.execute(
                "SELECT hash,result FROM requests WHERE run=? AND id=?", (run, key)
            ).fetchone()
            row = dict(request_id=key, status="missing")
            rows.append(row)
            if prior:
                if prior["hash"] != fingerprint(command):
                    row["status"] = "conflict"
                    continue
                task = "" if command["action"] == "open" else command["task"]
                found.append((row, task, prior))
        targets = {task for _, task, _ in found if task}
        audit = Audit(ws, state, workflow.summary, None if full else targets, run=run)
        for row, task, prior in found:
            replay = workflow.replay(state, task, prior, audit)
            receipt, current = replay["receipt"], replay["current"]
            row.update(status="found", receipt=receipt, current=current)
            if current:
                # For ack the receipt seq is the run's high-water mark, not the delivery.
                seq = receipt.get("acknowledged", receipt["seq"])
                event, acked = _event(db, run, seq)
                row.update(
                    event=seq,
                    acknowledged=acked if event["recipient"] else None,
                    event_current=event["rev"] == current["rev"]
                    and event["generation"] == current["generation"]
                    and not current["affected"]
                    and not current["blocked_by"],
                )
        return dict(
            **_scope(run, state, audit, full),
            current_seq=state["seq"],
            items=rows,
        )

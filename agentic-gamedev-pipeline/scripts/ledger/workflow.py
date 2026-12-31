"""Versioned work ledger. Never replaces review, user approval or the agent transport."""

import json
import os
import re
from collections import Counter
from contextlib import ExitStack
from copy import deepcopy

from . import assignment, authority
from .current import Audit, legacy_hold, unscoped, valid
from .current import current as inputs_current
from .manifest import check_shared, complete, inventory
from .workspace import Rejected, encode, fingerprint, normalize, require

ROUTES = {
    "READY": "dev",
    "WRITING": "dev",
    "QA": "qa",
    "REPAIR": "dev",
    "HOLD": "owner",
    "ACCEPTED": None,
}
ACTIONS = {
    "READY": "begin",
    "WRITING": "submit",
    "QA": "review",
    "REPAIR": "begin",
    "HOLD": "accept or return",
    "ACCEPTED": "none",
}


def token(value):
    require(isinstance(value, str) and re.fullmatch(r"[\w.-]{1,96}", value), "Expected stable ID")
    return value


def short(value):
    require(
        isinstance(value, str) and 0 < len(value.strip()) <= 800, "Expected concise nonempty text"
    )
    return value.strip()


def listed(items):
    require(isinstance(items, list) and 0 < len(items) <= 500, "Expected a bounded nonempty list")
    return items


def hashes(ws, paths):
    result = {}
    identities = set()
    for value in listed(paths):
        # Canonicalize aliases, including case and short names on Windows.
        source = ws.path(normalize(value))
        path = source.relative_to(ws.root).as_posix()
        require(os.path.normcase(path) not in identities, "Duplicate file")
        identities.add(os.path.normcase(path))
        result[path] = ws.hash_file(path)
    return result


def build_plan(ws, approval, steps, plan="", plan_sha=""):
    from .history import EXTENSIONS

    pinned = hashes(ws, [plan]) if plan else {}
    require(
        (not plan and not plan_sha)
        or plan
        and isinstance(plan_sha, str)
        and list(pinned.values()) == [plan_sha.lower()],
        "Pass the approved plan hash. The current file must match it",
    )
    tasks = {}
    for entry in listed(steps):
        require(
            isinstance(entry, dict)
            and set(entry) <= {"id", "goal", "after", "checks", "areas", "suites", *EXTENSIONS},
            "Invalid plan entry",
        )
        name = token(entry.get("id"))
        after = entry.get("after", [])
        require(
            name not in tasks and isinstance(after, list) and all(token(k) in tasks for k in after),
            "List prerequisites first, no duplicate IDs",
        )
        checks = [token(k) for k in listed(entry.get("checks"))]
        require(len(set(checks)) == len(checks), "Duplicate check")
        areas = entry.get("areas", [])
        require(isinstance(areas, list) and len(areas) <= 40, "Invalid areas")
        tasks[name] = dict(
            goal=short(entry.get("goal")),
            after=after,
            checks=checks,
            areas=[normalize(p) for p in areas],
            phase="READY",
            rev=0,
            generation=1,
            files={},
            candidate="",
            proof={},
            note="",
            attempt=0,
        )
        assignment.configure(tasks[name], entry)
        if "contracts" in entry:
            from . import sources

            sources.configure(tasks[name], entry, ws)
        if "authority" in entry:
            authority.configure(tasks[name], entry)
        if ws is not None and areas:
            tasks[name]["baseline"] = inventory(ws, tasks[name]["areas"], opening=True)
    return dict(
        approval=short(approval),
        plan=pinned,
        order=list(tasks),
        tasks=tasks,
        seq=0,
    )


def validate_open(ws, params):
    request_body(ws, params)
    require(params["role"] == "owner" and params["action"] == "open", "Only owner may open a run")
    build_plan(
        ws,
        params.get("note"),
        params.get("steps"),
        params.get("plan", ""),
        params.get("plan_sha", ""),
    )


def load(db, run):
    row = db.execute("SELECT body FROM runs WHERE id=?", (token(run),)).fetchone()
    require(row, "Unknown run. Use the current assignment ID")
    return json.loads(row[0])


def prerequisites(state, t):
    # Historical receipts describe the transition without consulting today's files.
    return [k for k in t["after"] if state["tasks"][k]["phase"] != "ACCEPTED"]


def item(state, name):
    require(name in state["tasks"], "Unknown task")
    t = state["tasks"][name]
    blocked = prerequisites(state, t)
    return dict(
        task=name,
        trial=t.get("trial", ""),
        **assignment.fields(t),
        **{k: t[k] for k in ("rev", "phase", "generation", "candidate", "note", "attempt")},
        recipient=ROUTES[t["phase"]],
        next="wait for dependencies" if blocked else ACTIONS[t["phase"]],
        blocked_by=blocked,
    )


def card(state, name, audit, detail=False):
    row = item(state, name)
    t = state["tasks"][name]
    row["goal"] = t["goal"]
    if t["phase"] == "HOLD":
        row["proof_sha"] = fingerprint(t["proof"])
    elif "proof_sha" in t:
        row["proof_sha"] = t["proof_sha"]
    audit.annotate(row)
    if not row.get("access", True):
        return row
    if detail:
        row["recovery"] = t.get("recovery", "")
        row.update(
            areas=t["areas"],
            checks=t["checks"][:12],
            check_count=len(t["checks"]),
            files=list(t["files"])[:10],
            file_count=len(t["files"]),
            current=audit.inputs[name],
            evidence=dict(Counter(audit.checks[name].values())),
        )
    if detail and "basis" in t:
        row["basis_current"] = audit.basis[name]
    return row


def active(ws, run, task="", limit=5, offset=0):
    require(1 <= limit <= 30 and offset >= 0, "Invalid page")
    with ws.connect() as db:
        state = load(db, run)
        require(not task or task in state["tasks"], "Unknown task")
        audit = Audit(ws, state, summary, run=run)
        names = (
            [task]
            if task
            else [
                name
                for name in state["order"]
                if state["tasks"][name]["phase"] != "ACCEPTED" and not audit.blocked[name]
            ]
        )
        rows = [card(state, name, audit, bool(task)) for name in names[offset : offset + limit]]
        return dict(
            run=run,
            seq=state["seq"],
            approval=state["approval"],
            **audit.status(),
            stale_prerequisites=[
                k for k in audit.stale if state["tasks"][k]["phase"] == "ACCEPTED"
            ],
            total=len(names),
            items=rows,
        )


def summary(ws, t, detail=False, offset=0, limit=500):
    results = {}
    verified = {}
    for check in t["checks"][offset : offset + limit]:
        proof = t["proof"].get(check)
        status = "NOT_RUN"
        if proof:
            refs = proof["files"]
            status = proof["status"]
            if "machine" in proof:
                try:
                    facts, text = validate_receipt(
                        ws, refs, t["candidate"], check, status, t["trial"], t
                    )
                    if text != proof["observation"] or encode(facts) != encode(proof["machine"]):
                        status = "STALE"
                except ws.input_errors:
                    status = "STALE"
            else:
                for p, sha in refs.items():
                    if (p, sha) not in verified:
                        verified[p, sha] = valid(ws, {p: sha})
                if not all(verified[x] for x in refs.items()):
                    status = "STALE"
                elif status == "PASS" and not ("manual" in proof and "confirmed" in proof):
                    # Includes legacy PASS entries with no structured observations.
                    status = "REVIEW"
        results[check] = dict(proof, status=status) if detail and proof else status
    return results


def validate_proof(ws, t, observed, reports):
    from .proof import PAIR, check_observation, validate_record

    require(
        observed == t["candidate"] and observed and valid(ws, t["files"]),
        "Wrong or stale candidate",
    )
    proof = {}
    for r in listed(reports):
        require(isinstance(r, dict), "Invalid check result")
        key = token(r.get("id"))
        require(key in t["checks"] and key not in proof, "Unknown or repeated check")
        require(r.get("status") in ("PASS", "FAIL", "BLOCKED", "NOT_RUN"), "Invalid status")
        files = hashes(ws, r["files"]) if r.get("files") else {}
        require(files or r["status"] in ("BLOCKED", "NOT_RUN"), "Missing evidence")
        require(
            not set(map(os.path.normcase, files)) & set(map(os.path.normcase, t["files"])),
            "Candidate is not evidence",
        )
        require(all(ws.path(p).stat().st_size > 0 for p in files), "Empty evidence")
        require(type(r.get("automated", False)) is bool, "Expected boolean automated flag")
        allowed = {"id", "status", "files", "automated", "observation"}
        verdict = r["status"] in ("PASS", "FAIL")
        machine = r.get("automated") or any(p.lower().endswith(".json") for p in files)
        record = dict(status=r["status"], files=files)
        if verdict and machine:
            require(r.get("automated", True), "JSON evidence requires automated review")
            facts, text = validate_receipt(ws, files, observed, key, r["status"], t["trial"], t)
            if "observation" in r:
                check_observation(r["observation"], facts)
            record.update(machine=facts, observation=short(text))
        else:
            record["observation"] = short(r.get("observation"))
            if verdict and (r["status"] == "PASS" or PAIR.intersection(r)):
                require(PAIR <= r.keys(), "Manual PASS requires expected and actual")
                allowed |= PAIR
                record["manual"] = {k: r[k] for k in PAIR}
                validate_record(record)
        assignment.verify_report(t, key, r, record, allowed)
        require(set(r) <= allowed, "Unexpected check result fields")
        proof[key] = record
    return proof


def unique_fields(pairs):
    result = {}
    for name, value in pairs:
        require(name not in result, "Duplicate field in test receipt")
        result[name] = value
    return result


def validate_receipt(ws, files, observed, key, status, trial, t):
    from .proof import machine_result

    require(len(files) == 1, "Expected exactly one machine receipt")
    path, sha = next(iter(files.items()))
    require(path.lower().endswith(".json"), "Expected JSON machine receipt")
    actual_sha, raw = ws.read_digest(path, receipt=True)
    require(actual_sha == sha, "Evidence changed during inspection")
    try:
        obj = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_fields)
    except (RecursionError, ValueError) as err:
        raise Rejected(f"Invalid test receipt: {err}") from err
    require(
        isinstance(obj, dict)
        and obj.pop("id", None) == key
        and obj.pop("candidate", None) == observed
        and obj.pop("trial", None) == trial
        and obj.pop("completed", None) is True,
        "Incomplete or inconsistent test receipt",
    )
    assignment.verify_receipt(ws, t, key, obj)
    return obj, machine_result(obj, status)


def apply(
    ws,
    db,
    run,
    state,
    name,
    role,
    action,
    rev,
    generation,
    note,
    files,
    observed,
    reports,
    basis,
    trial,
    proof_sha,
    snapshot_sha,
):
    require(name in state["tasks"], "Unknown task")
    t = state["tasks"][name]
    assignment.check_scope(t, ws.key)
    require((t["rev"], t["generation"]) == (rev, generation), "Stale revision or generation")
    audit = Audit(ws, state, summary, t["after"], run=run)
    require(audit.plan_current and not prerequisites(state, t), "Plan changed or task blocked")
    if audit.stale:
        raise Rejected(
            f"Stale prerequisite {audit.stale[0]}, task blocked. Restore the accepted inputs "
            "and proof or recheck the affected work together in a new authorized run"
        )
    require(
        not audit.invalid_suppliers,
        "Legacy or unscoped prerequisite, task blocked. Return scoped legacy work for retest "
        "before use, otherwise recheck together in a new authorized run with declared areas",
    )
    if action in ("submit", "retest") and t["after"]:
        from .snapshot import binding

        require(
            snapshot_sha == binding(ws, run, state, name),
            "Dependent submission requires current input snapshot_sha",
        )
    else:
        require(snapshot_sha is None, "Unexpected snapshot_sha without dependencies")
    phase = t["phase"]
    reviewed = assignment.reviewed(t) if action == "review" else {}
    assignment.guard(t, action, reports)
    require(
        role in {"owner", "qa", "dev"} and (phase != "ACCEPTED" or action == "return"),
        "Invalid role or completed task",
    )
    if action == "return" and phase in ("QA", "HOLD", "ACCEPTED"):
        require(
            role == "owner" and t["candidate"] == observed, "Owner and exact candidate required"
        )
        if phase == "ACCEPTED":
            require(
                all(
                    name not in other["after"] or other["phase"] == "READY"
                    for other in state["tasks"].values()
                ),
                "Dependent work has started. Reconcile in a new authorized run",
            )
            t["generation"] += 1
        t.pop("basis", None)
        t.pop("proof_sha", None)
        t.update(phase="REPAIR", note=short(note))
    elif action == "recover":
        require(role == "owner", "Only owner may replace a stopped participant")
        t["generation"] += 1
        t["recovery"] = short(note)
        if phase in ("QA", "HOLD") and not inputs_current(ws, t):
            t.update(phase="REPAIR", note="Candidate changed. Reconcile before resubmitting")
    else:
        require(role == ROUTES[phase], "Wrong role")
        if action == "begin" and phase in ("READY", "REPAIR"):
            t["phase"] = "WRITING"
        elif action == "submit" and phase == "WRITING":
            captured = hashes(ws, files)
            complete(ws, t, captured)
            check_shared(state, captured)
            require(valid(ws, captured), "Unstable submission")
            current = fingerprint(captured)
            require(current != t["candidate"], "Unchanged candidate. Use justified retest")
            t.update(
                phase="QA",
                files=captured,
                candidate=current,
                note=short(note),
                proof={},
                attempt=t["attempt"] + 1,
            )
        elif action == "retest" and phase in ("REPAIR", "WRITING"):
            require(inputs_current(ws, t), "Changed candidate must be resubmitted")
            check_shared(state, t["files"])
            t.update(phase="QA", note=short(note), proof={}, attempt=t["attempt"] + 1)
        elif action == "review" and phase == "QA":
            check_shared(state, t["files"])
            proof = validate_proof(ws, t, observed, reports)
            statuses = {v["status"] for v in proof.values()}
            require("FAIL" in statuses or set(proof) == set(t["checks"]), "Missing required checks")
            require(inputs_current(ws, t), "Candidate changed while reviewing")
            t.update(proof=proof, note=short(note))
            if "FAIL" in statuses:
                t["phase"] = "REPAIR"
            elif statuses == {"PASS"}:
                t["phase"] = "HOLD"
        elif action == "accept" and phase == "HOLD":
            from .proof import confirm_decision

            require(trial and trial == t["trial"], "Owner must supply the current trial")
            require(not legacy_hold(t), "Return for retest with complete expected/actual evidence")
            confirmed = confirm_decision(t, reports, basis, proof_sha)
            if "contracts" in t:
                from . import sources

                sources.enforce(ws, run, name, t)
            check_shared(state, t["files"])
            require(
                t["candidate"] == observed
                and inputs_current(ws, t)
                and set(summary(ws, t).values()) == {"PASS"},
                "Invalid candidate or stale proof",
            )
            for path, sha in basis.items():
                require(
                    ws.hash_file(path) == sha and ws.path(path).stat().st_size,
                    f"Changed or empty decision basis: {path}",
                )
            t.update(phase="ACCEPTED", note=short(note))
        else:
            raise Rejected("Unsupported transition")
    t["rev"] += 1
    assignment.issue(ws, run, name, t, action, phase)
    state["seq"] += 1
    event = item(state, name)
    if action == "accept":
        event.update(basis=basis, proof_sha=proof_sha, confirmed=confirmed)
    if snapshot_sha is not None:
        event["snapshot_sha"] = snapshot_sha
    event.update(seq=state["seq"], action=action, actor=role)
    if action == "recover":
        event["recovery"] = t["recovery"]
    if action == "review":
        event["checks"] = proof
        if t["phase"] == "QA":
            event.update(reviewed)
    if action == "submit":
        event["inputs"] = t["files"]
    db.execute(
        "INSERT INTO events VALUES(?,?,?,?,?)",
        (run, state["seq"], name, encode(event), int(not event["recipient"])),
    )
    return item(state, name)


_MISSING = object()


def change(
    ws,
    run,
    request_id,
    role,
    action,
    task="",
    rev=0,
    generation=1,
    note="",
    files=None,
    observed="",
    reports=None,
    steps=None,
    plan="",
    event=0,
    plan_sha="",
    *,
    trial=_MISSING,
    basis=_MISSING,
    proof_sha=_MISSING,
    snapshot_sha=_MISSING,
):
    body = deepcopy(request_body(ws, {k: v for k, v in locals().items() if k != "ws"}))
    with ExitStack() as stack:
        inputs = ws
        verify = None
        if action != "open":
            from .batch import HeldInputs

            # Register this stack before the transaction. Later file opens must
            # outlive the connection's final checks and SQLite commit.
            inputs = HeldInputs(ws, stack.enter_context(ExitStack()))
            verify = inputs.verify
        key = fingerprint(body)
        db = stack.enter_context(ws.connect(True, transition=True, before_commit=verify))
        prior = lookup(db, run, request_id, key)
        if prior:
            state = load(db, run)
            return replay(state, task, prior, Audit(ws, state, summary, run=run))
        return write(inputs, db, key, **body)


def request_body(ws, params):
    """Match the original single-command fingerprint, including all default arguments."""
    from inspect import signature

    try:
        bound = signature(change).bind(ws, **params)
    except TypeError as err:
        raise Rejected(str(err)) from err
    bound.apply_defaults()
    body = bound.arguments
    del body["ws"]
    token(body["run"])
    token(body["request_id"])
    require(
        all(
            type(n) is int and 0 <= n < 2**63
            for n in (body["rev"], body["generation"], body["event"])
        ),
        "Invalid revision, generation or event",
    )
    # Omit new fields entirely on old command bodies, including old accept replays.
    for field in ("trial", "basis", "proof_sha"):
        if body[field] is _MISSING:
            del body[field]
        else:
            require(body["action"] == "accept", f"{field} is only valid for acceptance")
    if body["snapshot_sha"] is _MISSING:
        del body["snapshot_sha"]
    else:
        from .history import sha

        require(body["action"] in ("submit", "retest"), "Unexpected snapshot_sha")
        sha(body["snapshot_sha"])
    if "basis" in body:
        from .history import manifest

        require(manifest(body["basis"]), "Expected decision basis for acceptance")
    return body


def lookup(db, run, request_id, key):
    prior = db.execute("SELECT * FROM requests WHERE run=? AND id=?", (run, request_id)).fetchone()
    require(not prior or prior["hash"] == key, "Conflicting request ID")
    return prior


def replay(state, task, prior, audit):
    current = item(state, task) if task else None
    receipt = json.loads(prior["result"])
    audit.redact(receipt)
    if current:
        audit.annotate(current)
    return dict(
        replay=True,
        receipt=receipt,
        current_seq=state["seq"],
        current=current,
        **audit.status(),
    )


def write(
    ws,
    db,
    key,
    run,
    request_id,
    role,
    action,
    task,
    rev,
    generation,
    note,
    files,
    observed,
    reports,
    steps,
    plan,
    event,
    plan_sha,
    basis=None,
    trial=None,
    proof_sha=None,
    snapshot_sha=None,
):
    if action == "open":
        from .history import EXTENSIONS, fence

        require(
            role == "owner" and not db.execute("SELECT 1 FROM runs WHERE id=?", (run,)).fetchone(),
            "Owner must choose a fresh run ID",
        )
        state = build_plan(ws, note, steps, plan, plan_sha)
        if any(not EXTENSIONS.isdisjoint(step) for step in steps):
            fence(db)
        result = {"tasks": len(state["order"])}
    else:
        from .delivery import verify_issued

        state = load(db, run)
        t = state["tasks"].get(task)
        if t and any("authority" in row for row in state["tasks"].values()):
            authority.enforce(ws, run, task, t, action, key)
            paths = authority.paths(t)
            if action == "submit":
                paths.update(normalize(p) for p in listed(files))
            if action == "review":
                for report in listed(reports):
                    if isinstance(report, dict) and report.get("files"):
                        paths.update(normalize(p) for p in listed(report["files"]))
            if basis:
                paths.update(basis)
            authority.check_paths(ws, run, state, paths, exclude=task)
        verify_issued(ws, db, state, run, request_id, key)
        if action == "ack":
            row = db.execute(
                "SELECT body,acked FROM events WHERE run=? AND seq=?", (run, event)
            ).fetchone()
            require(row and not row["acked"], "Unknown or already acknowledged delivery")
            message = json.loads(row[0])
            t = item(state, task)
            require(
                message["task"] == task
                and role == message["recipient"]
                and role in ROUTES.values()
                and (rev, generation)
                == (t["rev"], t["generation"])
                == (message["rev"], message["generation"]),
                "Wrong or obsolete delivery",
            )
            audit = Audit(ws, state, summary, [task], run=run)
            require(
                task not in audit.affected and not audit.blocked[task],
                "Stale delivery. Reconcile plan, inputs and proof",
            )
            db.execute("UPDATE events SET acked=1 WHERE run=? AND seq=?", (run, event))
            result = {"acknowledged": event}
        else:
            result = apply(
                ws,
                db,
                run,
                state,
                task,
                role,
                action,
                rev,
                generation,
                note,
                files,
                observed,
                reports,
                basis,
                trial,
                proof_sha,
                snapshot_sha,
            )
    db.execute("INSERT OR REPLACE INTO runs VALUES(?,?)", (run, encode(state)))
    result.update(run=run, seq=state["seq"])
    if missing := unscoped(state):
        result["unscoped"] = missing
    db.execute("INSERT INTO requests VALUES(?,?,?,?)", (run, request_id, key, encode(result)))
    return result


def events(ws, run, role="", after=0, limit=10, detail=False):
    require(
        role in ("", "dev", "qa", "owner") and after >= 0 and 1 <= limit <= 40,
        "Invalid event query",
    )
    with ws.connect() as db:
        state = load(db, run)
        audit = Audit(ws, state, summary, run=run)
        out = []
        for row in db.execute(
            "SELECT * FROM events WHERE run=? AND seq>? ORDER BY seq", (run, after)
        ):
            entry = json.loads(row["body"])
            t = state["tasks"][entry["task"]]
            entry.update(acknowledged=bool(row["acked"]), current=entry["rev"] == t["rev"])
            if entry["current"]:
                audit.annotate(entry)
                entry["current"] = not (entry["affected"] or entry["blocked_by"])
            else:
                audit.redact(entry)
            if role and (entry["recipient"] != role or row["acked"] or not entry["current"]):
                continue
            if not detail:
                entry.pop("checks", None)
                entry.pop("confirmed", None)
                entry.pop("inputs", None)
                entry.pop("basis", None)
            out.append(entry)
            if len(out) == limit:
                break
        return dict(current_seq=state["seq"], items=out, **audit.status())


def evidence(ws, run, task, detail=False, offset=0, limit=20):
    require(offset >= 0 and 1 <= limit <= 60, "Invalid evidence page")
    with ws.connect() as db:
        state = load(db, run)
        require(task in state["tasks"], "Unknown task")
        t = state["tasks"][task]
        audit = Audit(ws, state, summary, [task], detail_for=task if detail else None, run=run)
        if not audit.permissions.get(task, {}).get("access", True):
            return dict(task=task, access=False, authority_current=False, affected=True)
        return dict(
            task=task,
            **audit.permissions.get(task, {}),
            rev=t["rev"],
            candidate=t["candidate"],
            current=audit.inputs[task],
            stale=task in audit.stale,
            affected=task in audit.affected,
            legacy_acceptances=audit.legacy_acceptances,
            unscoped=audit.unscoped,
            blocked_by=audit.blocked[task],
            plan_current=audit.plan_current,
            checks={k: audit.checks[task][k] for k in t["checks"][offset : offset + limit]},
            inputs=dict(sorted(t["files"].items())[offset : offset + limit]) if detail else {},
            input_count=len(t["files"]),
            next_input=offset + limit if detail and offset + limit < len(t["files"]) else None,
            total=len(t["checks"]),
            next=offset + limit if offset + limit < len(t["checks"]) else None,
        )

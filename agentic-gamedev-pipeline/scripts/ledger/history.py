"""Validate ledger consistency offline. Never open historical project files."""

import hashlib
import json
import os
import re

from . import assignment
from .current import unscoped
from .proof import confirm_decision, confirm_legacy, validate_record
from .workflow import build_plan, item, short, token, unique_fields
from .workspace import encode, fingerprint, normalize, require

# Version 1 has no checksum. Replay it before use. Version 2 also covers the
# original request hashes which cannot be reconstructed from event summaries.
# Schema 3 fences older writers and binds the version to the integrity marker.
# This detects damage, not deliberate rewriting by someone with database access.
# Version 4 covers stored delivery originals, exact decisions and dependency snapshots.
# Fence writers that cannot enforce declared source contracts or external authority
# only when a run actually opts in. Existing v4 journals keep the same fast read path.
BASE_VERSION = 4
VERSION = 5
EXTENSIONS = {"contracts", "authority"}
TABLES = (
    ("runs", "id,body", "id"),
    ("requests", "run,id,hash,result", "run,id"),
    ("events", "run,seq,task,body,acked", "run,seq"),
)


def tables(version):
    if version < 4:
        return TABLES
    return TABLES + (("deliveries", "run,id,hash,body", "run,id,hash"),)


def create_deliveries(db):
    db.execute(
        "CREATE TABLE IF NOT EXISTS deliveries("
        "run TEXT,id TEXT,hash TEXT,body TEXT,PRIMARY KEY(run,id,hash))"
    )


def upgrade(db):
    """Prepare a verified, writable transaction. seal() publishes the version on commit."""
    if db.execute("PRAGMA user_version").fetchone()[0] < 4:
        create_deliveries(db)


def fence(db):
    """Part of the same transaction as the first extended run or its import."""
    db.execute(f"PRAGMA user_version={VERSION}")


def checksum(db, version=None):
    if version is None:
        version = db.execute("PRAGMA user_version").fetchone()[0]
    result = hashlib.sha256()
    if version >= 3:
        result.update(f"ledger-v{version}".encode())
    for table, columns, key in tables(version):
        result.update(table.encode())
        for row in db.execute(f"SELECT {columns} FROM {table} ORDER BY {key}"):
            result.update(encode(tuple(row)).encode())
    return result.hexdigest()


def seal(db, version):
    if version == 1:
        db.execute("CREATE TABLE integrity(digest TEXT NOT NULL)")
    else:
        db.execute("DELETE FROM integrity")
    if version < BASE_VERSION:
        create_deliveries(db)
        if db.execute("PRAGMA user_version").fetchone()[0] < BASE_VERSION:
            db.execute(f"PRAGMA user_version={BASE_VERSION}")
    digest = checksum(db)
    db.execute("INSERT INTO integrity VALUES(?)", (digest,))
    return digest


def verify_checksum(db, expected):
    rows = db.execute("SELECT digest FROM integrity").fetchmany(2)
    require(len(rows) == 1 and rows[0][0] == expected, "Ledger checksum mismatch")


def schema_version(db):
    version = db.execute("PRAGMA user_version").fetchone()[0]
    require(version in (1, 2, 3, BASE_VERSION, VERSION), "Unsupported store schema")
    marker = db.execute("SELECT type,rootpage FROM sqlite_master WHERE name='integrity'").fetchone()
    require(
        marker is None if version == 1 else marker and marker[0] == "table" and marker[1] > 0,
        "Inconsistent ledger version",
    )
    require(has_deliveries(db) == (version >= 4), "Inconsistent delivery schema")
    return version


def has_deliveries(db):
    row = db.execute("SELECT type,rootpage FROM sqlite_master WHERE name='deliveries'").fetchone()
    require(not row or row[0] == "table" and row[1] > 0, "Invalid delivery table")
    return bool(row)


def verify(db, *, replay_all=False):
    version = schema_version(db)
    require(db.execute("PRAGMA integrity_check(1)").fetchone()[0] == "ok", "Database damaged")
    if version >= 2:
        verify_checksum(db, checksum(db, version))
    if version < BASE_VERSION or replay_all:
        replay_history(db)
    return version


def record(raw):
    require(isinstance(raw, str), "Expected text in ledger")
    value = json.loads(raw, object_pairs_hook=unique_fields)
    require(isinstance(value, dict), "Expected an object in ledger")
    encode(value).encode()  # Reject non-finite numbers and invalid Unicode.
    return value


def sha(value):
    require(isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value), "Invalid hash")


def paths(values):
    require(len(values) <= 500, "Too many paths")
    require(all(normalize(p) == p for p in values), "Non-canonical path")
    require(len(set(map(os.path.normcase, values))) == len(values), "Duplicate paths")


def manifest(files):
    require(isinstance(files, dict), "Invalid manifest")
    paths(files)
    for digest in files.values():
        sha(digest)
    return files


def review(t, checks):
    require(isinstance(checks, dict) and checks, "Missing checks")
    statuses = set()
    for key, proof in checks.items():
        require(key in t["checks"], "Unknown check")
        status = proof["status"]
        require(status in ("PASS", "FAIL", "BLOCKED", "NOT_RUN"), "Invalid verdict")
        short(proof["observation"])
        files = manifest(proof["files"])
        require(files or status in ("BLOCKED", "NOT_RUN"), "Missing proof")
        require(
            not set(map(os.path.normcase, files)) & set(map(os.path.normcase, t["files"])),
            "Candidate is not evidence",
        )
        validate_record(proof)
        if "machine" in proof:
            assignment.verify_receipt(None, t, key, proof["machine"])
        elif key in t.get("suites", {}) or key in t.get("contracts", {}):
            require(status in ("NOT_RUN", "BLOCKED"), "Missing suite receipt")
        statuses.add(status)
    t["proof"] = checks
    if "FAIL" in statuses:
        return "REPAIR"
    require(set(checks) == set(t["checks"]), "Missing required checks")
    return "HOLD" if statuses == {"PASS"} else "QA"


# Replay logical transitions independently. File freshness is a live decision
# and cannot be inferred by hashing today's files during recovery.
TRANSITIONS = {
    "begin": ("dev", ("READY", "REPAIR"), "WRITING"),
    "submit": ("dev", ("WRITING",), "QA"),
    "retest": ("dev", ("REPAIR", "WRITING"), "QA"),
    "review": ("qa", ("QA",), None),
    "return": ("owner", ("QA", "HOLD", "ACCEPTED"), "REPAIR"),
    "recover": ("owner", ("READY", "WRITING", "QA", "REPAIR", "HOLD"), None),
    "accept": ("owner", ("HOLD",), "ACCEPTED"),
}


def replay(history, run, name, event, saved):
    tasks = history["tasks"]
    t = tasks[name]
    previous = t["phase"]
    action = event["action"]
    actor, allowed, phase = TRANSITIONS[action]
    require(t["phase"] in allowed, "Invalid transition")
    require(all(tasks[k]["phase"] == "ACCEPTED" for k in t["after"]), "Blocked task")
    extra = {}
    if action in ("submit", "retest") and any("proof_sha" in tasks[k] for k in t["after"]):
        require("snapshot_sha" in event, "Missing historical input snapshot")
    if "snapshot_sha" in event:
        from .snapshot import binding

        require(
            action in ("submit", "retest")
            and t["after"]
            and event["snapshot_sha"] == binding(None, run, history, name),
            "Wrong historical input snapshot",
        )
        extra["snapshot_sha"] = event["snapshot_sha"]
    if action == "return":
        t.pop("basis", None)
        t.pop("proof_sha", None)
    if action == "return" and t["phase"] == "ACCEPTED":
        require(
            all(
                name not in other["after"] or other["phase"] == "READY" for other in tasks.values()
            ),
            "Dependent task started",
        )
        t["generation"] += 1
    if action == "recover":
        t["generation"] += 1
        extra["recovery"] = t["recovery"] = short(event["recovery"])
        phase = t["phase"]
        if phase in ("QA", "HOLD") and event["phase"] == "REPAIR":
            phase = "REPAIR"
            t["note"] = "Candidate changed. Reconcile before resubmitting"
    elif action != "begin":
        t["note"] = short(event["note"])
    if action == "submit":
        files = manifest(event["inputs"])
        candidate = fingerprint(files)
        require(files and candidate != t["candidate"], "Missing or unchanged candidate")
        extra["inputs"] = t["files"] = files
        t["candidate"] = candidate
    if action in ("submit", "retest"):
        require(t["candidate"], "Missing candidate")
        t["proof"] = {}
        t["attempt"] += 1
        t["trial"] = fingerprint([run, name, t["candidate"], t["attempt"]])
    if action == "review":
        phase = review(t, event["checks"])
        extra["checks"] = t["proof"]
        if phase == "QA" and "assignment" in event:
            extra.update(assignment.reviewed(t))
    if action == "accept":
        if "basis" in event:
            extra["basis"] = t["basis"] = manifest(event["basis"])
            require(t["basis"], "Missing decision basis")
        reports = [dict(id=k, **v) for k, v in event.get("confirmed", {}).items()]
        if "proof_sha" in event:
            extra["proof_sha"] = event["proof_sha"]
            confirmed = confirm_decision(t, reports, t.get("basis"), event["proof_sha"])
        else:
            require(EXTENSIONS.isdisjoint(t), "Missing independent decision")
            confirmed = confirm_legacy(t, reports)
        if confirmed:
            extra["confirmed"] = confirmed
    t.update(phase=phase, rev=t["rev"] + 1)
    if "assignment" in event:
        if "seed" not in t:
            for field in ("scope", "seed"):
                sha(saved[field])
                t[field] = saved[field]
        assignment.issue(None, run, name, t, action, previous)
    else:
        requires_assignment = "suites" in t or not EXTENSIONS.isdisjoint(t)
        require(
            "assignment" not in t and not (requires_assignment and phase == "QA"),
            "Missing QA assignment",
        )
    history["seq"] += 1
    result = item(history, name)
    expected = dict(result, seq=history["seq"], action=action, actor=actor, **extra)
    require(encode(event) == encode(expected), "Event mismatch")
    return dict(result, run=run, seq=history["seq"])


def check_run(db, run, body, scope=None, *, version):
    state = record(body)
    tasks = state["tasks"]
    steps = [
        dict(
            id=name,
            **{
                k: tasks[name][k]
                for k in ("goal", "after", "checks", "areas", "suites", *EXTENSIONS)
                if k in tasks[name]
            },
        )
        for name in state["order"]
    ]
    if version < VERSION:
        require(all(EXTENSIONS.isdisjoint(step) for step in steps), "Missing schema fence")
    history = build_plan(None, state["approval"], steps)
    history["plan"] = manifest(state["plan"])
    require(len(history["plan"]) <= 1, "Invalid plan")
    for name in history["order"]:
        assignment.check_scope(tasks[name], scope)
        if "baseline" in tasks[name]:
            baseline = tasks[name]["baseline"]
            require(
                tasks[name]["areas"]
                and isinstance(baseline, list)
                and baseline == sorted(baseline),
                "Invalid original inputs",
            )
            paths(baseline)
            history["tasks"][name]["baseline"] = baseline

    expected = {0: dict(run=run, seq=0, tasks=len(steps))}
    acknowledgments = {}
    previous = {}
    rows = db.execute("SELECT seq,task,body,acked FROM events WHERE run=? ORDER BY seq", (run,))
    for seq, name, raw, acked in rows:
        require(
            type(seq) is int and seq == history["seq"] + 1 and acked in (0, 1),
            "Invalid event sequence or acknowledgment",
        )
        expected[seq] = result = replay(history, run, name, record(raw), tasks[name])
        if previous.get(name) in acknowledgments:
            acknowledgments[previous[name]] = seq - 1
        previous[name] = seq
        if result["recipient"] is None:
            require(acked, "Invalid terminal delivery")
        elif acked:
            acknowledgments[seq] = state["seq"]
    # A pending worker claim is transient. It changes no workflow revision.
    for name, saved in tasks.items():
        if "dispatch" in saved:
            t = history["tasks"][name]
            assignment.validate_dispatch(t, saved["dispatch"])
            t["dispatch"] = saved["dispatch"]
    require(encode(state) == encode(history), "Run and events disagree")

    missing = unscoped(history)
    for request, digest, raw in db.execute(
        "SELECT id,hash,result FROM requests WHERE run=?", (run,)
    ):
        token(request)
        sha(digest)
        result = record(raw)
        if "unscoped" in result:
            require(result.pop("unscoped") == missing, "Invalid scope warning")
        seq = result["seq"]
        require(type(seq) is int and result["run"] == run, "Invalid request")
        if "acknowledged" in result:
            event = result["acknowledged"]
            require(
                set(result) == {"run", "seq", "acknowledged"}
                and type(event) is int
                and event <= seq <= acknowledgments.pop(event),
                "Invalid acknowledgment",
            )
        else:
            require(encode(result) == encode(expected.pop(seq)), "Receipt mismatch")
    require(not expected and not acknowledgments, "Incomplete request history")


def replay_history(db, *, scope=None, version=None):
    if version is None:
        version = db.execute("PRAGMA user_version").fetchone()[0]
    for table in ("requests", "events"):
        orphan = db.execute(
            f"SELECT 1 FROM {table} LEFT JOIN runs ON runs.id={table}.run WHERE runs.id IS NULL LIMIT 1"
        ).fetchone()
        require(not orphan, "Unknown run in history")
    try:
        for run, body in db.execute("SELECT id,body FROM runs"):
            check_run(db, token(run), body, scope, version=version)
        if has_deliveries(db):
            for row in db.execute("SELECT run,id,hash,body FROM deliveries"):
                from .delivery import replay_delivery

                packet = replay_delivery(*row)
                assignment.check_scope(packet, scope)
    except (KeyError, TypeError, RecursionError, ValueError, AttributeError) as err:
        raise ValueError("Invalid or inconsistent ledger history") from err


def validate_history(db):
    """Run all checks, including full replay, on an existing ledger."""
    verify(db, replay_all=True)

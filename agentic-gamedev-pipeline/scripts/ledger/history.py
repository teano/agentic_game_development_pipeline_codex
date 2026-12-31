"""Verify the old journal in a private copy without opening product files."""

import json
import re

from .workflow import ROUTES, build_plan, item, short, token, unique_fields
from .workspace import encode, fingerprint, normalize, require


def record(raw):
    require(isinstance(raw, str), "Expected text in legacy record")
    value = json.loads(raw, object_pairs_hook=unique_fields)
    require(isinstance(value, dict), "Expected an object in legacy record")
    encode(value).encode()  # Reject non-finite numbers and invalid Unicode.
    return value


def sha(value):
    require(isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value), "Invalid legacy hash")


def manifest(files):
    require(isinstance(files, dict) and len(files) <= 500, "Invalid legacy manifest")
    for path, digest in files.items():
        normalize(path)
        sha(digest)
    return files


def check_run(db, run, body):
    state = record(body)
    tasks = state["tasks"]
    steps = [
        dict(id=name, **{k: tasks[name][k] for k in ("goal", "after", "checks", "areas")})
        for name in state["order"]
    ]
    # Reuse the plan validator but never require historical files to be current.
    history = build_plan(None, state["approval"], steps)
    history["plan"] = manifest(state["plan"])
    require(len(history["plan"]) <= 1, "Invalid legacy plan")
    expected = {0: dict(run=run, seq=0, tasks=len(steps))}
    acknowledgments = set()
    rows = db.execute("SELECT seq,task,body,acked FROM events WHERE run=? ORDER BY seq", (run,))
    for seq, name, raw, acked in rows:
        event = record(raw)
        t = history["tasks"][name]
        action = event["action"]
        require(seq == history["seq"] + 1 and acked in (0, 1), "Invalid legacy event")
        history["seq"] = seq
        actor = {
            "begin": "dev", "submit": "dev", "retest": "dev", "review": "qa",
            "return": "owner", "recover": "owner", "accept": "owner",
        }[action]
        require(event["actor"] == actor and event["phase"] in ROUTES, "Invalid legacy role or phase")
        if action == "recover" or (action == "return" and t["phase"] == "ACCEPTED"):
            t["generation"] += 1
        if action == "recover":
            t["recovery"] = short(event["recovery"])
        if action == "submit":
            t["files"] = manifest(event["inputs"])
            require(t["files"], "Missing legacy candidate")
            t["candidate"] = fingerprint(t["files"])
        if action in ("submit", "retest"):
            t["proof"] = {}
            t["attempt"] += 1
            t["trial"] = fingerprint([run, name, t["candidate"], t["attempt"]])
        if action == "review":
            t["proof"] = event["checks"]
            require(isinstance(t["proof"], dict) and t["proof"], "Missing legacy checks")
            for key, proof in t["proof"].items():
                require(key in t["checks"], "Unknown legacy check")
                status = proof["status"]
                require(status in ("PASS", "FAIL", "BLOCKED", "NOT_RUN"), "Invalid legacy verdict")
                short(proof["observation"])
                require(manifest(proof["files"]) or status in ("BLOCKED", "NOT_RUN"), "Missing proof")
        if event["note"] != "":
            short(event["note"])
        t.update(phase=event["phase"], rev=t["rev"] + 1, note=event["note"])
        result = item(history, name)
        require(all(event[k] == v for k, v in dict(result, seq=seq).items()), "Legacy event mismatch")
        expected[seq] = dict(result, run=run, seq=seq)
        if result["recipient"] is None:
            require(acked, "Invalid terminal delivery")
        elif acked:
            acknowledgments.add(seq)
    require(encode(state) == encode(history), "Legacy run and events disagree")

    for request, digest, raw in db.execute("SELECT id,hash,result FROM requests WHERE run=?", (run,)):
        token(request)
        sha(digest)
        result = record(raw)
        seq = result["seq"]
        require(type(seq) is int and result["run"] == run, "Invalid legacy request")
        if "acknowledged" in result:
            event = result["acknowledged"]
            require(type(event) is int and event <= seq <= history["seq"], "Invalid acknowledgment")
            acknowledgments.remove(event)
        else:
            require(encode(result) == encode(expected.pop(seq)), "Legacy receipt mismatch")
    require(not expected and not acknowledgments, "Incomplete legacy request history")


def validate_history(db):
    for table in ("requests", "events"):
        orphan = db.execute(
            f"SELECT 1 FROM {table} LEFT JOIN runs ON runs.id={table}.run WHERE runs.id IS NULL LIMIT 1"
        ).fetchone()
        require(not orphan, "Unknown legacy run in history")
    try:
        for run, body in db.execute("SELECT id,body FROM runs"):
            check_run(db, token(run), body)
    except (KeyError, TypeError, RecursionError, ValueError) as err:
        raise ValueError("Invalid or inconsistent legacy history") from err

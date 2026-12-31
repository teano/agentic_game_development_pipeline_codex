"""Opt-in structured observations. Bind them to the task, never to a caller's projection."""

import json
from collections import defaultdict

from . import assignment
from .proof import facts_sha
from .workspace import encode, fingerprint, normalize, require

_ROLES = ("primary", "review")


def configure(t, entry, ws=None):
    """Reuse the suite's ordered, typed expectation, also for non-runner receipts."""
    from .history import paths
    from .workflow import token

    if "contracts" not in entry:
        return
    specs = entry["contracts"]
    require(
        isinstance(specs, dict) and specs and specs.keys() <= set(t["checks"]),
        "Declare contracts only for required checks",
    )
    roles, plans = {}, {}
    for key, spec in specs.items():
        fields = {"primary", "review", "reviewer"}
        if key not in t.get("suites", {}):
            fields |= {"cases", "expected"}
        require(isinstance(spec, dict) and spec.keys() == fields, "Invalid source contract")
        reviewer = token(spec["reviewer"])
        require(reviewer.casefold() not in ("dev", "owner"), "Expected independent reviewer")
        for role in _ROLES:
            path = normalize(spec[role])
            require(path == spec[role] and (ws is None or ws.allows(path)), "Invalid source path")
            purpose = (role, reviewer if role == "review" else None)
            require(
                roles.setdefault(path, purpose) == purpose,
                "Separate primary and independent review files by role and reviewer",
            )
        if "cases" in spec:
            plans[key] = {k: spec[k] for k in ("cases", "expected")}
    paths(roles)
    if plans:
        assignment.configure(dict(checks=t["checks"]), dict(suites=plans))
    t["contracts"] = specs


def _problem(row, message, *, missing=False):
    row["errors"].append(message)
    if row["status"] != "STOP":
        row["status"] = "UNKNOWN" if missing else "STOP"


def _unreadable(row, path, exc):
    missing = isinstance(exc, OSError)
    detail = type(exc).__name__ if missing else str(exc)
    _problem(row, f"{path}: {detail}", missing=missing)


def _document(ws, path, keys, rows, role, identity):
    from .history import sha as validate_sha
    from .workflow import unique_fields

    is_review = role == "review"
    try:
        sha, raw = ws.read_digest(path, receipt=True)
        for key in keys:
            rows[key]["files"][path] = sha
        doc = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_fields)
        encode(doc).encode()  # Reject non-finite numbers and unpaired surrogates.
        require(isinstance(doc, dict), "Expected JSON object")
        fields = dict(identity)
        if is_review:
            if "note" in doc:
                require(isinstance(doc.pop("note"), str), "Invalid review note")
            fields.update(reviewer=rows[keys[0]]["reviewer"], result="approve")
            if doc.get("result") in ("approve", "reject"):
                for key in keys:
                    rows[key]["result"] = doc["result"]
        results = doc.pop("results", None)
        require(isinstance(results, dict), "Missing results object")
        issues = [f"invalid {k}" for k, v in fields.items() if encode(doc.get(k)) != encode(v)]
        if doc.keys() != fields.keys():
            issues.append("unexpected or missing fields")
        if results.keys() != set(keys):
            issues.append("wrong check set")
        if issues:
            for key in keys:
                _problem(rows[key], f"{path}: {', '.join(issues)}")
    except (ValueError, RecursionError, OSError) as exc:
        for key in keys:
            _unreadable(rows[key], path, exc)
        return
    for key in keys:
        row, result = rows[key], results.get(key)
        required = {"cases", "actual", "primary_sha"} if is_review else {"cases", "actual"}
        if not isinstance(result, dict) or result.keys() != required:
            _problem(row, f"{path}: invalid result fields")
            continue
        if result["cases"] != row["cases"]:
            _problem(row, f"{path}: missing, reordered or foreign cases")
        actual = result["actual"]
        if isinstance(actual, list) and all(type(v) in (str, bool, int, float) for v in actual):
            row["findings" if is_review else "actual"] = actual
        if encode(actual) != encode(row["expected"]):
            _problem(row, f"{path}: observed values or types differ from plan")
        if is_review:
            try:
                validate_sha(result["primary_sha"])
            except ValueError:
                _problem(row, f"{path}: invalid primary_sha")
            primary_sha = row["files"].get(row["primary"])
            if primary_sha and result["primary_sha"] != primary_sha:
                _problem(row, f"{path}: reviewed primary changed")


def _value(values):
    return values[0] if len(values) == 1 else values


def _receipt(ws, t, key, row):
    from .workflow import validate_receipt

    proof = t["proof"].get(key, {})
    status = proof.get("status", "NOT_RUN")
    if "machine" not in proof:
        _problem(row, f"Missing machine facts: {status}", missing=status == "NOT_RUN")
        return
    path = next(iter(proof["files"]))
    row.update(receipt=path, machine=proof["machine"])
    if status != "PASS":
        _problem(row, f"{path}: {status}")
    try:
        machine, _ = validate_receipt(
            ws, proof["files"], t["candidate"], key, status, t["trial"], t
        )
        require(encode(machine) == encode(proof["machine"]), "Receipt differs from recorded facts")
        require(
            encode(machine["actual"]) == encode(_value(row["expected"])),
            "Machine actual differs from plan",
        )
    except (OSError, ValueError) as exc:
        _unreadable(row, path, exc)


def inspect(ws, run, name, t):
    """Read each shared document once. Never truncate checks to the card preview."""
    rows = {}
    groups = {role: defaultdict(list) for role in _ROLES}
    for key in t["checks"]:
        spec = t.get("contracts", {}).get(key)
        if spec is None:
            continue
        plan = t.get("suites", {}).get(key, spec)
        rows[key] = dict(**(spec | plan), status="OK", files={}, errors=[])
        for role in _ROLES:
            groups[role][spec[role]].append(key)
    if not rows:
        return rows
    identity = dict(
        run=run, task=name, generation=t["generation"], candidate=t["candidate"],
        assignment=t.get("assignment"), trial=t.get("trial"),
    )
    for role, files in groups.items():
        if role == "review":
            identity["proof_sha"] = t.get("proof_sha") or fingerprint(t["proof"])
        for path, keys in files.items():
            _document(ws, path, keys, rows, role, identity)
    for key, row in rows.items():
        _receipt(ws, t, key, row)
        if row["files"].keys() & t["files"].keys():
            _problem(row, "Candidate cannot be independent evidence")
        if t["phase"] not in ("HOLD", "ACCEPTED"):
            _problem(row, "Awaiting complete QA proof", missing=True)
        if "basis" in t and any(t["basis"].get(p) != h for p, h in row["files"].items()):
            _problem(row, "Source differs from decision basis")
        if row["status"] == "OK":
            row["report"] = dict(
                id=key,
                reviewer=row["reviewer"],
                source=f"Independent review of results/{key}",
                sources=list(row["files"]),
                facts_sha=facts_sha(
                    _value(row["expected"]), _value(row["actual"]), row["cases"],
                    trial=t["trial"], check=key,
                ),
            )
    return rows


def validate_confirmation(t):
    """Replay only the immutable metadata. Do not reopen historical inputs."""
    for key, spec in t.get("contracts", {}).items():
        proof = t["proof"][key]
        report = proof.get("confirmed", {})
        require(
            "machine" in proof
            and report.get("reviewer") == spec["reviewer"]
            and {spec["primary"], spec["review"]} <= set(report.get("sources", [])),
            f"Missing contracted sources or reviewer for {key}",
        )


def enforce(ws, run, name, t):
    for key, row in inspect(ws, run, name, t).items():
        require(row["status"] == "OK", f"Invalid sources for {key}: {row['errors']}")
        require(
            row["report"]["facts_sha"] == t["proof"][key]["confirmed"]["facts_sha"],
            f"Independent facts differ for {key}",
        )

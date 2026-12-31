"""Check facts in a receipt. Manual verdicts require an independent source review."""

from .workspace import encode, require

COUNTS = {"total", "failed"}
PAIR = {"expected", "actual"}


def mismatches(pair, total):
    """Compare exact values. Floating point measurements use decimal strings."""
    expected, actual = pair["expected"], pair["actual"]
    if total == 1:
        expected, actual = [expected], [actual]
    require(
        isinstance(expected, list)
        and isinstance(actual, list)
        and len(expected) == len(actual) == total,
        "Expected one expected/actual value per test",
    )
    failed = 0
    for a, b in zip(expected, actual):
        require(
            type(a) is type(b)
            and (type(a) in (bool, int) or isinstance(a, str) and a.strip() and b.strip()),
            "Use matching types for expected/actual: integers, booleans or nonempty strings",
        )
        failed += a != b
    return failed


def machine_result(facts, status):
    require(
        isinstance(facts, dict)
        and set(facts) in (COUNTS, COUNTS | PAIR, COUNTS | PAIR | {"assignment", "cases"}),
        "Expected total and failed, optionally with both expected and actual",
    )
    total, failed = facts["total"], facts["failed"]
    require(
        type(total) is int
        and type(failed) is int
        and total > 0
        and 0 <= failed <= total
        and status == ("FAIL" if failed else "PASS"),
        "Incomplete or inconsistent test receipt",
    )
    if "expected" in facts:
        require(mismatches(facts, total) == failed, "Receipt values disagree with failure count")
    return f"{total - failed}/{total} passed"


def check_observation(supplied, facts):
    fields = PAIR if "expected" in facts else COUNTS
    require(
        isinstance(supplied, dict)
        and set(supplied) == fields
        and encode(supplied) == encode({k: facts[k] for k in fields}),
        "Omit machine observation or supply the exact structured receipt values. "
        "Put free text in review note",
    )


def validate_record(proof):
    """Validate a review event without reopening historical files."""
    base = {"status", "files", "observation"}
    status = proof["status"]
    if "machine" in proof:
        require(
            set(proof) == base | {"machine"}
            and len(proof["files"]) == 1
            and next(iter(proof["files"])).lower().endswith(".json")
            and proof["observation"] == machine_result(proof["machine"], status),
            "Inconsistent machine observation",
        )
    elif "manual" in proof:
        pair = proof["manual"]
        require(
            set(proof) == base | {"manual"}
            and status in ("PASS", "FAIL")
            and not any(p.lower().endswith(".json") for p in proof["files"])
            and isinstance(pair, dict)
            and set(pair) == PAIR
            and mismatches(pair, 1) == int(status == "FAIL"),
            "Manual verdict disagrees with expected/actual",
        )
    else:
        require(set(proof) == base, "Unexpected review fields")


def confirm_manual(t, reports):
    """Owner records the independent findings, pinned to this trial and evidence."""
    from .workflow import short, token

    pending = {k: p for k, p in t["proof"].items() if "manual" in p and p["status"] == "PASS"}
    if reports is None and not pending:
        return {}
    require(
        isinstance(reports, list) and len(reports) == len(pending),
        "Record one independent source review per manual PASS in accept reports",
    )
    confirmed = {}
    for entry in reports:
        require(
            isinstance(entry, dict)
            and set(entry) == {"id", "trial", "files", "actual", "source", "reviewer"},
            "Expected check id, trial, evidence hashes, actual, source and independent reviewer",
        )
        key = token(entry["id"])
        require(key in pending and key not in confirmed, "Unknown or duplicate manual confirmation")
        proof = pending[key]
        require(
            entry["trial"] == t["trial"]
            and entry["files"] == proof["files"]
            and encode(entry["actual"]) == encode(proof["manual"]["actual"])
            and short(entry["reviewer"]).casefold() not in ("owner", "dev")
            and short(entry["source"]),
            "Independent review missing or disagrees with the trial, evidence or actual result",
        )
        confirmed[key] = {k: v for k, v in entry.items() if k != "id"}
    for key, finding in confirmed.items():
        pending[key]["confirmed"] = finding
    return confirmed

"""Check facts in a receipt. Acceptance requires independent source review."""

from .workspace import encode, fingerprint, require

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


def facts_sha(expected, actual, cases=None, *, trial, check):
    """Fingerprint independently read, ordered facts in the receipt's scalar/list format."""
    from .history import sha
    from .workflow import token

    sha(trial)
    total = len(expected) if isinstance(expected, list) else 1
    facts = dict(id=token(check), trial=trial, total=total, expected=expected, actual=actual)
    require(total > 0, "Empty set of facts")
    mismatches(facts, total)
    if cases is not None:
        require(
            isinstance(cases, list)
            and len(cases) == total
            and len({token(case) for case in cases}) == total,
            "Expected one unique case ID per result",
        )
        facts["cases"] = cases
    return fingerprint(facts)


def confirm_decision(t, reports, basis, proof_sha):
    """Check all independent findings against the unmodified HOLD record."""
    require(proof_sha == fingerprint(t["proof"]), "Missing or stale proof_sha")
    require(basis, "Missing decision basis")
    receipts = {
        sha
        for proof in t["proof"].values()
        if "machine" in proof
        for sha in proof["files"].values()
    }
    require(
        not receipts.intersection(basis.values()), "Machine receipt is not independent evidence"
    )
    require(not t["files"].keys() & basis.keys(), "Candidate is not independent evidence")
    confirmed = _confirm(t, reports, t["checks"], basis)
    t.update(basis=basis, proof_sha=proof_sha)
    if "contracts" in t:
        from . import sources

        sources.validate_confirmation(t)
    return confirmed


def confirm_legacy(t, reports):
    """Only historical acceptances could omit independent machine findings and sources."""
    pending = {k for k, p in t["proof"].items() if "manual" in p and p["status"] == "PASS"}
    return _confirm(t, reports, pending, None)


def _confirm(t, reports, pending, basis):
    from .workflow import listed, short, token

    require(
        isinstance(reports, list) and len(reports) == len(pending),
        "Record one independent source review per check",
    )
    confirmed = {}
    used = set()
    for entry in reports:
        fields = {"id", "reviewer", "source"}
        require(isinstance(entry, dict) and fields <= entry.keys(), "Missing independent source")
        key = token(entry["id"])
        require(key in pending and key not in confirmed, "Unknown or duplicate confirmation")
        proof = t["proof"][key]
        require(
            short(entry["reviewer"]).casefold() not in ("owner", "dev") and short(entry["source"]),
            "Expected independent reviewer and source",
        )
        if basis is not None:
            fields.add("sources")
            sources = listed(entry.get("sources"))
            require(
                all(isinstance(p, str) and p in basis for p in sources)
                and len(set(sources)) == len(sources),
                "Use unique paths from the decision basis for each check",
            )
            used.update(sources)
            if "manual" in proof:
                require(
                    proof["files"].keys() <= set(sources)
                    and all(basis[p] == sha for p, sha in proof["files"].items()),
                    "Include every reviewed primary file in the decision basis",
                )
        if "machine" in proof:
            facts = proof["machine"]
            require(PAIR <= facts.keys(), "Return for retest with per-case facts")
            require(
                set(entry) == fields | {"facts_sha"}
                and entry["facts_sha"]
                == facts_sha(
                    facts["expected"],
                    facts["actual"],
                    facts.get("cases"),
                    trial=t["trial"],
                    check=key,
                ),
                "Independent review missing or disagrees with machine facts",
            )
        else:
            require(
                "manual" in proof
                and set(entry) == fields | {"trial", "files", "actual"}
                and entry["trial"] == t["trial"]
                and entry["files"] == proof["files"]
                and encode(entry["actual"]) == encode(proof["manual"]["actual"]),
                "Independent review missing or disagrees with the trial, evidence or actual result",
            )
        confirmed[key] = {k: v for k, v in entry.items() if k != "id"}
    if basis is not None:
        require(used == basis.keys(), "Assign every decision basis file to a check")
    for key, finding in confirmed.items():
        t["proof"][key]["confirmed"] = finding
    return confirmed

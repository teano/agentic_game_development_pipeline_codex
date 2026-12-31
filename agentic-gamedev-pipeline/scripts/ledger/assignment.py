"""Bind QA to a checkout, task revision and optionally a predeclared suite."""

import secrets
from contextlib import contextmanager

from . import authority
from .workspace import encode, fingerprint, require


def configure(t, entry):
    from .workflow import token

    if "suites" not in entry:
        return
    suites = entry["suites"]
    require(
        isinstance(suites, dict) and suites and suites.keys() <= set(t["checks"]),
        "Declare suites only for required checks",
    )
    for check, suite in suites.items():
        require(
            isinstance(suite, dict) and set(suite) == {"cases", "expected"},
            "A suite needs ordered cases and expected values",
        )
        cases, expected = suite["cases"], suite["expected"]
        require(
            isinstance(cases, list)
            and 1 <= len(cases) <= 10000
            and len({token(k) for k in cases}) == len(cases)
            and isinstance(expected, list)
            and len(expected) == len(cases)
            and all(type(v) in (bool, int) or isinstance(v, str) and v.strip() for v in expected),
            "Use unique case IDs and one integer, boolean or nonempty string per case",
        )
        # Check that even a passing result can be represented within the file limit.
        value = expected[0] if len(cases) == 1 else expected
        sample = dict(
            id=check,
            candidate="0" * 64,
            trial="0" * 64,
            assignment="0" * 64,
            cases=cases,
            expected=value,
            actual=value,
            total=len(cases),
            failed=0,
            completed=True,
        )
        require(len(encode(sample).encode()) <= 1048576, "Suite cannot fit in a machine receipt")
    t["suites"] = suites


def fields(t):
    return {"assignment": t["assignment"]} if "assignment" in t else {}


def reviewed(t):
    return dict(reviewed_assignment=t.get("assignment", ""), reviewed_trial=t.get("trial", ""))


def issue(ws, run, name, t, action, previous):
    """Also used offline with the stored checkout key and per-task random seed."""
    t.pop("dispatch", None)
    if "authority" in t and action in ("review", "accept"):
        # A retest can replace proof and a return can clear the basis. Neither
        # makes former private evidence available to another task in this run.
        protected = set(t.get("prior_paths", ()))
        protected.update(t.get("basis", {}))
        for report in t["proof"].values():
            protected.update(report["files"])
        t["prior_paths"] = sorted(protected)
    if action == "recover" and previous in ("QA", "HOLD") and t["phase"] != "REPAIR":
        t.update(phase="QA", proof={})
    elif t["phase"] != "QA":
        return
    elif action == "review":
        # Keep diagnostics visible. PASS entries remain in the original event.
        t["proof"] = {k: v for k, v in t["proof"].items() if v["status"] != "PASS"}
    if ws is not None:
        t.setdefault("seed", secrets.token_hex(32))
        require(t.setdefault("scope", ws.key) == ws.key, "Different assignment checkout")
    t["assignment"] = fingerprint(
        [
            t["scope"],
            t["seed"],
            run,
            name,
            t["generation"],
            t["rev"],
            t["attempt"],
            t["candidate"],
            t["checks"],
            t.get("suites"),
            *[t[k] for k in ("contracts", "authority") if k in t],
        ]
    )
    t["trial"] = fingerprint(["trial", t["assignment"]])


def check_scope(t, scope):
    if scope is not None and "scope" in t:
        require(t["scope"] == scope, "Different assignment checkout")


def verify_receipt(ws, t, key, obj):
    if ws is not None:
        check_scope(t, ws.key)
    suite = t.get("suites", {}).get(key) or t.get("contracts", {}).get(key)
    if not suite:
        require("cases" not in obj and "assignment" not in obj, "Undeclared suite")
        return
    expected = suite["expected"]
    require(
        obj.get("assignment") == t["assignment"]
        and obj.get("cases") == suite["cases"]
        and obj.get("total") == len(expected)
        and encode(obj.get("expected")) == encode(expected[0] if len(expected) == 1 else expected),
        "Wrong assignment, missing cases or changed expectations",
    )


def guard(t, action, reports):
    if action in ("review", "accept") and t["phase"] in ("QA", "HOLD"):
        require(
            "assignment" in t,
            "Legacy generation has no assignment. Owner must recover before QA",
        )
    if action == "review" and "dispatch" in t:
        pins = t["dispatch"].get("pins")
        require(pins, "Unfinished QA dispatch. Complete it or recover")
        require(
            isinstance(reports, list)
            and all(isinstance(r, dict) and isinstance(r.get("id"), str) for r in reports)
            and pins.keys() <= {r["id"] for r in reports},
            "Missing sealed QA results",
        )


def verify_report(t, key, report, record, allowed):
    if key in t.get("contracts", {}) and report["status"] in ("PASS", "FAIL"):
        require("machine" in record, "Structured sources require a machine receipt")
    if key not in t.get("suites", {}):
        return
    pin = t.get("dispatch", {}).get("pins", {}).get(key)
    if report["status"] not in ("PASS", "FAIL"):
        require(pin is None or pin == [report["status"]], "Changed QA status")
        return
    allowed.add("sha256")
    require(
        "machine" in record
        and report.get("sha256") == next(iter(record["files"].values()))
        and pin == [report["status"], report["sha256"]],
        "Missing trusted QA result or changed receipt",
    )


def _snapshot(ws, state, run, task):
    from .current import Audit
    from .workflow import summary

    t = state["tasks"].get(task)
    require(t and t["phase"] == "QA" and t.get("scope") == ws.key, "No current QA assignment")
    if "authority" in t:
        pin = authority.enforce(ws, run, task, t, "stage", t["assignment"])
        if "dispatch" in t:
            require(t["dispatch"]["permit"] == pin, "QA authority changed. Recover first")
    audit = Audit(ws, state, summary, [task], run=run)
    require(task not in audit.affected and not audit.blocked[task], "Stale or blocked assignment")
    keys = ("rev", "generation", "assignment", "candidate", "trial", "attempt", "checks", "files")
    return dict(run=run, task=task, suites=t.get("suites", {}), **{k: t[k] for k in keys})


def snapshot(ws, run, task):
    from .workflow import load

    with ws.connect() as db:
        return _snapshot(ws, load(db, run), run, task)


def validate_dispatch(t, dispatch):
    from .history import sha

    fields = {"assignment", "ticket"}
    if "authority" in t:
        fields.add("permit")
    require(
        t["phase"] == "QA"
        and "suites" in t
        and isinstance(dispatch, dict)
        and set(dispatch) in (fields, fields | {"pins"})
        and dispatch["assignment"] == t["assignment"],
        "Invalid QA dispatch",
    )
    sha(dispatch["ticket"])
    if "authority" in t:
        sha(dispatch["permit"])
    if "pins" in dispatch:
        pins = dispatch["pins"]
        require(
            isinstance(pins, dict) and pins.keys() == t["suites"].keys(),
            "Return each assigned suite exactly once",
        )
        for value in pins.values():
            if value not in (["BLOCKED"], ["NOT_RUN"]):
                require(
                    isinstance(value, list) and len(value) == 2 and value[0] in ("PASS", "FAIL"),
                    "Invalid QA result",
                )
                sha(value[1])


@contextmanager
def hold_current(ws, job, ticket, action):
    """Keep the live provider's hold through one transfer, never through worker execution."""
    from .workflow import load

    run, name = job["run"], job["task"]
    with ws.connect(write=hasattr(ws, "authority_guard")) as db:
        state = load(db, run)
        t = state["tasks"].get(name)
        require(
            t and t["phase"] == "QA" and t.get("assignment") == job["assignment"],
            "QA assignment changed",
        )
        expected = dict(assignment=job["assignment"], ticket=ticket)
        if "authority" in t:
            expected["permit"] = authority.enforce(ws, run, name, t, action, job["assignment"])
        authority.check_paths(ws, run, state, authority.paths(t), exclude=name)
        if ticket is None:
            require("dispatch" not in t, "Assignment already issued. Recover before reissuing")
        else:
            require(t.get("dispatch") == expected, "QA assignment changed or ticket expired")
        yield


def ensure_current(ws, job, ticket, action):
    with hold_current(ws, job, ticket, action):
        pass


def _dispatch(ws, job, ticket, reports):
    from .workflow import load

    run, name = job["run"], job["task"]
    with ws.connect(True, transition=True) as db:
        state = load(db, run)
        require(encode(job) == encode(_snapshot(ws, state, run, name)), "Obsolete QA assignment")
        t = state["tasks"][name]
        dispatch = dict(assignment=t["assignment"], ticket=ticket)
        if "authority" in t:
            action = "claim" if reports is None else "pin"
            dispatch["permit"] = authority.enforce(ws, run, name, t, action, job["assignment"])
        if reports is None:
            require("dispatch" not in t, "Assignment already issued. Recover before reissuing")
        else:
            require(t.get("dispatch") == dispatch, "Wrong, unclaimed or completed QA ticket")
            pins = {}
            for r in reports:
                require(isinstance(r, dict) and isinstance(r.get("id"), str), "Invalid QA report")
                key, status = r["id"], r.get("status")
                require(key not in pins, "Duplicate QA receipt")
                pins[key] = [status, r.get("sha256")] if status in ("PASS", "FAIL") else [status]
            dispatch["pins"] = pins
        validate_dispatch(t, dispatch)
        t["dispatch"] = dispatch
        db.execute("UPDATE runs SET body=? WHERE id=?", (encode(state), run))


def claim(ws, job, ticket):
    """Reserve this assignment once before launching trusted adapters."""
    _dispatch(ws, job, ticket, None)


def seal(ws, job, ticket, reports):
    """Pin original result hashes before delivery. Only the dispatcher calls this."""
    require(isinstance(reports, list), "Expected QA reports")
    _dispatch(ws, job, ticket, reports)

"""Recheck the live inputs and proof of each relevant predecessor once per operation."""

from . import authority
from .assignment import check_scope
from .manifest import complete, shared_conflict
from .workspace import Rejected


def unscoped(state):
    return [name for name in state["order"] if "baseline" not in state["tasks"][name]]


def valid(ws, files):
    try:
        # A case-only rename changes the candidate even if Windows still opens the old path.
        return all(ws.hash_file(p) == v for p, v in files.items())
    except ws.input_errors:
        return False


def current(ws, task):
    if not task["candidate"]:
        return False
    try:
        complete(ws, task, task["files"])
    except ws.input_errors:
        return False
    return valid(ws, task["files"])


def legacy_hold(task):
    return task["phase"] == "HOLD" and any(
        "manual" not in proof and "expected" not in proof.get("machine", {})
        for proof in task["proof"].values()
    )


def needed(state, targets):
    """Expand selected tasks to include every prerequisite, in one topological pass."""
    names = set(targets)
    for name in reversed(state["order"]):
        if name in names:
            names.update(state["tasks"][name]["after"])
    return names


class Audit:
    """Topological plan order also bounds this scan for diamond-shaped graphs."""

    def __init__(self, ws, state, summary, targets=None, detail_for=None, *, run):
        self.run = run
        self.permissions = {}
        tasks = state["tasks"]
        guarded = any("authority" in t for t in tasks.values())
        order = state["order"]
        if targets is not None:
            selected = needed(state, targets)
            order = [name for name in order if name in selected]
        self.plan_current = valid(ws, state["plan"])
        self.inputs = {}
        self.basis = {}
        self.checks = {}
        self.stale = []
        self.affected = []
        self.blocked = {}
        self.legacy = set()
        self.legacy_acceptances = [
            name
            for name in order
            if tasks[name]["phase"] == "ACCEPTED" and "proof_sha" not in tasks[name]
        ]
        self.unscoped = unscoped(state)
        self.invalid_suppliers = set(self.legacy_acceptances)
        roots = {}
        for name in order:
            task = tasks[name]
            check_scope(task, ws.key)
            if legacy_hold(task):
                self.legacy.add(name)
            access = proceed = True
            if "authority" in task:
                access, proceed = authority.permissions(ws, run, name, task)
            if guarded and access:
                try:
                    authority.check_paths(ws, run, state, authority.paths(task), exclude=name)
                except Rejected:
                    access = proceed = False
            if not access or "authority" in task:
                self.permissions[name] = dict(access=access, authority_current=proceed)
                if access:
                    self.permissions[name].update(authority.identity(ws, run, name))
            self.inputs[name] = access and current(ws, task)
            self.basis[name] = access and valid(ws, task.get("basis", {}))
            self.checks[name] = (
                summary(ws, task, detail=name == detail_for)
                if access else dict.fromkeys(task["checks"], "UNAVAILABLE")
            )
            causes = set()
            blocked = []
            for parent in task["after"]:
                causes.update(roots[parent])
                if tasks[parent]["phase"] != "ACCEPTED":
                    blocked.append(parent)
            self.blocked[name] = list(dict.fromkeys(blocked + sorted(causes)))
            statuses = {
                v["status"] if isinstance(v, dict) else v for v in self.checks[name].values()
            }
            if not proceed or task["phase"] in ("QA", "HOLD", "ACCEPTED") and (
                not self.inputs[name]
                or not self.basis[name]
                or "STALE" in statuses
                or task["phase"] == "ACCEPTED"
                and statuses != {"PASS"}
                or task["phase"] in ("QA", "HOLD")
                and shared_conflict(state, task["files"])
            ):
                self.stale.append(name)
                causes.add(name)
            if task["phase"] == "ACCEPTED" and "baseline" not in task:
                self.invalid_suppliers.add(name)
            if name in self.invalid_suppliers:
                causes.add(name)
            roots[name] = causes
            if causes or not self.plan_current:
                self.affected.append(name)
        self.ready = (
            targets is None
            and bool(order)
            and not self.affected
            and not self.unscoped
            and all(tasks[name]["phase"] == "ACCEPTED" for name in order)
        )

    def status(self):
        return dict(
            ready=self.ready,
            legacy_acceptances=self.legacy_acceptances,
            plan_current=self.plan_current,
            unscoped=self.unscoped,
            stale=self.stale,
            affected=self.affected,
        )

    def redact(self, row):
        """Retain routing and reconciliation IDs only, including for historical events."""
        if not self.permissions.get(row.get("task"), {}).get("access", True):
            visible = {
                "run", "task", "seq", "rev", "generation", "phase", "recipient",
                "acknowledged", "current",
            }
            for key in row.keys() - visible:
                del row[key]
            row["access"] = False

    def annotate(self, row):
        name = row["task"]
        self.redact(row)
        row.update(self.permissions.get(name, {}))
        row.update(
            blocked_by=self.blocked[name],
            stale=name in self.stale,
            affected=name in self.affected,
        )
        if name in self.legacy_acceptances:
            row["legacy_acceptance"] = True
        if not row.get("authority_current", True):
            row["next"] = "reconcile authority and external outcome"
        elif self.invalid_suppliers.intersection(row["blocked_by"]):
            row["next"] = "recheck legacy prerequisites or start a new authorized run with areas"
        elif row["blocked_by"]:
            row["next"] = "reconcile prerequisites"
        elif name in self.invalid_suppliers:
            row["next"] = "return for retest if scoped and unused, otherwise new authorized run"
        elif self.plan_current and name in self.legacy:
            row["next"] = "return for retest and new review of legacy proof"
        elif not self.plan_current or row["stale"]:
            row["next"] = "reconcile changed plan, inputs or evidence"
        elif row["phase"] in ("QA", "HOLD") and "assignment" not in row:
            row["next"] = "owner recover to issue a fresh QA assignment"

"""Recheck the live inputs and proof of each relevant predecessor once per operation."""

from .manifest import complete, shared_conflict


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
        "machine" not in proof and "manual" not in proof for proof in task["proof"].values()
    )


class Audit:
    """Topological plan order also bounds this scan for diamond-shaped graphs."""

    def __init__(self, ws, state, summary, targets=None, detail_for=None):
        tasks = state["tasks"]
        order = state["order"]
        if targets is not None:
            needed = set(targets)
            for name in reversed(order):
                if name in needed:
                    needed.update(tasks[name]["after"])
            order = [name for name in order if name in needed]
        self.plan_current = valid(ws, state["plan"])
        self.inputs = {}
        self.basis = {}
        self.checks = {}
        self.stale = []
        self.affected = []
        self.blocked = {}
        self.legacy = set()
        self.unscoped = unscoped(state)
        roots = {}
        for name in order:
            task = tasks[name]
            if legacy_hold(task):
                self.legacy.add(name)
            self.inputs[name] = current(ws, task)
            self.basis[name] = valid(ws, task.get("basis", {}))
            self.checks[name] = summary(ws, task, detail=name == detail_for)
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
            if task["phase"] in ("QA", "HOLD", "ACCEPTED") and (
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
            plan_current=self.plan_current,
            unscoped=self.unscoped,
            stale=self.stale,
            affected=self.affected,
        )

    def annotate(self, row):
        name = row["task"]
        row.update(
            blocked_by=self.blocked[name],
            stale=name in self.stale,
            affected=name in self.affected,
        )
        if row["blocked_by"]:
            row["next"] = "reconcile prerequisites"
        elif self.plan_current and name in self.legacy:
            row["next"] = "return for retest and new review of legacy proof"
        elif not self.plan_current or row["stale"]:
            row["next"] = "reconcile changed plan, inputs or evidence"
        elif row["phase"] in ("QA", "HOLD") and "assignment" not in row:
            row["next"] = "owner recover to issue a fresh QA assignment"

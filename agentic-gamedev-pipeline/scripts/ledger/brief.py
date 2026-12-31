"""Show a bounded owner brief and apply only explicit decisions for that exact read."""

import json
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from pathlib import PurePath

from . import authority, batch, inspection, workflow
from .workspace import Rejected, encode, fingerprint, normalize, require

_IDENTITIES = {"run", "task", "rev", "generation", "candidate", "trial", "assignment", "proof_sha"}
_FORMAT = "role_brief/1"


class _Inputs(batch.HeldInputs):
    """Keep the entire selected read live through the writer's existing commit hook."""

    def __init__(self, ws, stack, run):
        super().__init__(ws, stack)
        self.run = run
        self.missing = set()
        self.unreadable = set()
        self.protected = {}
        self.permissions = {}

    def watch_sources(self, state):
        # A caller may name another task's private files in a manual source list.
        self.tasks = state["tasks"]
        for name, task in self.tasks.items():
            if "authority" in task:
                for path in authority.paths(task):
                    self.protected.setdefault(PurePath(path), set()).add(name)

    def _access(self, name):
        require(authority.access(self, self.run, name, self.tasks[name]), f"Access denied for {name}")
        version = authority.identity(self, self.run, name)
        require(self.permissions.setdefault(name, version) == version, "Authority changed")

    def read_digest(self, rel, **options):
        if self.protected:
            path = PurePath(rel)
            for root in (path, *path.parents):
                for name in self.protected.get(root, ()):
                    self._access(name)
        try:
            return super().read_digest(rel, **options)
        except (FileNotFoundError, NotADirectoryError):
            self.missing.add(rel)
            raise
        except (ValueError, OSError):
            # A rejected oversized receipt still belongs to the reviewed set.
            if options.get("receipt") and rel not in self.files:
                try:
                    super().read_digest(rel)
                except (ValueError, OSError):
                    self.unreadable.add(rel)
            raise

    def verify(self):
        if self.unreadable:
            raise Rejected(f"Cannot bind decision source: {min(self.unreadable)}")
        for name in self.permissions:
            self._access(name)
        super().verify()
        for path in self.missing:
            try:
                self.ws.path(path)
            except (FileNotFoundError, NotADirectoryError):
                continue
            raise Rejected(f"Missing input reappeared: {path}")

    @contextmanager
    def connect(self, write=False, *, transition=False, before_commit=None):
        def verify():
            if before_commit:
                before_commit()
            if write:
                self.verify()

        with self.ws.connect(write, transition=transition, before_commit=verify) as db:
            if write:
                # The writer lock closes the gap between inspect_tasks and batch_update.
                require(workflow.load(db, self.run)["seq"] == self.seq, "Stale decision packet")
            yield db


def _facts(card):
    fields = (
        "task",
        "phase",
        "rev",
        "generation",
        "after",
        "evidence",
        "blocked_by",
        "changed_inputs",
        "added_inputs",
        "inventory_error",
        "shared_conflict",
        "exceptions",
        "stale",
        "affected",
        "legacy_acceptance",
    )
    row = {key: card[key] for key in fields if card.get(key) or key == "rev"}
    for key in ("candidate", "trial"):
        if card[key]:
            row[key] = card[key] if key == "trial" else card[key][:12]
    if card.get("basis_current") is False:
        row["basis_current"] = False
        row["basis"] = list(card["basis"])
    if card["phase"] == "HOLD" and card["next"] != workflow.ACTIONS["HOLD"]:
        row["next"] = card["next"]
    for key in ("access", "authority_current", "authority_version", "authority_actor"):
        if key in card:
            row[key] = card[key]
    if "structured" in card:
        row.update(structured=card["structured"], check_count=card["check_count"], goal=card["goal"])
        for key in ("candidate", "assignment", "proof_sha"):
            if card.get(key):
                row[key] = card[key]
    return row


def _document(inputs, path, spec):
    if spec.get("hash_only"):
        return inputs.hash_file(path)
    try:
        _, raw = inputs.read_digest(path, receipt=True)
        text = raw.decode("utf-8-sig")
        require(text.strip(), "Empty source")
        if "at" not in spec:
            return text
        value = json.loads(text, object_pairs_hook=workflow.unique_fields)
        require(isinstance(value, dict), "Expected JSON object")
        require(value.get("run", inputs.run) == inputs.run, "Wrong run")
        return value
    except (ValueError, RecursionError) as err:
        raise Rejected(f"Invalid source {path}: {err}") from err


def _sources(inputs, cards, rows, sources):
    common, basis = {}, {card["task"]: {} for card in cards}
    for spec in (() if sources is None else workflow.listed(sources)):
        require(
            isinstance(spec, dict)
            and spec.keys() <= {"path", "at", "sha", "hash_only", "require"}
            and type(spec.get("hash_only", False)) is bool
            and not (spec.get("hash_only") and "at" in spec),
            "Expected source path and optional sha, at, require or hash_only",
        )
        template = normalize(spec.get("path"))
        at = spec.get("at", [])
        require(isinstance(at, list) and all(isinstance(k, str) for k in at), "Invalid JSON keys")
        expected = spec.get("require", {})
        require(
            isinstance(expected, dict) and ("at" in spec or "require" not in spec),
            "Source requirements need a JSON object and at",
        )
        shared = not any("{task}" in k for k in [template, *at])
        document = None
        for card, row in zip(cards, rows):
            name = card["task"]
            path = normalize(template.replace("{task}", name))
            require(path not in basis[name], f"Repeated source: {path}")
            if document is None or "{task}" in template:
                document = _document(inputs, path, spec)
            sha = inputs.files[path]
            require(spec.get("sha", sha) == sha, f"Unexpected source hash: {path}")
            basis[name][path] = sha
            value = document
            for key in at:
                key = key.replace("{task}", name)
                require(isinstance(value, dict) and key in value, f"Missing {key} in {path}")
                value = value[key]
            if "at" in spec:
                require(isinstance(value, dict), f"Expected object in {path}")
                for key, wanted in expected.items():
                    if key not in value or encode(value[key]) != encode(wanted):
                        row.setdefault("unmet", {}).setdefault(path, {})[key] = wanted
                current = dict(card, run=inputs.run)
                compared = sorted(value.keys() & _IDENTITIES)
                for key in compared:
                    if key not in current or encode(value[key]) != encode(current[key]):
                        row.setdefault("mismatch", {}).setdefault(path, {})[key] = [
                            value[key],
                            current.get(key),
                        ]
                # Suppress only compared identities. Never infer a decision from other fields.
                facts = {k: v for k, v in value.items() if k not in compared}
                value = dict(compared=compared, facts=facts)
            if len(encode(value)) > 4096:
                value = {"omitted": True, "sha": sha}
            target = common if shared else row.setdefault("sources", {})
            target[path] = value
    for card in cards:
        checks = card.get("structured", {})
        if sources is None:
            require(
                checks and len(checks) == card["check_count"],
                f"Supply manual sources for {card['task']}",
            )
        for check in checks.values():
            basis[card["task"]].update(check["files"])
    return common, basis


def _read(inputs, tasks, sources):
    data = inspection.inspect_tasks(inputs, inputs.run, workflow.listed(tasks))
    inputs.seq = data["seq"]
    cards = data["items"]
    all_cards = cards + data["ancestors"]
    for card in all_cards:
        require(card.get("access", True), f"Access denied for {card['task']}")
        if "authority_version" in card:
            inputs._access(card["task"])
    rows = [_facts(card) for card in cards]
    common, basis = _sources(inputs, cards, rows, sources)
    # Bind full identities and bytes, including stale reports and unshown JSON fields.
    for card in all_cards:
        # A delivery ack alone has no bearing on the evidence seen by the owner.
        card.pop("acknowledged", None)
    version = [inputs.key, data, sources, inputs.files, sorted(inputs.missing)]
    if inputs.permissions:
        version.append(inputs.permissions)
    if any("structured" in card for card in all_cards):
        version.append(_FORMAT)
    packet = fingerprint(version)
    result = dict(
        run=inputs.run,
        seq=inputs.seq,
        decision_basis=packet,
        approval=data["approval"],
        plan=data["plan"],
        plan_current=data["plan_current"],
        unscoped=data["unscoped"],
        legacy_acceptances=data["legacy_acceptances"],
        sources=common,
        items=rows,
        ancestors=[_facts(c) for c in data["ancestors"] if c["stale"] or c["phase"] != "ACCEPTED"],
        details=dict(operation="inspect_tasks", run=inputs.run, tasks=tasks),
    )
    return result, {c["task"]: (c, row) for c, row in zip(cards, rows)}, basis


def decision_brief(ws, run, tasks, sources):
    """Read only. The caller retains decision_basis with the actual owner's choices."""
    with ExitStack() as stack:
        inputs = _Inputs(ws, stack, run)
        result, _, _ = _read(inputs, deepcopy(tasks), deepcopy(sources))
        inputs.verify()
        return result


def _role_item(row, role):
    if "structured" not in row:
        return
    checks = row["checks"] = {}
    for key, source in row.pop("structured").items():
        # Never populate an absent observation from a receipt or a plan.
        check = checks[key] = dict(source)
        check.pop("report", None)
        files = check.pop("files")
        if role == "qa" and check["primary"] in files:
            check["primary_sha"] = files[check["primary"]]
        if "machine" in check:
            machine = check["machine"] = dict(check["machine"])
            if machine.get("cases") == check["cases"]:
                machine.pop("cases")
            if machine.get("assignment") == row.get("assignment"):
                machine.pop("assignment", None)
            if check["status"] == "OK":
                machine.pop("total")
                machine.pop("failed")
    if role == "owner":
        row.pop("assignment", None)
        row.pop("proof_sha", None)
        row.pop("goal")
        if "candidate" in row:
            row["candidate"] = row["candidate"][:12]


def role_brief(ws, run, tasks, role, sources=None):
    """Project the same held read for independent review or explicit owner choices."""
    require(role in ("qa", "owner"), "Expected qa or owner")
    result = decision_brief(ws, run, tasks, sources)
    result.update(format=_FORMAT, role=role)
    if role == "qa":
        result["review_basis"] = fingerprint([_FORMAT, role, result.pop("decision_basis")])
    for item in result["items"] + result["ancestors"]:
        _role_item(item, role)
    return result


def _commands(run, cards, basis, decisions, *, structured):
    seen, commands = set(), []
    for entry in workflow.listed(decisions):
        require(isinstance(entry, dict), "Expected explicit owner decision")
        name = workflow.token(entry.get("task"))
        require(name in cards and name not in seen, "Unknown or repeated decision")
        seen.add(name)
        choice = entry.get("decision")
        require(choice in ("GO", "STOP", "DONE"), "Expected GO, STOP or DONE")
        allowed = {"task", "decision", "note"}
        note = workflow.short(entry.get("note"))
        if choice != "GO":
            require(entry.keys() == allowed, "Only GO may submit a command")
            continue
        card, facts = cards[name]
        require(card["phase"] == "HOLD", f"Expected HOLD for {name}")
        require("mismatch" not in facts, f"Source identity mismatch for {name}")
        require("unmet" not in facts, f"Unmet source requirement for {name}")
        if structured:
            require(entry.keys() == allowed | {"request_id"}, "GO needs ID only with contracts")
            require(not card["affected"] and not card["blocked_by"], f"Recheck {name}")
            reports = []
            for key, check in card["structured"].items():
                require(check["status"] == "OK" and "report" in check, f"Review {name}/{key}")
                reports.append(check["report"])
        else:
            require(entry.keys() == allowed | {"request_id", "reports"}, "GO needs ID and reports")
            reports = workflow.listed(entry["reports"])
        commands.append(
            dict(
                run=run,
                task=name,
                role="owner",
                action="accept",
                request_id=workflow.token(entry["request_id"]),
                note=note,
                rev=card["rev"],
                generation=card["generation"],
                observed=card["candidate"],
                trial=card["trial"],
                proof_sha=card["proof_sha"],
                basis=basis[name],
                reports=reports,
            )
        )
    return commands


def record_decisions(ws, run, tasks, sources, decision_basis, decisions):
    """Record GO only. Recover a lost reply by the original run and request_id."""
    from .delivery import _prepare

    tasks, sources, decisions = deepcopy((tasks, sources, decisions))
    with ExitStack() as stack:
        inputs = _Inputs(ws, stack, run)
        result, cards, basis = _read(inputs, tasks, sources)
        require(result["decision_basis"] == decision_basis, "Stale decision packet")
        commands = _commands(run, cards, basis, decisions, structured=sources is None)
        if not commands:
            return {"items": []}
        inputs.decision_basis = decision_basis
        saved = _prepare(ws, commands, brief=decision_basis)["items"]
        replies = batch.batch_update(inputs, commands)["items"]
        for row, receipt in zip(replies, saved, strict=True):
            require(row["request_id"] == receipt["request_id"], "Wrong delivery receipt")
            row["delivery"] = receipt["delivery"]
        return {"items": replies}

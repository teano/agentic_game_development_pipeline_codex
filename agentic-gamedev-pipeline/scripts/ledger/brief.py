"""Show a bounded owner brief and apply only explicit decisions for that exact read."""

import json
from contextlib import ExitStack, contextmanager
from copy import deepcopy

from . import batch, inspection, workflow
from .workspace import Rejected, encode, fingerprint, normalize, require

_IDENTITIES = {"run", "task", "rev", "generation", "candidate", "trial", "assignment", "proof_sha"}


class _Inputs(batch.HeldInputs):
    """Keep the entire selected read live through the writer's existing commit hook."""

    def __init__(self, ws, stack, run):
        super().__init__(ws, stack)
        self.run = run
        self.missing = set()

    def read_digest(self, rel, **options):
        try:
            return super().read_digest(rel, **options)
        except (FileNotFoundError, NotADirectoryError):
            self.missing.add(rel)
            raise

    def verify(self):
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
    for spec in workflow.listed(sources):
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
    return common, basis


def _read(inputs, tasks, sources):
    data = inspection.inspect_tasks(inputs, inputs.run, workflow.listed(tasks))
    inputs.seq = data["seq"]
    cards = data["items"]
    rows = [_facts(card) for card in cards]
    common, basis = _sources(inputs, cards, rows, sources)
    # Bind full identities and bytes, including stale reports and unshown JSON fields.
    all_cards = cards + data["ancestors"]
    for card in all_cards:
        # A delivery ack alone has no bearing on the evidence seen by the owner.
        card.pop("acknowledged", None)
    packet = fingerprint([inputs.key, data, sources, inputs.files, sorted(inputs.missing)])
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


def _commands(run, cards, basis, decisions):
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
        require(entry.keys() == allowed | {"request_id", "reports"}, "GO needs ID and reports")
        card, facts = cards[name]
        require(card["phase"] == "HOLD", f"Expected HOLD for {name}")
        require("mismatch" not in facts, f"Source identity mismatch for {name}")
        require("unmet" not in facts, f"Unmet source requirement for {name}")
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
                reports=workflow.listed(entry["reports"]),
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
        commands = _commands(run, cards, basis, decisions)
        if not commands:
            return {"items": []}
        inputs.decision_basis = decision_basis
        saved = _prepare(ws, commands, brief=decision_basis)["items"]
        replies = batch.batch_update(inputs, commands)["items"]
        for row, receipt in zip(replies, saved, strict=True):
            require(row["request_id"] == receipt["request_id"], "Wrong delivery receipt")
            row["delivery"] = receipt["delivery"]
        return {"items": replies}

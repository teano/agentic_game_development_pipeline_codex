"""Pass checked candidate bytes, never live checkout paths, to a dependent action."""

import base64
from contextlib import ExitStack, contextmanager
from typing import NamedTuple

from . import authority, workflow
from .batch import HeldInputs
from .current import Audit, needed
from .history import manifest as validate_manifest
from .workspace import fingerprint, require

_MISSING = object()


def capture_files(ws, files):
    """Freeze a bounded manifest, including explicit inputs outside its declared areas."""
    manifest = validate_manifest(files.copy())
    remaining = 32 * 1024 * 1024
    result = []
    for path, expected in sorted(manifest.items()):
        actual, raw = ws.read_digest(path, limit=remaining)
        require(actual == expected, f"Snapshot input changed: {path}")
        remaining -= len(raw)
        result.append((path, raw))
    return tuple(result)


def _spec(ws, run, state, name):
    tasks = state["tasks"]
    require(name in tasks, "Unknown task")
    target = tasks[name]
    selected = needed(state, target["after"])
    if target["phase"] in ("QA", "HOLD", "ACCEPTED"):
        selected.add(name)
    else:
        require(target["phase"] in ("WRITING", "REPAIR"), "Begin the task before taking inputs")
    sources = {k: tasks[k] for k in state["order"] if k in selected}
    require(sources, "No candidate inputs for this task")
    # Replay can reconstruct the checkout key from a prerequisite's recorded assignment.
    scope = ws.key if ws is not None else next(iter(sources.values()))["scope"]
    for key, t in sources.items():
        require(key == name or t["phase"] == "ACCEPTED", "Unaccepted prerequisite")
        require(t["phase"] != "ACCEPTED" or "proof_sha" in t, "Legacy acceptance needs review")
        require(t.get("scope") == scope and "baseline" in t, f"Unscoped candidate: {key}")
        require(fingerprint(t["files"]) == t["candidate"], f"Wrong candidate: {key}")
    # A worker reservation does not change the QA assignment or its inputs.
    branch = {
        k: fingerprint({field: v for field, v in t.items() if field != "dispatch"})
        for k, t in (sources | {name: target}).items()
    }
    pin = fingerprint([scope, run, name, state["approval"], state["plan"], branch])
    return target, sources, pin


def binding(ws, run, state, name):
    """Bind the exact branch and permission to consume it, independent of other tasks."""
    return _spec(ws, run, state, name)[2]


class _Captured(HeldInputs):
    def hash_file(self, rel):
        # Audit the bytes actually delivered. HeldInputs.verify independently reopens
        # the live paths and repeats the area inventory before releasing the snapshot.
        return self.files[rel] if rel in self.files else super().hash_file(rel)


def _read(ws, run, task, rev, generation, *, capture=False, expected=_MISSING, manifest=_MISSING):
    workflow.token(task)
    require(all(type(v) is int for v in (rev, generation)), "Specify revision and generation")
    with ExitStack() as stack:
        inputs = _Captured(ws, stack)
        with ws.connect(before_commit=inputs.verify) as db:
            state = workflow.load(db, run)
            target, sources, pin = _spec(ws, run, state, task)
            require(
                (rev, generation) == (target["rev"], target["generation"]),
                "Stale snapshot request",
            )
            require(expected is _MISSING or pin == expected, "Wrong input snapshot_sha")
            # A repairing target is not among the suppliers. Check both sides
            # before opening any file, including for a manifest-only request.
            if any("authority" in t for t in state["tasks"].values()):
                for name, t in (sources | {task: target}).items():
                    require(authority.status(inputs, run, name, t), "No current authority")
                    authority.check_paths(inputs, run, state, authority.paths(t), exclude=name)
            files = {}
            for t in sources.values():
                # The 500 path limit is per candidate. Large unions stay in manifest mode.
                for path, sha in validate_manifest(t["files"]).items():
                    require(files.setdefault(path, sha) == sha, f"Conflicting input: {path}")
            require(manifest is _MISSING or manifest == files, "Different snapshot manifest")
            frozen = capture_files(inputs, files) if capture else ()
            # A repair may legitimately have changed its old output. Audit suppliers only.
            audit = Audit(inputs, state, workflow.summary, sources, run=run)
            require(audit.plan_current and not audit.affected, "Stale snapshot inputs or proof")
    info = dict(
        run=run,
        task=task,
        rev=rev,
        generation=generation,
        phase=target["phase"],
        candidates={k: t["candidate"] for k, t in sources.items()},
        snapshot_sha=pin,
    )
    return info, files, frozen


class Snapshot(NamedTuple):
    snapshot_sha: str
    files: tuple


@contextmanager
def checked_inputs(ws, run, task, rev, generation):
    """Stage outputs in the block. Use them only after a successful exit."""
    args = ws, run, task, rev, generation
    info, _, frozen = _read(*args, capture=True)
    yield Snapshot(info["snapshot_sha"], frozen)
    # No SQLite transaction or live input lock spans the consumer's own work.
    _read(*args, expected=info["snapshot_sha"])


def input_snapshot(
    ws, run, task, rev, generation, *, manifest_only=False, manifest=_MISSING, snapshot_sha=_MISSING
):
    """Return bytes, list required inputs, validate a project snapshot, or recheck a pin."""
    require(type(manifest_only) is bool, "Expected boolean manifest_only")
    require(
        sum((manifest_only, manifest is not _MISSING, snapshot_sha is not _MISSING)) <= 1,
        "Choose a single snapshot operation",
    )
    capture = not manifest_only and manifest is _MISSING and snapshot_sha is _MISSING
    info, files, frozen = _read(
        ws, run, task, rev, generation, capture=capture, expected=snapshot_sha, manifest=manifest
    )
    if manifest_only:
        # A list of expected hashes is not a consumer's observation.
        del info["snapshot_sha"]
    if capture or manifest_only:
        info["manifest"] = files
    if capture:
        info["files"] = {p: base64.b64encode(raw).decode("ascii") for p, raw in frozen}
    return info

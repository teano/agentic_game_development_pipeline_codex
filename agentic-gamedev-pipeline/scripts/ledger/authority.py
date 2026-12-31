"""Opt-in live authority. Only the trusted host supplies adapters, never a request."""

import os
from contextlib import ExitStack, contextmanager
from contextvars import ContextVar
from dataclasses import asdict, dataclass
from pathlib import PurePath

from .workspace import Rejected, fingerprint, normalize, require


@dataclass(frozen=True)
class Permit:
    scope: str
    run: str
    task: str
    state: str
    provider: str
    recipient: str
    version: str
    actor: str
    action: str
    key: str
    effect: str | None


@dataclass(frozen=True)
class Grant:
    permit: Permit
    access: bool
    proceed: bool


@dataclass(frozen=True)
class Outcome:
    permit: Permit
    status: str


def configure(t, entry):
    from .workflow import token

    if "authority" in entry:
        spec = entry["authority"]
        require(
            type(spec) is dict and spec.keys() == {"provider", "recipient"},
            "Declare the authority provider and effect recipient",
        )
        t["authority"] = {k: token(v) for k, v in spec.items()}


def paths(t):
    """Protected roots inside this run, including evidence outside declared areas."""
    roots = set(t["areas"]) | set(t["files"]) | set(t.get("basis", {})) | set(t.get("baseline", {}))
    roots.update(t.get("prior_paths", ()))
    for spec in t.get("contracts", {}).values():
        roots.update((spec["primary"], spec["review"]))
    for report in t["proof"].values():
        roots.update(report["files"])
    return roots


def check_paths(ws, run, state, inputs, *, exclude=None):
    """Reject alternate routes to a protected input, even from a different task."""
    selected = None
    for name, task in state["tasks"].items():
        if name == exclude or "authority" not in task:
            continue
        if selected is None:
            selected = {PurePath(normalize(p)) for p in inputs}
            if os.name == "nt":
                for path in tuple(selected):
                    if "~" in str(path):
                        # Do not let an 8.3 alias select another task's long filename.
                        try:
                            selected.add(ws.path(path.as_posix()).relative_to(ws.root))
                        except (FileNotFoundError, NotADirectoryError):
                            pass
        roots = {PurePath(p) for p in paths(task)}
        if any(p in roots or not roots.isdisjoint(p.parents) for p in selected) or any(
            not selected.isdisjoint(p.parents) for p in roots
        ):
            require(access(ws, run, name, task), "Data access denied for protected path")


def permit(ws, run, task, t, *, version, actor, action, key, effect):
    """Describe the expected operation. This does not grant any rights."""
    from .history import sha
    from .workflow import token

    for value in (run, task, version, actor, action):
        token(value)
    sha(key)
    if effect is not None:
        token(effect)
    if action == "qa":
        require(key == t.get("assignment") and effect is None, "Expected current QA assignment")
        # A worker claim and its pins belong to this assignment, not a new revision.
        t = {k: v for k, v in t.items() if k != "dispatch"}
    return Permit(
        ws.key,
        run,
        task,
        fingerprint(t),
        **t["authority"],
        version=version,
        actor=actor,
        action=action,
        key=key,
        effect=effect,
    )


class Guarded:
    """One trusted host's view of a workspace. Providers serialize updates through commit."""

    def __init__(self, ws, permits, providers, recipients):
        self.ws = ws
        self.providers = dict(providers)
        self.recipients = dict(recipients)
        self.permits = {}
        for p in permits:
            require(type(p) is Permit and p.scope == ws.key, "Invalid authority scope")
            require((p.run, p.task) not in self.permits, "Multiple permits for one task")
            self.permits[p.run, p.task] = p
        self.authority_guard = self
        self._transaction = ContextVar("ledger_authority", default=None)

    def __getattr__(self, name):
        return getattr(object.__getattribute__(self, "ws"), name)

    def confirmed(self, p):
        """A recipient's immutable fact is independent of permission to continue."""
        require(type(p) is Permit and p.effect is not None, "Expected an external effect")
        try:
            result = self.recipients[p.recipient].outcome(p.effect)
        except Exception as err:
            raise Rejected("UNKNOWN: effect recipient unavailable") from err
        require(result is not None, "UNKNOWN: missing recipient outcome")
        require(
            type(result) is Outcome and type(result.permit) is Permit and result.permit == p,
            "STOP: mismatched recipient outcome",
        )
        require(result.status in ("confirmed", "failed"), "UNKNOWN: no final outcome at recipient")
        return result.status == "confirmed"

    @contextmanager
    def connect(self, write=False, *, transition=False, before_commit=None):
        with ExitStack() as holds:
            checked = {}

            def verify():
                if before_commit is not None:
                    before_commit()
                for p, effect in checked.items():
                    self._check(p, True, effect)

            with self.ws.connect(write, transition=transition, before_commit=verify) as db:
                token = self._transaction.set((holds, set(), checked) if write else None)
                try:
                    yield db
                finally:
                    self._transaction.reset(token)

    def _check(self, p, proceed, effect):
        provider = self.providers.get(p.provider)
        require(provider is not None, "UNKNOWN: no authority provider")
        try:
            transaction = self._transaction.get()
            if transaction and p not in transaction[1]:
                holds, held, _ = transaction
                holds.enter_context(provider.hold(p.run, p.task))
                held.add(p)
            grant = provider.current(p.run, p.task)
            require(grant is not None, "UNKNOWN: missing grant")
            require(
                type(grant) is Grant and type(grant.permit) is Permit,
                "STOP: invalid grant",
            )
            require(grant.permit == p, "STOP: obsolete authority")
            require(grant.access is True, "STOP: data access denied")
            if proceed:
                require(grant.proceed is True, "STOP: continuation denied")
            if effect:
                require(self.confirmed(p), "STOP: external effect failed")
            if transaction and proceed:
                checked = transaction[2]
                checked[p] = effect or checked.get(p, False)
        except Rejected:
            raise
        except Exception as err:
            raise Rejected("UNKNOWN: authority provider unavailable") from err


def _check(ws, run, name, t, *, proceed, action=None, key=None):
    if not t or "authority" not in t:
        return None
    guard = getattr(ws, "authority_guard", None)
    require(isinstance(guard, Guarded), "Live authority required")
    p = guard.permits.get((run, name))
    require(p is not None, "Missing authority for this task")
    current = permit(
        ws,
        run,
        name,
        t,
        version=p.version,
        actor=p.actor,
        action=p.action,
        key=p.key,
        effect=p.effect,
    )
    require(p == current, "Authority does not match this task state")
    if action is not None:
        if action in ("claim", "stage", "pin"):
            action = "qa"
        require(action == p.action and key == p.key, "Wrong authority operation")
    preparing = getattr(ws, "preparing", None) == (run, name)
    guard._check(p, proceed, proceed and p.effect is not None and not preparing)
    return fingerprint(asdict(p))


def enforce(ws, run, name, t, action, key):
    """Require the exact normalized command or the live QA assignment."""
    return _check(ws, run, name, t, proceed=True, action=action, key=key)


def identity(ws, run, name):
    """Bind a reviewed brief across read and write operations for one actor/version."""
    p = ws.authority_guard.permits[run, name]
    return dict(authority_version=p.version, authority_actor=p.actor)


def access(ws, run, name, t):
    try:
        _check(ws, run, name, t, proceed=False)
        return True
    except Rejected:
        return False


def status(ws, run, name, t):
    try:
        _check(ws, run, name, t, proceed=True)
        return True
    except Rejected:
        return False


def permissions(ws, run, name, t):
    """Check access last, including after any wait for the recipient."""
    proceed = status(ws, run, name, t)
    allowed = access(ws, run, name, t)
    return allowed, allowed and proceed
